package in.drivesafe.app;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.Service;
import android.content.Context;
import android.content.Intent;
import android.animation.ObjectAnimator;
import android.animation.ValueAnimator;
import android.content.pm.ServiceInfo;
import android.content.res.ColorStateList;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.hardware.Sensor;
import android.hardware.SensorEvent;
import android.hardware.SensorEventListener;
import android.hardware.SensorManager;
import android.os.Build;
import android.os.Handler;
import android.os.IBinder;
import android.os.Looper;
import android.os.PowerManager;
import android.text.TextUtils;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.animation.AccelerateDecelerateInterpolator;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;

import androidx.core.app.NotificationCompat;
import androidx.core.app.ServiceCompat;

/**
 * The floating "top island" (design: dark ink pill at the top of the screen, like a dynamic island).
 *
 * Runs as a foreground service while DriveSafe is switched ON, so the microphone keeps working when
 * the rider leaves the app. The pill is only drawn while the app is minimised (and only with the
 * rider's "display over other apps" permission). Tap = open DriveSafe (or, right after a call / message, reopen the dialer / SMS app); hold = open DriveSafe.
 * Switching DriveSafe OFF stops this service and removes the island.
 *
 * While ON it also watches the motion sensor for a hard fall (CrashDetector) and starts the crash check (Sos.crash).
 */
public class IslandService extends Service implements SensorEventListener {

    private static final String CHANNEL = "drivesafe_on";
    private static final int NOTE_ID = 7;

    private static final int INK = Color.parseColor("#1B1B2F");
    private static final int INDIGO = Color.parseColor("#4338CA");
    private static final int INDIGO_SOFT = Color.parseColor("#6366F1");
    private static final int INDIGO_LIGHT = Color.parseColor("#A5B4FC");
    private static final int LEAF = Color.parseColor("#12A06A");
    private static final int LEAF_LIGHT = Color.parseColor("#A7F3D0");
    private static final int MANGO = Color.parseColor("#FFB627");
    private static final int MANGO_LIGHT = Color.parseColor("#FFE3A3");
    private static final int MINT = Color.parseColor("#34D399");
    private static final int LAVENDER = Color.parseColor("#C7C9F5");
    // glass design (design canvas "Android · glass"): sky orb, glass card, ink text
    private static final int[] SKY = { Color.parseColor("#312E81"), Color.parseColor("#4F46E5"), Color.parseColor("#0EA5A4") };
    private static final int[] GREEN_SKY = { Color.parseColor("#065F46"), Color.parseColor("#059669"), Color.parseColor("#0EA5A4") };
    private static final int[] MANGO_SKY = { Color.parseColor("#FFE3A3"), Color.parseColor("#FFB627"), Color.parseColor("#F59E0B") };
    private static final int GLASS = Color.argb(240, 255, 255, 255);
    private static final int HAIR = Color.argb(36, 30, 27, 75);
    private static final int INK_TEXT = Color.parseColor("#1E1B4B");
    private static final int MUTED = Color.parseColor("#4B4775");

    private static IslandService running;
    private static boolean wantVisible = false;
    private static String[] lastState = { "idle", "DriveSafe ON", "", "हाँ", "ना" };

    private final Handler main = new Handler(Looper.getMainLooper());
    private WindowManager wm;
    private LinearLayout pill, card, buttons;
    private FrameLayout bubble, bubbleOrb, cardOrb;
    private TextView title, text, dot, yes, no;
    private ObjectAnimator floatAnim;
    private boolean attached = false;
    private final Runnable collapse = () -> applyState("idle", "DriveSafe ON", "", lastState[3], lastState[4]);
    private final CrashDetector crash = new CrashDetector();
    private final ShakeDetector shake = new ShakeDetector(); // a hard shake by hand = "check on me"
    private SensorManager sensors;
    private PowerManager.WakeLock awake;

    /* ---------- static API used by the plugin ---------- */

    /** DriveSafe switched OFF. A running service stops now; one still starting stops right after startForeground(). */
    private static volatile boolean stopWanted = false;

    static void requestStop() {
        stopWanted = true;
        IslandService s = running;
        if (s != null) s.main.post(s::stopIfWanted);
    }

    static void cancelStop() { stopWanted = false; }

    private void stopIfWanted() {
        if (stopWanted && foreground) stopSelf();
    }

    static void setVisible(boolean visible) {
        wantVisible = visible;
        IslandService s = running;
        if (s != null) s.main.post(s::syncVisibility);
    }

    static void update(String mode, String title, String text, String yes, String no) {
        lastState = new String[] { mode, title, text, yes, no };
        IslandService s = running;
        if (s != null) s.main.post(() -> s.applyState(mode, title, text, yes, no));
    }

    static void openApp(Context ctx) {
        Intent i = new Intent(ctx, MainActivity.class);
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_REORDER_TO_FRONT | Intent.FLAG_ACTIVITY_SINGLE_TOP);
        ctx.startActivity(i);
    }

    /* ---------- service lifecycle ---------- */

    @Override
    public void onCreate() {
        super.onCreate();
        running = this;
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);
        // go foreground at once, before anything else: if DriveSafe is switched ON and OFF quickly, Android may stop
        // the service before onStartCommand runs, and a started service that never called startForeground() within
        // 5 s crashes the whole app (ForegroundServiceDidNotStartInTimeException)
        goForeground();
        watchForCrash();
    }

    private boolean foreground = false;

    private void goForeground() {
        if (foreground) return;
        Notification n = buildNotification();
        int mic = Build.VERSION.SDK_INT >= Build.VERSION_CODES.R ? ServiceInfo.FOREGROUND_SERVICE_TYPE_MICROPHONE : 0;
        // location: so an SOS sent while Maps is on screen (or the screen is off) can still read where the rider is
        int loc = Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q && canLocate() ? ServiceInfo.FOREGROUND_SERVICE_TYPE_LOCATION : 0;
        try {
            ServiceCompat.startForeground(this, NOTE_ID, n, mic | loc);
        } catch (Exception e) {
            // e.g. a permission not granted yet: keep running with fewer service types
            try { ServiceCompat.startForeground(this, NOTE_ID, n, mic); } catch (Exception e2) {
                try { ServiceCompat.startForeground(this, NOTE_ID, n, 0); } catch (Exception ignored) { stopSelf(); return; }
            }
        }
        foreground = true;
    }

    /* ---------- crash check: the motion sensor, also with the screen off ---------- */

    private void watchForCrash() {
        try {
            sensors = (SensorManager) getSystemService(SENSOR_SERVICE);
            Sensor accel = sensors == null ? null : sensors.getDefaultSensor(Sensor.TYPE_ACCELEROMETER);
            if (accel == null) return; // no sensor: spoken SOS still works
            sensors.registerListener(this, accel, SensorManager.SENSOR_DELAY_GAME);
            // keeps the sensor (and the voice loop) running when the screen turns off; released when switched OFF
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            awake = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "drivesafe:on");
            awake.acquire(12 * 60 * 60 * 1000L);
        } catch (Exception ignored) {
            // the sensor is a bonus: never let it stop the service
        }
    }

    @Override
    public void onSensorChanged(SensorEvent e) {
        float x = e.values[0], y = e.values[1], z = e.values[2];
        float g = (float) Math.sqrt(x * x + y * y + z * z) / SensorManager.GRAVITY_EARTH;
        long t = e.timestamp / 1_000_000L;
        // a fall (hit, then lying still) or a deliberate hard shake: the same "आप ठीक हैं?" check and countdown
        if (crash.onSample(t, g) | shake.onSample(t, g)) Sos.crash(this);
    }

    @Override
    public void onAccuracyChanged(Sensor sensor, int accuracy) {}

    private boolean canLocate() {
        return androidx.core.content.ContextCompat.checkSelfPermission(this, android.Manifest.permission.ACCESS_FINE_LOCATION)
                == android.content.pm.PackageManager.PERMISSION_GRANTED
            || androidx.core.content.ContextCompat.checkSelfPermission(this, android.Manifest.permission.ACCESS_COARSE_LOCATION)
                == android.content.pm.PackageManager.PERMISSION_GRANTED;
    }

    @Override
    public int onStartCommand(Intent intent, int flags, int startId) {
        goForeground(); // every startForegroundService() is answered with startForeground()
        if (stopWanted) { stopSelf(); return START_NOT_STICKY; } // switched OFF while it was starting
        main.post(this::syncVisibility);
        return START_NOT_STICKY;
    }

    @Override
    public void onDestroy() {
        main.removeCallbacks(collapse);
        if (floatAnim != null) floatAnim.cancel();
        Sos.stopCalls(); // DriveSafe switched off: nobody else is called
        try { if (sensors != null) sensors.unregisterListener(this); } catch (Exception ignored) {}
        try { if (awake != null && awake.isHeld()) awake.release(); } catch (Exception ignored) {}
        detach();
        if (running == this) running = null;
        super.onDestroy();
    }

    @Override
    public IBinder onBind(Intent intent) { return null; }

    private Notification buildNotification() {
        NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O && nm.getNotificationChannel(CHANNEL) == null) {
            NotificationChannel ch = new NotificationChannel(CHANNEL, "DriveSafe ON", NotificationManager.IMPORTANCE_LOW);
            ch.setDescription("Shown while DriveSafe is switched on and listening");
            ch.setShowBadge(false);
            nm.createNotificationChannel(ch);
        }
        Intent open = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP);
        PendingIntent pi = PendingIntent.getActivity(this, 0, open, PendingIntent.FLAG_IMMUTABLE | PendingIntent.FLAG_UPDATE_CURRENT);
        return new NotificationCompat.Builder(this, CHANNEL)
            .setSmallIcon(R.drawable.ic_stat_mic)
            .setContentTitle("DriveSafe ON")
            .setContentText("सुन रहा हूँ · Listening. Turn the switch OFF in DriveSafe to stop.")
            .setContentIntent(pi)
            .setOngoing(true)
            .setSilent(true)
            .setPriority(NotificationCompat.PRIORITY_LOW)
            .build();
    }

    /* ---------- the pill ---------- */

    private int dp(float v) {
        return Math.round(TypedValue.applyDimension(TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics()));
    }

    private void syncVisibility() {
        if (wantVisible) attach(); else detach();
    }

    private void attach() {
        if (attached) return;
        if (pill == null) build();
        int type = Build.VERSION.SDK_INT >= Build.VERSION_CODES.O
            ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
            : WindowManager.LayoutParams.TYPE_PHONE;
        WindowManager.LayoutParams lp = new WindowManager.LayoutParams(
            WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT, type,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_LAYOUT_IN_SCREEN,
            PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        lp.y = topOffset();
        try {
            wm.addView(pill, lp);
            attached = true;
            applyState(lastState[0], lastState[1], lastState[2], lastState[3], lastState[4]);
        } catch (Exception ignored) {
            // permission revoked while running: simply no island
        }
    }

    private void detach() {
        if (!attached) return;
        try { wm.removeView(pill); } catch (Exception ignored) {}
        attached = false;
    }

    private void build() {
        // one window, two looks (design A15 / A11):
        //   idle    = a single floating orb at the top centre (tap = open DriveSafe)
        //   talking = a glass card at the top: small orb + what DriveSafe heard / asks, and ना / हाँ when it asks
        pill = new LinearLayout(this);
        pill.setOrientation(LinearLayout.VERTICAL);
        pill.setContentDescription("DriveSafe. Tap to open the app.");

        // ----- idle: the bubble -----
        bubble = new FrameLayout(this);
        bubbleOrb = orbView(64, 26);
        FrameLayout.LayoutParams orbLp = new FrameLayout.LayoutParams(dp(64), dp(64), Gravity.CENTER);
        bubble.addView(bubbleOrb, orbLp);
        dot = new TextView(this);
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(MINT);
        g.setStroke(dp(3), Color.WHITE);
        dot.setBackground(g);
        dot.setElevation(dp(12)); // in front of the orb (which has its own shadow)
        bubble.addView(dot, new FrameLayout.LayoutParams(dp(18), dp(18), Gravity.TOP | Gravity.END));
        // room around the orb for its float (4 dp up), its shadow and the green dot: nothing may be cut off
        bubble.setPadding(dp(10), dp(12), dp(10), dp(14));
        bubble.setClipChildren(false);
        bubble.setClipToPadding(false);
        pill.setClipChildren(false);
        pill.setClipToPadding(false);
        pill.addView(bubble, new LinearLayout.LayoutParams(dp(84), dp(90)));

        // ----- talking: the glass card -----
        card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        card.setPadding(dp(14), dp(14), dp(14), dp(14));
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(GLASS);
        cardBg.setCornerRadius(dp(28));
        cardBg.setStroke(dp(1), HAIR);
        card.setBackground(cardBg);
        card.setElevation(dp(14));

        LinearLayout row = new LinearLayout(this);
        row.setOrientation(LinearLayout.HORIZONTAL);
        row.setGravity(Gravity.CENTER_VERTICAL);
        cardOrb = orbView(48, 20);
        row.addView(cardOrb, new LinearLayout.LayoutParams(dp(48), dp(48)));
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams colLp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        colLp.leftMargin = dp(12);
        title = label(14, MUTED, true, 1);
        text = label(19, INK_TEXT, true, 2);
        col.addView(title);
        col.addView(text);
        row.addView(col, colLp);
        card.addView(row);

        buttons = new LinearLayout(this);
        buttons.setOrientation(LinearLayout.HORIZONTAL);
        no = button(false);
        yes = button(true);
        LinearLayout.LayoutParams noLp = new LinearLayout.LayoutParams(0, dp(56), 1f);
        LinearLayout.LayoutParams yesLp = new LinearLayout.LayoutParams(0, dp(56), 1f);
        yesLp.leftMargin = dp(10);
        buttons.addView(no, noLp);
        buttons.addView(yes, yesLp);
        LinearLayout.LayoutParams btnsLp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        btnsLp.topMargin = dp(12);
        card.addView(buttons, btnsLp);
        LinearLayout.LayoutParams cardLp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        cardLp.setMargins(dp(4), dp(2), dp(4), dp(16)); // room for the shadow
        pill.addView(card, cardLp);

        // one tap = one answer: a double tap within 1 s is ignored (a "yes" must never place a call twice)
        // (during a crash check that the web code is not answering, the phone handles the tap itself: Sos)
        no.setOnClickListener(v -> { if (firstTap() && !Sos.onIslandAnswer(this, false)) DriveSafeNativePlugin.emit("islandNo"); });
        yes.setOnClickListener(v -> { if (firstTap() && !Sos.onIslandAnswer(this, true)) DriveSafeNativePlugin.emit("islandYes"); });

        // tap = open DriveSafe, always. Long press within 30 s of a call / message / route = reopen that app instead.
        View.OnClickListener open = v -> openApp(this);
        View.OnLongClickListener hold = v -> {
            if (android.os.SystemClock.elapsedRealtime() - lastHandoffAt < 30_000) DriveSafeNativePlugin.emit("islandAction");
            else openApp(this);
            return true;
        };
        bubble.setOnClickListener(open);
        bubble.setOnLongClickListener(hold);
        card.setOnClickListener(open);
        card.setOnLongClickListener(hold);

        // the orb floats gently, like on the app's screens
        floatAnim = ObjectAnimator.ofFloat(bubbleOrb, View.TRANSLATION_Y, 0f, -dp(4));
        floatAnim.setDuration(3000);
        floatAnim.setRepeatMode(ValueAnimator.REVERSE);
        floatAnim.setRepeatCount(ValueAnimator.INFINITE);
        floatAnim.setInterpolator(new AccelerateDecelerateInterpolator());
        floatAnim.start();
    }

    /** The sky orb: indigo to teal, a white rim, and a white disc with the mic in the centre. */
    private FrameLayout orbView(int sizeDp, int discDp) {
        FrameLayout f = new FrameLayout(this);
        f.setElevation(dp(8));
        View sky = new View(this);
        sky.setTag("sky");
        f.addView(sky, new FrameLayout.LayoutParams(dp(sizeDp), dp(sizeDp), Gravity.CENTER));
        ImageView mic = new ImageView(this);
        GradientDrawable disc = new GradientDrawable();
        disc.setShape(GradientDrawable.OVAL);
        disc.setColor(Color.argb(235, 255, 255, 255));
        mic.setBackground(disc);
        mic.setImageResource(R.drawable.ic_stat_mic);
        mic.setImageTintList(ColorStateList.valueOf(INDIGO));
        int pad = dp(discDp) / 5;
        mic.setPadding(pad, pad, pad, pad);
        f.addView(mic, new FrameLayout.LayoutParams(dp(discDp), dp(discDp), Gravity.CENTER));
        paintOrb(f, SKY);
        return f;
    }

    private void paintOrb(FrameLayout orbFrame, int[] colors) {
        View sky = orbFrame.findViewWithTag("sky");
        GradientDrawable d = new GradientDrawable(GradientDrawable.Orientation.TL_BR, colors);
        d.setShape(GradientDrawable.OVAL);
        d.setStroke(dp(1), Color.argb(230, 255, 255, 255));
        sky.setBackground(d);
    }

    private TextView label(int sp, int color, boolean bold, int lines) {
        TextView t = new TextView(this);
        t.setTextSize(TypedValue.COMPLEX_UNIT_SP, sp);
        t.setTextColor(color);
        t.setMaxLines(lines);
        t.setEllipsize(TextUtils.TruncateAt.END);
        if (bold) t.setTypeface(Typeface.DEFAULT_BOLD);
        return t;
    }

    /** हाँ = indigo gradient (the main action); ना = white with a thin line (design A11). */
    private TextView button(boolean main) {
        TextView b = label(20, main ? Color.WHITE : INK_TEXT, true, 1);
        b.setGravity(Gravity.CENTER);
        GradientDrawable d = main
            ? new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, new int[] { INDIGO_SOFT, INDIGO, Color.parseColor("#312E81") })
            : new GradientDrawable();
        if (!main) {
            d.setColor(Color.WHITE);
            d.setStroke(dp(1), HAIR);
        }
        d.setCornerRadius(dp(28));
        b.setBackground(d);
        b.setElevation(dp(main ? 4 : 1));
        return b;
    }

    private String currentMode = "idle";
    private long lastTapAt = 0;

    private boolean firstTap() {
        long now = android.os.SystemClock.elapsedRealtime();
        if (now - lastTapAt < 1000) return false;
        lastTapAt = now;
        return true;
    }
    private long lastHandoffAt = -1_000_000;

    private int topOffset() {
        int id = getResources().getIdentifier("status_bar_height", "dimen", "android");
        int bar = id > 0 ? getResources().getDimensionPixelSize(id) : dp(24);
        return bar + dp(6);
    }

    private void applyState(String mode, String t, String body, String yesText, String noText) {
        currentMode = mode;
        if ("done".equals(mode)) lastHandoffAt = android.os.SystemClock.elapsedRealtime();
        else if (!"idle".equals(mode)) lastHandoffAt = -1_000_000; // a new conversation started
        if (pill == null) return;
        main.removeCallbacks(collapse);
        boolean idle = "idle".equals(mode);
        boolean confirm = "confirm".equals(mode);

        switch (mode) {
            case "speaking":
            case "done": paintOrb(cardOrb, GREEN_SKY); break;
            case "error": paintOrb(cardOrb, MANGO_SKY); break;
            default: paintOrb(cardOrb, SKY);
        }

        bubble.setVisibility(idle ? View.VISIBLE : View.GONE);
        card.setVisibility(idle ? View.GONE : View.VISIBLE);
        if (!idle) {
            boolean hasBody = body != null && !body.isEmpty();
            title.setText(t);
            title.setVisibility(hasBody && t != null && !t.isEmpty() ? View.VISIBLE : View.GONE);
            text.setText(hasBody ? body : t);
        }
        buttons.setVisibility(confirm ? View.VISIBLE : View.GONE);
        yes.setText(yesText);
        no.setText(noText);

        // a small orb when idle, nearly the full width while talking
        if (attached) {
            WindowManager.LayoutParams lp = (WindowManager.LayoutParams) pill.getLayoutParams();
            int screen = getResources().getDisplayMetrics().widthPixels;
            lp.width = idle ? WindowManager.LayoutParams.WRAP_CONTENT : Math.min(screen - dp(16), dp(520));
            lp.y = topOffset();
            try { wm.updateViewLayout(pill, lp); } catch (Exception ignored) {}
        }

        // after a hand-off, shrink back to the orb
        if ("done".equals(mode)) main.postDelayed(collapse, 6000);
    }
}
