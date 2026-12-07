package in.drivesafe.app;

import android.Manifest;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageManager;
import android.location.Location;
import android.location.LocationManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.CancellationSignal;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.os.VibrationEffect;
import android.os.Vibrator;
import android.speech.tts.TextToSpeech;
import android.telecom.TelecomManager;
import android.telephony.SmsManager;
import android.util.Log;

import androidx.core.content.ContextCompat;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

/**
 * SOS: texts the live location to every emergency contact and calls the first one; if that call is not picked up,
 * the next contact is called, once through the list (see CallChain).
 *
 * Everything here runs on the phone, with no server and no web code, so help is still called when the network is
 * down or the screen is off. Two ways in:
 *   - arm(seconds): a countdown the rider can stop (spoken "emergency", or a hard fall). Nobody stops it -> fire().
 *   - fire(): now.
 * Emergency contacts are kept on the phone only (SharedPreferences).
 *
 * What an app cannot do on Android, and what we do instead:
 *   - dial 112 by itself: not allowed, so with no contacts saved the dial screen opens with 112 typed in;
 *   - see a call being answered while it rings: not possible. After the call ends the call log says how long they
 *     talked: 0 seconds = not picked up, so the next contact is called. Needs the call-log permission; without it
 *     only the first contact is called (everyone still gets the SMS).
 */
final class Sos {

    static final int CRASH_SECONDS = 20;
    static final String EMERGENCY_NUMBER = "112";
    private static final String TAG = "DSSos";
    private static final String PREFS = "drivesafe_sos";
    private static final String DEFAULT_MESSAGE = "DriveSafe SOS: मुझे मदद चाहिए। I need help.";
    private static final String DEFAULT_MESSAGE_EN = "DriveSafe SOS: I need help.";
    private static final String DEFAULT_MESSAGE_MR = "DriveSafe SOS: मला मदत हवी आहे. I need help.";
    private static final String DEFAULT_MESSAGE_KN = "DriveSafe SOS: ನನಗೆ ಸಹಾಯ ಬೇಕು. I need help.";

    /** The rider's language (hi / mr / en), set by the app: what the phone says and shows by itself follows it. */
    private static volatile String lang = "hi";

    static void setLang(Context ctx, String l) {
        lang = "en".equals(l) || "mr".equals(l) || "kn".equals(l) ? l : "hi";
        ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit().putString("lang", lang).apply();
    }

    static String lang(Context ctx) {
        return ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("lang", lang);
    }

    /** One sentence in the rider's language: hi, mr, en (Kannada riders get English where no Kannada is given). */
    static String pick(Context ctx, String hi, String mr, String en) {
        return pick(ctx, hi, mr, en, en);
    }

    /** One sentence in the rider's language: hi, mr, en, kn. */
    static String pick(Context ctx, String hi, String mr, String en, String kn) {
        String l = lang(ctx);
        return "en".equals(l) ? en : "mr".equals(l) ? mr : "kn".equals(l) ? kn : hi;
    }
    private static final long LOCKOUT_MS = 60_000;      // one SOS per minute at most, whatever triggers it
    private static final long FRESH_FIX_MS = 60_000;    // a fix this new is used as it is
    private static final long OLD_FIX_MS = 30 * 60_000; // older than this is not sent: a wrong place is worse than none
    private static final long LOCATE_TIMEOUT_MS = 5000;

    private static final Handler main = new Handler(Looper.getMainLooper());
    private static Runnable countdown;
    private static long lastFiredAt = -LOCKOUT_MS;
    private static volatile boolean webAnswered = true;
    private static TextToSpeech tts;
    private static CallChain chain;
    private static Runnable chainPoll;
    private static final long POLL_MS = 2000;

    private Sos() {}

    /* ---------- emergency contacts (kept on the phone only) ---------- */

    static void save(Context ctx, String contactsJson, String message) {
        SharedPreferences.Editor e = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).edit();
        e.putString("contacts", contactsJson == null ? "[]" : contactsJson);
        if (message != null && !message.isEmpty()) e.putString("message", message);
        e.apply();
    }

    /** [name, phone] pairs, in the order they are called. */
    static List<String[]> contacts(Context ctx) {
        List<String[]> out = new ArrayList<>();
        try {
            JSONArray a = new JSONArray(ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE).getString("contacts", "[]"));
            for (int i = 0; i < a.length(); i++) {
                JSONObject o = a.getJSONObject(i);
                String phone = o.optString("phone", "");
                if (!phone.isEmpty()) out.add(new String[] { o.optString("name", phone), phone });
            }
        } catch (Exception ignored) {
            // unreadable list = no contacts: the 112 dial screen opens instead
        }
        return out;
    }

    /* ---------- countdown ---------- */

    static synchronized boolean armed() {
        return countdown != null;
    }

    /** Starts (or restarts) the countdown. When it runs out the SOS is sent and the web code is told ("sosFired"). */
    static synchronized void arm(Context ctx, int seconds) {
        final Context app = ctx.getApplicationContext();
        if (countdown != null) main.removeCallbacks(countdown);
        countdown = () -> {
            synchronized (Sos.class) { countdown = null; }
            fire(app, true);
        };
        main.postDelayed(countdown, Math.max(1, seconds) * 1000L);
        Log.d(TAG, "armed " + seconds + " s");
    }

    /** The rider said they are fine / said ना. Returns true if a countdown was running. */
    static synchronized boolean cancel() {
        stopCalls();
        if (countdown == null) return false;
        main.removeCallbacks(countdown);
        countdown = null;
        stopSpeaking();
        Log.d(TAG, "cancelled");
        return true;
    }

    /**
     * The motion sensor felt a hard fall. The countdown starts here, before anything else can fail; the web code
     * then asks "आप ठीक हैं?" through the normal voice loop. If the web code does not answer within 3 s (app asleep,
     * server down) the phone asks with its own voice, and the SOS is still sent when the countdown ends.
     */
    static void crash(Context ctx) {
        final Context app = ctx.getApplicationContext();
        synchronized (Sos.class) {
            if (countdown != null || SystemClock.elapsedRealtime() - lastFiredAt < LOCKOUT_MS) return;
        }
        arm(app, CRASH_SECONDS);
        vibrate(app);
        webAnswered = false;
        DriveSafeNativePlugin.emit("crashDetected");
        main.postDelayed(() -> {
            if (webAnswered || !armed()) return;
            speak(app, pick(app, "आप ठीक हैं? ठीक हैं तो स्क्रीन पर ठीक हूँ दबाइए।",
                "तुम्ही ठीक आहात? ठीक असाल तर स्क्रीनवर ठीक आहे दाबा.", "Are you okay? If you are, tap I'm okay on the screen.",
                "ನೀವು ಚೆನ್ನಾಗಿದ್ದೀರಾ? ಚೆನ್ನಾಗಿದ್ದರೆ ಸ್ಕ್ರೀನ್ ಮೇಲೆ ಚೆನ್ನಾಗಿದ್ದೀನಿ ಒತ್ತಿ."));
            IslandService.update("confirm", pick(app, "मदद बुलाने वाला हूँ", "मदत बोलावणार आहे", "Calling for help soon",
                    "ಸಹಾಯ ಕರೆಯಲಿದ್ದೀನಿ"),
                pick(app, "आप ठीक हैं?", "तुम्ही ठीक आहात?", "Are you okay?", "ನೀವು ಚೆನ್ನಾಗಿದ್ದೀರಾ?"),
                pick(app, "ठीक हूँ", "ठीक आहे", "I'm okay", "ಚೆನ್ನಾಗಿದ್ದೀನಿ"), pick(app, "मदद", "मदत", "Help", "ಸಹಾಯ"));
            IslandService.setVisible(true);
        }, 3000);
    }

    /**
     * A tap on the island's buttons while the phone itself is asking (the web code is not answering).
     * Returns false when the web code is in charge, so the tap goes to it as usual.
     */
    static boolean onIslandAnswer(Context ctx, boolean okay) {
        if (webAnswered || !armed()) return false;
        if (okay) cancel(); else fire(ctx, false);
        IslandService.update("idle", "DriveSafe ON", "", pick(ctx, "हाँ", "हो", "Yes", "ಹೌದು"), pick(ctx, "ना", "नाही", "No", "ಬೇಡ"));
        return true;
    }

    /** The web code heard "crashDetected" and is asking the rider itself. */
    static void ack() {
        webAnswered = true;
    }

    /* ---------- send ---------- */

    /**
     * Sends the SOS now: location SMS to every contact, then a call to the first. No contacts: the 112 dial screen.
     * byTimer = the countdown ran out (the web code is told, and the phone speaks if the web code is not there).
     */
    static void fire(Context ctx, boolean byTimer) {
        final Context app = ctx.getApplicationContext();
        synchronized (Sos.class) {
            long now = SystemClock.elapsedRealtime();
            if (now - lastFiredAt < LOCKOUT_MS) { Log.d(TAG, "already sent: ignored"); return; }
            lastFiredAt = now;
            if (countdown != null) { main.removeCallbacks(countdown); countdown = null; }
        }
        final List<String[]> people = contacts(app);
        if (byTimer) {
            DriveSafeNativePlugin.emit("sosFired");
            if (!webAnswered) speak(app, people.isEmpty()
                ? pick(app, "एक सौ बारह का कॉल स्क्रीन खोल रहा हूँ।", "एकशे बारा चा कॉल स्क्रीन उघडतोय.", "Opening the 112 call screen.",
                    "ನೂರ ಹನ್ನೆರಡು ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯುತ್ತಿದ್ದೀನಿ.")
                : pick(app, "मदद बुला रहा हूँ।", "मदत बोलावतोय.", "Calling for help.", "ಸಹಾಯ ಕರೆಯುತ್ತಿದ್ದೀನಿ."));
        }
        if (people.isEmpty()) {
            main.post(() -> dial(app, EMERGENCY_NUMBER));
            return;
        }
        new Thread(() -> {
            String text = message(app, locate(app));
            int sent = 0;
            for (String[] p : people) if (sms(app, p[1], text)) sent++;
            Log.d(TAG, "sms sent to " + sent + " of " + people.size());
            main.post(() -> startCalls(app, people));
        }, "ds-sos").start();
    }

    /* ---------- one contact after the other until someone picks up ---------- */

    private static synchronized void startCalls(Context ctx, List<String[]> people) {
        stopCalls();
        chain = new CallChain(people);
        callNext(ctx, chain.start());
    }

    /** Switching DriveSafe off (or the rider stopping the SOS) ends the chain: nobody else is called. */
    static synchronized void stopCalls() {
        if (chain != null) chain.stop();
        if (chainPoll != null) main.removeCallbacks(chainPoll);
        chain = null; chainPoll = null;
    }

    /** The dial screen with 112 typed in (the rider taps the green button). */
    static void dialEmergency(Context ctx) {
        try {
            ctx.startActivity(new Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", EMERGENCY_NUMBER, null)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception e) {
            Log.d(TAG, "no dialer: " + e);
        }
    }

    private static synchronized void callNext(Context ctx, String[] person) {
        if (person == null) { Log.d(TAG, "call chain finished"); return; }
        Log.d(TAG, "calling " + person[0]);
        call(ctx, person[1]);
        final CallChain mine = chain;
        if (mine == null || !has(ctx, Manifest.permission.READ_CALL_LOG)) {
            Log.d(TAG, "no call-log permission: only this call");
            return;
        }
        final long startedAt = System.currentTimeMillis() - 2000;
        final long giveUpAt = SystemClock.elapsedRealtime() + CallChain.WAIT_MS;
        chainPoll = new Runnable() {
            @Override public void run() {
                synchronized (Sos.class) {
                    if (chain != mine || mine.done()) return;
                    long talked = talkedSeconds(ctx, startedAt);
                    if (talked >= 0) {
                        Log.d(TAG, person[0] + (talked > 0 ? " picked up" : " did not pick up"));
                        // a short pause: the phone app needs a moment before it takes the next call
                        final String[] next = mine.onCallEnded(talked);
                        if (next != null) main.postDelayed(() -> { synchronized (Sos.class) { if (chain == mine) callNext(ctx, next); } }, 1500);
                        else if (talked == 0) {
                            // nobody of the rider's own people picked up: 112 next. Android never lets an app dial an
                            // emergency number by itself, so its dial screen opens with 112 typed in (one tap).
                            Log.d(TAG, "call chain finished, nobody answered: opening the 112 dial screen");
                            main.postDelayed(() -> dialEmergency(ctx), 1500);
                        } else Log.d(TAG, "call chain finished");
                    } else if (SystemClock.elapsedRealtime() > giveUpAt) {
                        mine.onStillTalking();
                        Log.d(TAG, "still on the line: taken as answered");
                    } else {
                        main.postDelayed(this, POLL_MS);
                    }
                }
            }
        };
        main.postDelayed(chainPoll, 5000);
    }

    /** Seconds talked in the outgoing call made since `since`: 0 = not picked up, -1 = that call has not ended yet. */
    private static long talkedSeconds(Context ctx, long since) {
        try (android.database.Cursor c = ctx.getContentResolver().query(android.provider.CallLog.Calls.CONTENT_URI,
                new String[] { android.provider.CallLog.Calls.DURATION },
                android.provider.CallLog.Calls.TYPE + "=? AND " + android.provider.CallLog.Calls.DATE + ">=?",
                new String[] { String.valueOf(android.provider.CallLog.Calls.OUTGOING_TYPE), String.valueOf(since) },
                android.provider.CallLog.Calls.DATE + " DESC")) {
            return c != null && c.moveToFirst() ? c.getLong(0) : -1;
        } catch (Exception e) {
            return -1;
        }
    }

    static String message(Context ctx, Location at) {
        String base = ctx.getSharedPreferences(PREFS, Context.MODE_PRIVATE)
            .getString("message", pick(ctx, DEFAULT_MESSAGE, DEFAULT_MESSAGE_MR, DEFAULT_MESSAGE_EN, DEFAULT_MESSAGE_KN));
        if (at == null) return base + " Location not available.";
        return base + String.format(Locale.US, " Location: https://maps.google.com/?q=%.6f,%.6f", at.getLatitude(), at.getLongitude());
    }

    private static boolean has(Context ctx, String permission) {
        return ContextCompat.checkSelfPermission(ctx, permission) == PackageManager.PERMISSION_GRANTED;
    }

    private static boolean sms(Context ctx, String phone, String text) {
        if (!has(ctx, Manifest.permission.SEND_SMS)) return false;
        try {
            SmsManager sm = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S ? ctx.getSystemService(SmsManager.class) : SmsManager.getDefault();
            sm.sendMultipartTextMessage(phone, null, sm.divideMessage(text), null, null);
            return true;
        } catch (Exception e) {
            Log.w(TAG, "sms failed", e);
            return false;
        }
    }

    /** Places the call on speaker (the rider may not be able to hold the phone). No permission: the dial screen. */
    @android.annotation.SuppressLint("MissingPermission") // checked with has()
    private static void call(Context ctx, String phone) {
        Uri uri = Uri.fromParts("tel", phone, null);
        if (!has(ctx, Manifest.permission.CALL_PHONE)) { dial(ctx, phone); return; }
        try {
            TelecomManager tm = (TelecomManager) ctx.getSystemService(Context.TELECOM_SERVICE);
            Bundle extras = new Bundle();
            extras.putBoolean(TelecomManager.EXTRA_START_CALL_WITH_SPEAKERPHONE, true);
            tm.placeCall(uri, extras); // not an activity start, so it also works from the background
        } catch (Exception e) {
            try {
                ctx.startActivity(new Intent(Intent.ACTION_CALL, uri).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            } catch (Exception e2) {
                dial(ctx, phone);
            }
        }
    }

    static void dial(Context ctx, String phone) {
        try {
            ctx.startActivity(new Intent(Intent.ACTION_DIAL, Uri.fromParts("tel", phone, null)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
        } catch (Exception e) {
            Log.w(TAG, "dial failed", e);
        }
    }

    /* ---------- where the rider is ---------- */

    /** A fresh fix if one comes within 5 s, else the last known one if it is recent enough, else null. */
    @android.annotation.SuppressLint("MissingPermission") // checked with has()
    static Location locate(Context ctx) {
        if (!has(ctx, Manifest.permission.ACCESS_FINE_LOCATION) && !has(ctx, Manifest.permission.ACCESS_COARSE_LOCATION)) return null;
        final LocationManager lm = (LocationManager) ctx.getSystemService(Context.LOCATION_SERVICE);
        if (lm == null) return null;
        Location best = null;
        try {
            for (String provider : lm.getProviders(true)) {
                Location l = lm.getLastKnownLocation(provider);
                if (l != null && (best == null || l.getTime() > best.getTime())) best = l;
            }
        } catch (Exception ignored) {
            // provider switched off meanwhile
        }
        if (best != null && age(best) < FRESH_FIX_MS) return best;

        final Location[] fresh = new Location[1];
        final CountDownLatch done = new CountDownLatch(1);
        try {
            String provider = lm.isProviderEnabled(LocationManager.GPS_PROVIDER) && has(ctx, Manifest.permission.ACCESS_FINE_LOCATION)
                ? LocationManager.GPS_PROVIDER : LocationManager.NETWORK_PROVIDER;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.R) {
                lm.getCurrentLocation(provider, new CancellationSignal(), ContextCompat.getMainExecutor(ctx), l -> { fresh[0] = l; done.countDown(); });
            } else {
                lm.requestSingleUpdate(provider, l -> { fresh[0] = l; done.countDown(); }, Looper.getMainLooper());
            }
            done.await(LOCATE_TIMEOUT_MS, TimeUnit.MILLISECONDS);
        } catch (Exception ignored) {
            // no provider: fall back to the last known fix
        }
        if (fresh[0] != null) return fresh[0];
        return best != null && age(best) < OLD_FIX_MS ? best : null;
    }

    private static long age(Location l) {
        return System.currentTimeMillis() - l.getTime();
    }

    /* ---------- the phone's own voice and a buzz (only when the web code is not answering) ---------- */

    private static void vibrate(Context ctx) {
        try {
            Vibrator v = (Vibrator) ctx.getSystemService(Context.VIBRATOR_SERVICE);
            if (v == null) return;
            long[] pattern = { 0, 500, 250, 500, 250, 500 };
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) v.vibrate(VibrationEffect.createWaveform(pattern, -1));
            else v.vibrate(pattern, -1);
        } catch (Exception ignored) {
            // no vibrator
        }
    }

    private static synchronized void speak(Context ctx, String text) {
        final String tag = pick(ctx, "hi-IN", "mr-IN", "en-IN", "kn-IN");
        if (tts != null) { say(text, tag); return; }
        tts = new TextToSpeech(ctx, status -> { if (status == TextToSpeech.SUCCESS) say(text, tag); });
    }

    private static void say(String text, String tag) {
        try {
            tts.setLanguage(Locale.forLanguageTag(tag));
            tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, "ds-sos");
        } catch (Exception ignored) {
            // no voice engine: the island and the vibration still tell the rider
        }
    }

    private static synchronized void stopSpeaking() {
        try { if (tts != null) tts.stop(); } catch (Exception ignored) { /* nothing to stop */ }
    }
}
