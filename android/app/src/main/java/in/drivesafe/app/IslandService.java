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
import android.text.Editable;
import android.text.InputType;
import android.text.TextUtils;
import android.text.TextWatcher;
import android.view.MotionEvent;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.widget.EditText;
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
    // Orion design (design canvas "Android · Orion final", AB-08 bright / AN-08 night, AB-12 / AN-12 the bubble)
    private static final int GLASS = Color.argb(240, 255, 255, 255);
    private static final int HAIR = Color.argb(20, 30, 27, 75);
    private static final int INK_TEXT = Color.parseColor("#1B1840");
    private static final int MUTED = Color.parseColor("#555079");
    private static final int ACCENT = Color.parseColor("#4F46E5");
    private static final int ACCENT_DARK = Color.parseColor("#8EC5FF");
    private static final int[] ORION_GRAD = { Color.parseColor("#818CF8"), Color.parseColor("#6366F1"), Color.parseColor("#7C3AED") };
    private static final int[] SPHERE = { Color.parseColor("#8B7CF6"), Color.parseColor("#6D5EEA"), Color.parseColor("#5B54E0"),
        Color.parseColor("#3A34A8"), Color.parseColor("#241F78"), Color.parseColor("#15124D") };
    private static final int HALO_ON = Color.argb(150, 142, 197, 255);
    private static final int HALO_REPLY = Color.argb(170, 167, 139, 250);
    private static final int HALO_ERROR = Color.argb(190, 255, 179, 122);
    // night theme (the app's dark theme): deep indigo glass, light text
    private static final int GLASS_DARK = Color.argb(235, 16, 20, 56);
    private static final int HAIR_DARK = Color.argb(41, 142, 197, 255);
    private static final int INK_DARK = Color.parseColor("#EEF2FF");
    private static final int MUTED_DARK = Color.parseColor("#A9B4D9");
    private static final int FIELD_DARK = Color.argb(28, 255, 255, 255);
    /** the app's theme: the island at night is dark like the app, not a white flash over Maps */
    private static volatile boolean dark = false;

    private static IslandService running;
    private static boolean wantVisible = false;
    private static String[] lastState = { "idle", "DriveSafe ON", "", "हाँ", "ना" };

    private final Handler main = new Handler(Looper.getMainLooper());
    private WindowManager wm;
    private LinearLayout pill, card, buttons;
    private FrameLayout bubble, bubbleOrb, cardOrb;
    private TextView title, text, dot, yes, no, wisprSend, wisprHelp;
    private LinearLayout wisprRow;
    private EditText wisprEdit;
    /** Wispr mode (the app's ☰ menu, no Wispr API key): a text box on the island that the Wispr Flow keyboard types
     * into while DriveSafe is in the background. The window takes keyboard focus only while the rider is in the box. */
    private static volatile boolean wisprWanted = false;
    private static volatile String wisprHintText = "Speak with Wispr Flow…", wisprSendText = "Send",
        wisprHelpText = "Tap here, pick the Wispr Flow keyboard and speak";
    private boolean typing = false;
    private final Runnable wisprAutoSend = this::sendWispr;
    private ObjectAnimator floatAnim;
    private LinearLayout wisprField;
    private final java.util.List<ObjectAnimator> ripples = new java.util.ArrayList<>();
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

    static void setWispr(boolean enabled, String hint, String send, String help) {
        wisprWanted = enabled;
        if (hint != null && !hint.isEmpty()) wisprHintText = hint;
        if (send != null && !send.isEmpty()) wisprSendText = send;
        if (help != null && !help.isEmpty()) wisprHelpText = help;
        IslandService s = running;
        if (s != null) s.main.post(() -> s.applyState(lastState[0], lastState[1], lastState[2], lastState[3], lastState[4]));
    }

    static void setDark(boolean isDark) {
        dark = isDark;
        IslandService s = running;
        if (s != null) s.main.post(() -> s.applyState(lastState[0], lastState[1], lastState[2], lastState[3], lastState[4]));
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

    /** Swiped away from recent apps: the screen (and its listening loop) is gone, so the floating Orion goes too. */
    @Override
    public void onTaskRemoved(Intent rootIntent) {
        requestStop();
        super.onTaskRemoved(rootIntent);
    }

    @Override
    public void onDestroy() {
        main.removeCallbacks(collapse);
        if (floatAnim != null) floatAnim.cancel();
        for (ObjectAnimator r : ripples) r.cancel();
        ripples.clear();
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
            .setContentText(Sos.pick(this, "सुन रहा हूँ। बंद करने के लिए DriveSafe में स्विच OFF करें।",
                "ऐकतोय. बंद करण्यासाठी DriveSafe मध्ये स्विच OFF करा.", "Listening. Turn the switch OFF in DriveSafe to stop.",
                "ಕೇಳ್ತಿದ್ದೀನಿ. ನಿಲ್ಲಿಸಲು DriveSafe ನಲ್ಲಿ ಸ್ವಿಚ್ OFF ಮಾಡಿ."))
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
        lp.alpha = 1f; // fully opaque: the sphere and the card must not let the app below show through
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
        stopTyping();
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
        bubbleOrb = orbView(64, 0);
        FrameLayout.LayoutParams orbLp = new FrameLayout.LayoutParams(dp(64), dp(64), Gravity.CENTER);
        bubble.addView(bubbleOrb, orbLp);
        dot = new TextView(this);
        GradientDrawable g = new GradientDrawable();
        g.setShape(GradientDrawable.OVAL);
        g.setColor(MINT);
        g.setStroke(dp(2), Color.parseColor("#0D0B36"));
        dot.setBackground(g);
        dot.setElevation(dp(12)); // in front of the orb (which has its own shadow)
        // no status dot on the floating sphere: the ripples already show it is listening (design feedback)
        // room around the orb for its float (4 dp up), its shadow and the green dot: nothing may be cut off
        bubble.setPadding(dp(22), dp(22), dp(22), dp(24));
        bubble.setClipChildren(false);
        bubble.setClipToPadding(false);
        pill.setClipChildren(false);
        pill.setClipToPadding(false);
        pill.addView(bubble, new LinearLayout.LayoutParams(dp(112), dp(114)));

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
        cardOrb = orbView(48, 0);
        row.addView(cardOrb, new LinearLayout.LayoutParams(dp(56), dp(56)));
        LinearLayout col = new LinearLayout(this);
        col.setOrientation(LinearLayout.VERTICAL);
        LinearLayout.LayoutParams colLp = new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1f);
        colLp.leftMargin = dp(12);
        title = label(14, MUTED, false, 1);
        text = label(20, INK_TEXT, true, 2);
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

        // ----- Wispr Flow: a text box the Wispr Flow keyboard types into (over Maps too) -----
        wisprRow = new LinearLayout(this);
        wisprRow.setOrientation(LinearLayout.VERTICAL);
        wisprRow.setPadding(dp(12), dp(10), dp(12), dp(10));
        GradientDrawable wBg = new GradientDrawable();
        wBg.setColor(GLASS);
        wBg.setCornerRadius(dp(30));
        wBg.setStroke(dp(1), HAIR);
        wisprRow.setBackground(wBg);
        wisprRow.setElevation(dp(12));
        LinearLayout line = new LinearLayout(this);
        line.setOrientation(LinearLayout.HORIZONTAL);
        line.setGravity(Gravity.CENTER_VERTICAL);
        wisprEdit = new EditText(this);
        wisprEdit.setTextSize(TypedValue.COMPLEX_UNIT_SP, 18);
        wisprEdit.setTextColor(INK_TEXT);
        wisprEdit.setHintTextColor(MUTED);
        wisprEdit.setSingleLine(true);
        wisprEdit.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_CAP_SENTENCES);
        wisprEdit.setImeOptions(EditorInfo.IME_ACTION_SEND | EditorInfo.IME_FLAG_NO_FULLSCREEN);
        GradientDrawable eBg = new GradientDrawable();
        eBg.setColor(Color.argb(140, 255, 255, 255));
        eBg.setCornerRadius(dp(30));
        eBg.setStroke(dp(1), HAIR);
        // one capsule: the text box with the send button inside it, on the right (design AN-05 / AN-08)
        line.setBackground(eBg);
        line.setPadding(dp(18), dp(5), dp(6), dp(5));
        wisprField = line;
        wisprEdit.setBackground(null);
        wisprEdit.setPadding(0, 0, dp(8), 0);
        line.addView(wisprEdit, new LinearLayout.LayoutParams(0, dp(46), 1f));
        wisprSend = button(true);
        wisprSend.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        LinearLayout.LayoutParams sendLp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, dp(44));
        wisprSend.setPadding(dp(18), 0, dp(18), 0);
        line.addView(wisprSend, sendLp);
        wisprRow.addView(line, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        // the how-to line: small and centred under the capsule
        wisprHelp = label(12, MUTED, false, 2);
        wisprHelp.setGravity(Gravity.CENTER_HORIZONTAL);
        LinearLayout.LayoutParams helpLp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        helpLp.topMargin = dp(6);
        wisprRow.addView(wisprHelp, helpLp);
        LinearLayout.LayoutParams wLp = new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        wLp.setMargins(dp(4), 0, dp(4), dp(16));
        pill.addView(wisprRow, wLp);

        // the window normally never takes the keyboard (Maps keeps it). A tap in the box hands it to us until the
        // words are sent, the rider taps outside, or the keyboard is closed.
        wisprEdit.setOnTouchListener((v, e) -> {
            if (e.getAction() == MotionEvent.ACTION_UP && !typing) startTyping();
            return false;
        });
        wisprEdit.setOnEditorActionListener((v, action, e) -> {
            if (action == EditorInfo.IME_ACTION_SEND || action == EditorInfo.IME_ACTION_DONE) { sendWispr(); return true; }
            return false;
        });
        wisprEdit.addTextChangedListener(new TextWatcher() {
            @Override public void beforeTextChanged(CharSequence c, int a, int b, int d) {}
            @Override public void onTextChanged(CharSequence c, int a, int b, int d) {}
            @Override public void afterTextChanged(Editable ed) {
                // Wispr Flow types a whole sentence at once: 1.5 s without new words = the rider has finished
                main.removeCallbacks(wisprAutoSend);
                if (ed.toString().trim().length() > 0) main.postDelayed(wisprAutoSend, 1500);
            }
        });
        wisprSend.setOnClickListener(v -> sendWispr());
        // a tap anywhere outside the island while typing: give the keyboard back to the app below
        pill.setOnTouchListener((v, e) -> {
            if (e.getAction() == MotionEvent.ACTION_OUTSIDE && typing) stopTyping();
            return false;
        });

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
        // listening: two soft rings travel outward from the sphere and dissolve (design AN-12, like the app's sphere)
        for (int i = 0; i < 2; i++) {
            View ring = new View(this);
            ring.setTag("ripple");
            GradientDrawable rd = new GradientDrawable();
            rd.setShape(GradientDrawable.OVAL);
            rd.setStroke(Math.max(2, dp(1.5f)), Color.argb(120, 142, 197, 255));
            ring.setBackground(rd);
            ring.setAlpha(0f);
            bubbleOrb.addView(ring, 0, new FrameLayout.LayoutParams(dp(64), dp(64), Gravity.CENTER));
            ObjectAnimator a = ObjectAnimator.ofPropertyValuesHolder(ring,
                android.animation.PropertyValuesHolder.ofFloat(View.SCALE_X, 1f, 1.4f),
                android.animation.PropertyValuesHolder.ofFloat(View.SCALE_Y, 1f, 1.4f),
                android.animation.PropertyValuesHolder.ofFloat(View.ALPHA, 0.6f, 0f));
            a.setDuration(3200);
            a.setStartDelay(i * 1600L);
            a.setRepeatCount(ValueAnimator.INFINITE);
            a.setInterpolator(new android.view.animation.DecelerateInterpolator(1.4f));
            a.start();
            ripples.add(a);
        }
        floatAnim = ObjectAnimator.ofFloat(bubbleOrb, View.TRANSLATION_Y, 0f, -dp(4));
        floatAnim.setDuration(3000);
        floatAnim.setRepeatMode(ValueAnimator.REVERSE);
        floatAnim.setRepeatCount(ValueAnimator.INFINITE);
        floatAnim.setInterpolator(new AccelerateDecelerateInterpolator());
        floatAnim.start();
    }

    /* ---------- Wispr Flow box on the island ---------- */

    private void setFocusable(boolean focusable) {
        if (!attached) return;
        WindowManager.LayoutParams lp = (WindowManager.LayoutParams) pill.getLayoutParams();
        if (focusable) {
            lp.flags &= ~WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE;
            // touches outside still go to Maps; we only hear that they happened (to close the keyboard)
            lp.flags |= WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH;
            lp.softInputMode = WindowManager.LayoutParams.SOFT_INPUT_STATE_VISIBLE | WindowManager.LayoutParams.SOFT_INPUT_ADJUST_NOTHING;
        } else {
            lp.flags |= WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE;
            lp.flags &= ~(WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL | WindowManager.LayoutParams.FLAG_WATCH_OUTSIDE_TOUCH);
        }
        try { wm.updateViewLayout(pill, lp); } catch (Exception ignored) {}
    }

    private void startTyping() {
        typing = true;
        setFocusable(true);
        wisprEdit.requestFocus();
        main.postDelayed(() -> {
            InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            if (imm != null && typing) imm.showSoftInput(wisprEdit, InputMethodManager.SHOW_IMPLICIT);
        }, 120);
    }

    private void stopTyping() {
        main.removeCallbacks(wisprAutoSend);
        if (wisprEdit != null) {
            InputMethodManager imm = (InputMethodManager) getSystemService(INPUT_METHOD_SERVICE);
            if (imm != null) imm.hideSoftInputFromWindow(wisprEdit.getWindowToken(), 0);
            wisprEdit.clearFocus();
        }
        if (typing) { typing = false; setFocusable(false); }
    }

    /** The words Wispr Flow typed go to DriveSafe (it answers out loud, like heard speech). */
    private void sendWispr() {
        main.removeCallbacks(wisprAutoSend);
        if (wisprEdit == null) return;
        String words = wisprEdit.getText().toString().trim();
        if (words.isEmpty()) return;
        wisprEdit.setText("");
        stopTyping();
        DriveSafeNativePlugin.emitText("islandText", words);
    }

    /**
     * The Orion sphere (design AN-12): a glowing halo ring, the dark indigo glass ball (radial light from the top left),
     * the three belt stars of Orion and a shine. The halo's colour shows the mood (paintOrb). discDp is unused (kept for
     * the call sites' sizes).
     */
    private FrameLayout orbView(int sizeDp, int discDp) {
        FrameLayout f = new FrameLayout(this);
        f.setClipChildren(false);
        View halo = new View(this);
        halo.setTag("halo");
        f.addView(halo, new FrameLayout.LayoutParams(dp(sizeDp + 10), dp(sizeDp + 10), Gravity.CENTER));
        // the same sphere as the app's home screen (nebula, dust, belt stars, shine, rim): OrionSphereView
        OrionSphereView ball = new OrionSphereView(this);
        ball.setTag("sky");
        GradientDrawable base = new GradientDrawable();
        base.setShape(GradientDrawable.OVAL);
        base.setColor(Color.parseColor("#241F78"));
        ball.setBackground(base); // a solid disc under the drawing: the sphere is never see-through
        ball.setElevation(dp(8));
        ball.setOutlineProvider(new android.view.ViewOutlineProvider() {
            @Override public void getOutline(View v, android.graphics.Outline o) { o.setOval(0, 0, v.getWidth(), v.getHeight()); }
        });
        f.addView(ball, new FrameLayout.LayoutParams(dp(sizeDp), dp(sizeDp), Gravity.CENTER));
        paintOrb(f, HALO_ON);
        return f;
    }

    /** No fixed ring around the sphere: the mood colours its ripples (sky blue listening, violet replying, amber error). */
    private void paintOrb(FrameLayout orbFrame, int halo) {
        View ring = orbFrame.findViewWithTag("halo");
        if (ring != null) ring.setBackground(null);
        for (int i = 0; i < orbFrame.getChildCount(); i++) {
            View v = orbFrame.getChildAt(i);
            if ("ripple".equals(v.getTag()) && v.getBackground() instanceof GradientDrawable) {
                ((GradientDrawable) v.getBackground()).setStroke(Math.max(2, dp(1.5f)),
                    Color.argb(130, Color.red(halo), Color.green(halo), Color.blue(halo)));
            }
        }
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

    /** हाँ = the Orion violet gradient (the main action); ना = glass with a thin line (design AN-08). */
    private TextView button(boolean main) {
        TextView b = label(20, main ? Color.WHITE : INK_TEXT, true, 1);
        b.setGravity(Gravity.CENTER);
        GradientDrawable d = main
            ? new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM, ORION_GRAD)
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

    /** Light or night colours for the card, the ना button and the Wispr box (the orb and हाँ stay the same). */
    private void paintTheme() {
        int glass = dark ? GLASS_DARK : GLASS, hair = dark ? HAIR_DARK : HAIR;
        int ink = dark ? INK_DARK : INK_TEXT, muted = dark ? MUTED_DARK : MUTED;
        GradientDrawable c = (GradientDrawable) card.getBackground();
        c.setColor(glass);
        c.setStroke(dp(1), hair);
        GradientDrawable w = (GradientDrawable) wisprRow.getBackground();
        w.setColor(glass);
        w.setStroke(dp(1), hair);
        GradientDrawable e = (GradientDrawable) wisprField.getBackground();
        e.setColor(dark ? FIELD_DARK : Color.argb(140, 255, 255, 255));
        e.setStroke(dp(1), hair);
        title.setTextColor(dark ? ACCENT_DARK : ACCENT);
        text.setTextColor(ink);
        wisprHelp.setTextColor(muted);
        wisprEdit.setTextColor(ink);
        wisprEdit.setHintTextColor(muted);
        no.setTextColor(ink);
        GradientDrawable n = (GradientDrawable) no.getBackground();
        n.setColor(dark ? FIELD_DARK : Color.WHITE);
        n.setStroke(dp(1), hair);
    }

    private void applyState(String mode, String t, String body, String yesText, String noText) {
        currentMode = mode;
        if ("done".equals(mode)) lastHandoffAt = android.os.SystemClock.elapsedRealtime();
        else if (!"idle".equals(mode)) lastHandoffAt = -1_000_000; // a new conversation started
        if (pill == null) return;
        main.removeCallbacks(collapse);
        boolean idle = "idle".equals(mode);
        boolean confirm = "confirm".equals(mode);
        paintTheme();

        switch (mode) {
            case "speaking":
            case "done": paintOrb(cardOrb, HALO_REPLY); break;
            case "error": paintOrb(cardOrb, HALO_ERROR); break;
            default: paintOrb(cardOrb, HALO_ON);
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
        wisprRow.setVisibility(wisprWanted ? View.VISIBLE : View.GONE);
        wisprEdit.setHint(wisprHintText);
        wisprSend.setText(wisprSendText);
        wisprHelp.setText(wisprHelpText);
        if (!wisprWanted && typing) stopTyping();

        // a small orb when idle, nearly the full width while talking (and while the Wispr box is shown)
        if (attached) {
            WindowManager.LayoutParams lp = (WindowManager.LayoutParams) pill.getLayoutParams();
            int screen = getResources().getDisplayMetrics().widthPixels;
            lp.width = idle && !wisprWanted ? WindowManager.LayoutParams.WRAP_CONTENT : Math.min(screen - dp(16), dp(520));
            lp.y = topOffset();
            try { wm.updateViewLayout(pill, lp); } catch (Exception ignored) {}
        }

        // after a hand-off, shrink back to the orb
        if ("done".equals(mode)) main.postDelayed(collapse, 6000);
    }
}
