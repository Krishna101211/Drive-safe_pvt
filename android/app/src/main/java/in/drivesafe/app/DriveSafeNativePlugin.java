package in.drivesafe.app;

import android.Manifest;
import android.content.ActivityNotFoundException;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.telephony.SmsManager;

import androidx.activity.result.ActivityResult;
import androidx.core.content.ContextCompat;

import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;

/**
 * DriveSafe's own Android plugin. Error messages passed to reject() are the same codes the web code
 * uses (no-speech, aborted, not-allowed, audio-capture, unsupported, network, unknown).
 *
 * Safety (design rule 7, team decision 27 Nov): a call is placed / an SMS is sent only for an action the
 * backend marked auto: true, which it does only after the rider said or tapped हाँ. It never controls other apps.
 */
@CapacitorPlugin(
    name = "DriveSafeNative",
    permissions = {
        @Permission(alias = "microphone", strings = { Manifest.permission.RECORD_AUDIO }),
        // asked the first time the rider confirms a call / an SMS with हाँ (guide 4.6)
        @Permission(alias = "phone", strings = { Manifest.permission.CALL_PHONE }),
        @Permission(alias = "sms", strings = { Manifest.permission.SEND_SMS }),
        // asked the first time the rider says "call <name>" / "message <name>" (guide 2c)
        @Permission(alias = "contacts", strings = { Manifest.permission.READ_CONTACTS }),
        // incoming calls by voice, three separate grants so one "deny" never disables the rest:
        // phone state = know a call rings / is on (DriveSafe stops listening during calls); call log = who is calling,
        // and for the SOS whether a call was picked up (0 s = no, so the next contact is called);
        // answer calls = answer / decline after हाँ / ना (Android 8+)
        @Permission(alias = "phonestate", strings = { Manifest.permission.READ_PHONE_STATE }),
        @Permission(alias = "calllog", strings = { Manifest.permission.READ_CALL_LOG }),
        @Permission(alias = "answercalls", strings = { Manifest.permission.ANSWER_PHONE_CALLS }),
        // SOS: the SMS to the emergency contacts carries where the rider is
        @Permission(alias = "location", strings = { Manifest.permission.ACCESS_FINE_LOCATION, Manifest.permission.ACCESS_COARSE_LOCATION })
    }
)
public class DriveSafeNativePlugin extends Plugin {

    private static DriveSafeNativePlugin instance;

    private final Handler main = new Handler(Looper.getMainLooper());
    private SpeechRecognizer recognizer;
    private PluginCall listenCall;
    private TextToSpeech tts;
    private boolean ttsReady = false;
    private final Map<String, PluginCall> speakCalls = new HashMap<>();
    private int utterance = 0;
    private HeadsetAudio headset;
    private android.media.session.MediaSession session;

    @Override
    public void load() {
        instance = this;
        tts = new TextToSpeech(getContext(), status -> ttsReady = status == TextToSpeech.SUCCESS);
        tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
            @Override public void onStart(String id) {}
            @Override public void onDone(String id) { finishSpeak(id); }
            @Override public void onError(String id) { finishSpeak(id); }
            @Override public void onStop(String id, boolean interrupted) { finishSpeak(id); }
        });
        headset = new HeadsetAudio(getContext(), main, state -> notifyListeners("headset", state));
    }

    /** Lets the island service send taps to the web code. */
    static void emit(String event) {
        DriveSafeNativePlugin p = instance;
        if (p != null) p.notifyListeners(event, new JSObject());
    }

    /** An event with words, e.g. "islandText": what Wispr Flow typed into the island's box. */
    static void emitText(String event, String text) {
        DriveSafeNativePlugin p = instance;
        if (p == null) return;
        JSObject o = new JSObject();
        o.put("text", text);
        p.notifyListeners(event, o);
    }

    /** Android back: the app's screens decide (setup = previous step, a card = close it). false = nobody listens. */
    static boolean backToJs() {
        DriveSafeNativePlugin p = instance;
        if (p == null || !p.hasListeners("backButton")) return false;
        p.notifyListeners("backButton", new JSObject());
        return true;
    }

    /** The rider's language (hi / mr / en): the phone's own SOS voice, SMS and notification follow it. */
    @PluginMethod
    public void setLang(PluginCall call) {
        Sos.setLang(getContext(), call.getString("lang", "hi"));
        call.resolve();
    }

    /** The Exit button: DriveSafe stops listening, the floating orb goes, and the app closes. */
    @PluginMethod
    public void exitApp(PluginCall call) {
        IslandService.requestStop();
        call.resolve();
        getActivity().runOnUiThread(() -> getActivity().finishAndRemoveTask());
    }

    /** Opens Android's Bluetooth settings (apps may not switch Bluetooth on / off themselves since Android 13). */
    @PluginMethod
    public void openBluetoothSettings(PluginCall call) {
        try {
            Intent i = new Intent(android.provider.Settings.ACTION_BLUETOOTH_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            getActivity().startActivity(i);
            call.resolve();
        } catch (Exception e) {
            call.reject("unavailable");
        }
    }

    /** Google Maps' own task (with its navigation) to the front. False when Maps is not installed. */
    private static boolean bringMapsForward(Context ctx) {
        Intent maps = ctx.getPackageManager().getLaunchIntentForPackage(MapsRouteHelper.MAPS);
        if (maps == null) return false;
        try {
            ctx.startActivity(maps.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED));
            return true;
        } catch (Exception e) {
            return false;
        }
    }

    /** After Maps came forward: try its close button every 0.5 s for up to ~2.5 s, then DriveSafe comes back either way. */
    private static void closeMapsSoon(Context ctx, int attempt) {
        new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> {
            if (MapsRouteHelper.exitNavigation()) backToDriveSafeSoon(ctx);
            else if (attempt >= 4) IslandService.openApp(ctx);
            else closeMapsSoon(ctx, attempt + 1);
        }, attempt == 0 ? 700 : 500);
    }

    /** Maps' close button was pressed: Maps may now ask "Exit navigation?" (the helper presses Yes, onAccessibilityEvent).
     * Come back to DriveSafe 1.2 s later, so that question is answered while Maps is still in front. */
    private static void backToDriveSafeSoon(Context ctx) {
        new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(() -> IslandService.openApp(ctx), 1200);
    }

    /** back on the home screen: go to the background like the home button (DriveSafe keeps listening while ON) */
    @PluginMethod
    public void minimize(PluginCall call) {
        getActivity().runOnUiThread(() -> getActivity().moveTaskToBack(true));
        call.resolve();
    }

    @Override
    protected void handleOnPause() {
        super.handleOnPause();
        notifyListeners("appPause", new JSObject());
    }

    @Override
    protected void handleOnResume() {
        super.handleOnResume();
        notifyListeners("appResume", new JSObject());
    }

    @Override
    protected void handleOnDestroy() {
        // the screen is gone (swiped away from recent apps, or closed by Android): the listening loop lived in it, so
        // free the mic and remove the floating Orion too, instead of a bubble that looks like it listens
        stopRecorder();
        IslandService.requestStop();
        main.post(() -> {
            if (recognizer != null) { recognizer.destroy(); recognizer = null; }
        });
        if (tts != null) { tts.stop(); tts.shutdown(); }
        main.post(() -> {
            if (headset != null) headset.release();
            stopCallWatch();
            if (session != null) { session.release(); session = null; }
        });
        if (instance == this) instance = null;
        super.handleOnDestroy();
    }

    /* ======================= speech -> text ======================= */

    @PluginMethod
    public void speechAvailable(PluginCall call) {
        JSObject r = new JSObject();
        r.put("available", SpeechRecognizer.isRecognitionAvailable(getContext()));
        call.resolve(r);
    }

    @PluginMethod
    public void listen(PluginCall call) {
        if (getPermissionState("microphone") != PermissionState.GRANTED) {
            call.reject("not-allowed");
            return;
        }
        if (!SpeechRecognizer.isRecognitionAvailable(getContext())) {
            call.reject("unsupported");
            return;
        }
        final String lang = call.getString("lang", "hi-IN");
        main.post(() -> {
            // only one listen at a time: a new one replaces the old one
            if (listenCall != null) { PluginCall old = listenCall; listenCall = null; old.reject("aborted"); }
            listenCall = call;
            if (recognizer == null) {
                recognizer = SpeechRecognizer.createSpeechRecognizer(getContext());
                recognizer.setRecognitionListener(new Listener());
            } else {
                recognizer.cancel();
            }
            Intent i = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE, lang);
            i.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, lang);
            i.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            i.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
            i.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, getContext().getPackageName());
            try {
                recognizer.startListening(i);
            } catch (Exception e) {
                rejectListen("unknown");
            }
        });
    }

    @PluginMethod
    public void stopListening(PluginCall call) {
        main.post(() -> {
            if (recognizer != null) recognizer.cancel();
            rejectListen("aborted");
        });
        call.resolve();
    }

    private void rejectListen(String code) {
        if (listenCall == null) return;
        PluginCall c = listenCall;
        listenCall = null;
        c.reject(code);
    }

    private class Listener implements RecognitionListener {
        @Override public void onReadyForSpeech(Bundle params) {}
        @Override public void onBeginningOfSpeech() {}
        @Override public void onRmsChanged(float rmsdB) {}
        @Override public void onBufferReceived(byte[] buffer) {}
        @Override public void onEndOfSpeech() {}
        @Override public void onEvent(int eventType, Bundle params) {}

        @Override
        public void onPartialResults(Bundle partial) {
            ArrayList<String> words = partial.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            if (words != null && !words.isEmpty() && !words.get(0).isEmpty()) {
                JSObject e = new JSObject();
                e.put("text", words.get(0));
                notifyListeners("speechPartial", e);
            }
        }

        @Override
        public void onResults(Bundle results) {
            ArrayList<String> words = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            float[] scores = results.getFloatArray(SpeechRecognizer.CONFIDENCE_SCORES);
            if (listenCall == null) return;
            if (words == null || words.isEmpty() || words.get(0).trim().isEmpty()) { rejectListen("no-speech"); return; }
            JSObject r = new JSObject();
            r.put("text", words.get(0));
            // some engines report -1 / 0 for "unknown": the web code treats 0 as "no confidence given"
            r.put("confidence", scores != null && scores.length > 0 && scores[0] > 0 ? scores[0] : 0);
            PluginCall c = listenCall;
            listenCall = null;
            c.resolve(r);
        }

        @Override
        public void onError(int error) {
            String code;
            switch (error) {
                case SpeechRecognizer.ERROR_NO_MATCH:
                case SpeechRecognizer.ERROR_SPEECH_TIMEOUT: code = "no-speech"; break;
                case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS: code = "not-allowed"; break;
                case SpeechRecognizer.ERROR_AUDIO: code = "audio-capture"; break;
                case SpeechRecognizer.ERROR_NETWORK:
                case SpeechRecognizer.ERROR_NETWORK_TIMEOUT:
                case SpeechRecognizer.ERROR_SERVER: code = "network"; break;
                case SpeechRecognizer.ERROR_CLIENT: code = "aborted"; break;
                case 12: /* ERROR_LANGUAGE_NOT_SUPPORTED */
                case 13: /* ERROR_LANGUAGE_UNAVAILABLE */ code = "unsupported"; break;
                default: code = "no-speech"; // busy / transient: listen again
            }
            rejectListen(code);
        }
    }

    /* ======================= recorder (guide 4.1): one sentence as 16 kHz WAV ======================= */

    /** Each recording has a number; any stop (OFF, a call, answering) moves the number on, so a stop is never lost. */
    private final java.util.concurrent.atomic.AtomicInteger recGen = new java.util.concurrent.atomic.AtomicInteger();
    private final Object recLock = new Object();
    private boolean recording = false; // guarded by recLock: only one AudioRecord at a time

    private void stopRecorder() { recGen.incrementAndGet(); }

    /**
     * Records ONE sentence and resolves { wav: base64, route: "bluetooth" | "phone", noisy, why }.
     * Runs in DriveSafe's own process, so it keeps working behind Maps while the foreground service (type
     * microphone) is running. VoiceDetector decides what is speech: silence, steady traffic, horns and passing
     * vehicles are never uploaded and never answered (rejects "no-speech").
     */
    @PluginMethod
    public void recordUtterance(PluginCall call) {
        if (getPermissionState("microphone") != PermissionState.GRANTED) { call.reject("not-allowed"); return; }
        final int maxWaitMs = call.getInt("maxWaitMs", 6000);
        final int endSilenceMs = call.getInt("endSilenceMs", 700);
        final int shortEndSilenceMs = call.getInt("shortEndSilenceMs", endSilenceMs); // after only a word or two
        final int minSpeechMs = call.getInt("minSpeechMs", 160);
        final int maxSpeechMs = call.getInt("maxSpeechMs", 8000);
        final int my = recGen.incrementAndGet(); // also stops any recording still running
        new Thread(() -> {
            synchronized (recLock) {
                while (recording) { try { recLock.wait(200); } catch (InterruptedException ignored) {} }
                if (recGen.get() != my) { call.reject("aborted"); return; } // stopped (or replaced) while waiting
                recording = true;
            }
            try {
                VoiceDetector vad = new VoiceDetector(minSpeechMs, endSilenceMs, shortEndSilenceMs, maxSpeechMs, maxWaitMs);
                boolean bt = headset != null && headset.micActive();
                byte[] wav = record(vad, bt, my);
                if (recGen.get() != my) { call.reject("aborted"); return; }
                if (wav == null) { call.reject("no-speech"); return; }
                JSObject r = new JSObject();
                r.put("wav", android.util.Base64.encodeToString(wav, android.util.Base64.NO_WRAP));
                r.put("route", lastRoute);
                r.put("noisy", vad.noisy());
                r.put("why", vad.verdict());
                // the name heard in the SOUND (on the phone): helps when speech-to-text mangles "Orion"
                OrionSpotter kws = OrionSpotter.get(getContext());
                r.put("orion", kws != null && wav.length > 44 && kws.heard(java.util.Arrays.copyOfRange(wav, 44, wav.length)));
                r.put("noise", lastNoise); // quiet | noisy | loud: how far the voice stood above the road
                r.put("snr", Math.round(lastSnr));
                call.resolve(r);
            } catch (SecurityException e) {
                call.reject("not-allowed");
            } catch (Exception e) {
                call.reject("audio-capture");
            } finally {
                synchronized (recLock) { recording = false; recLock.notifyAll(); }
            }
        }, "ds-recorder").start();
    }

    @PluginMethod
    public void stopRecording(PluginCall call) {
        stopRecorder();
        call.resolve();
    }

    private volatile String lastRoute = "phone";
    private volatile String lastNoise = "quiet";
    private volatile double lastSnr = 0;

    @android.annotation.SuppressLint("MissingPermission") // checked in recordUtterance()
    private android.media.AudioRecord openMic(int source, int rate) {
        int minBuf = android.media.AudioRecord.getMinBufferSize(rate, android.media.AudioFormat.CHANNEL_IN_MONO,
            android.media.AudioFormat.ENCODING_PCM_16BIT);
        android.media.AudioRecord rec = new android.media.AudioRecord(source, rate, android.media.AudioFormat.CHANNEL_IN_MONO,
            android.media.AudioFormat.ENCODING_PCM_16BIT, Math.max(minBuf * 2, 6400));
        if (rec.getState() != android.media.AudioRecord.STATE_INITIALIZED) { rec.release(); return null; }
        return rec;
    }

    private byte[] record(VoiceDetector vad, boolean bluetooth, int my) {
        final int rate = 16000;
        // headset mic: VOICE_COMMUNICATION follows the communication device (the headset). Phone: MIC, because many
        // phones give VOICE_RECOGNITION a very low, un-boosted level.
        android.media.AudioRecord rec = bluetooth
            ? openMic(android.media.MediaRecorder.AudioSource.VOICE_COMMUNICATION, rate) : null;
        lastRoute = rec != null ? "bluetooth" : "phone";
        if (rec == null) rec = openMic(android.media.MediaRecorder.AudioSource.MIC, rate);
        if (rec == null) throw new IllegalStateException("mic");
        android.media.audiofx.NoiseSuppressor ns = null;
        if (android.media.audiofx.NoiseSuppressor.isAvailable()) ns = android.media.audiofx.NoiseSuppressor.create(rec.getAudioSessionId());
        SileroGate silero = SileroGate.get(getContext()); // null = loudness only (the model could not load)
        if (silero != null) silero.reset();
        short[] frame = new short[rate / 50]; // 20 ms
        java.io.ByteArrayOutputStream pcm = new java.io.ByteArrayOutputStream();
        java.util.ArrayDeque<short[]> preRoll = new java.util.ArrayDeque<>(); // the 0.4 s just before speech
        boolean done = false;
        try {
            rec.startRecording();
            if (rec.getRecordingState() != android.media.AudioRecord.RECORDSTATE_RECORDING) {
                throw new IllegalStateException("mic busy"); // e.g. a phone call owns the microphone
            }
            while (recGen.get() == my && !done) {
                int n = rec.read(frame, 0, frame.length);
                if (n < 0) throw new IllegalStateException("mic lost " + n); // headset gone / mic taken: never spin
                if (n == 0) continue;
                boolean before = vad.inCandidate() || vad.isSpeaking();
                float p = silero != null ? silero.push(frame, n) : -1f; // is this a human voice? 0..1
                VoiceDetector.Event e = vad.push(VoiceDetector.rms(frame, n), p);
                switch (e) {
                    case CANDIDATE_START:
                        for (short[] f : preRoll) writeShorts(pcm, f, f.length); // keep the soft start of a name
                        preRoll.clear();
                        writeShorts(pcm, frame, n);
                        break;
                    case DROP: // a dip too long in the first word, or a flat sound (engine / horn): not speech
                        pcm.reset();
                        break;
                    case TIMEOUT:
                        return null;
                    case END:
                        writeShorts(pcm, frame, n);
                        done = true;
                        break;
                    default:
                        if (before || vad.inCandidate() || vad.isSpeaking()) writeShorts(pcm, frame, n);
                        else {
                            preRoll.addLast(java.util.Arrays.copyOf(frame, n));
                            if (preRoll.size() > 20) preRoll.removeFirst(); // 20 x 20 ms = 0.4 s
                        }
                }
            }
        } finally {
            try { rec.stop(); } catch (Exception ignored) {} // may never have started
            rec.release(); // always release the mic
            if (ns != null) ns.release();
        }
        if (bluetooth && !headset.micActive()) lastRoute = "phone"; // the headset dropped during this sentence
        // how far the voice stood above the road (the teammate's quiet / noisy / loud rule, on our detector's numbers)
        lastNoise = NoiseGate.level(vad.floorRms(), vad.speechRms(), 32768);
        lastSnr = VoiceDetector.db(vad.speechRms()) - VoiceDetector.db(Math.max(vad.floorRms(), 1));
        boolean ok = recGen.get() == my && vad.accept();
        android.util.Log.d("DSRecorder", "route=" + lastRoute + " floor=" + (int) vad.floorDb() + "dB peak=" + (int) vad.peakDb()
            + "dB " + vad.verdict());
        return ok ? wav(pcm.toByteArray(), rate) : null;
    }

    private static void writeShorts(java.io.ByteArrayOutputStream out, short[] s, int n) {
        java.nio.ByteBuffer b = java.nio.ByteBuffer.allocate(n * 2).order(java.nio.ByteOrder.LITTLE_ENDIAN);
        for (int i = 0; i < n; i++) b.putShort(s[i]);
        out.write(b.array(), 0, n * 2);
    }

    private static byte[] wav(byte[] pcm, int rate) {
        java.nio.ByteBuffer b = java.nio.ByteBuffer.allocate(44 + pcm.length).order(java.nio.ByteOrder.LITTLE_ENDIAN);
        b.put("RIFF".getBytes()).putInt(36 + pcm.length).put("WAVE".getBytes());
        b.put("fmt ".getBytes()).putInt(16).putShort((short) 1).putShort((short) 1).putInt(rate).putInt(rate * 2)
            .putShort((short) 2).putShort((short) 16);
        b.put("data".getBytes()).putInt(pcm.length).put(pcm);
        return b.array();
    }

    /* ======================= play Sarvam's voice (works behind other apps) ======================= */

    private android.media.MediaPlayer player;
    private PluginCall playCall;
    private final Runnable playTimeout = this::finishPlay;

    /** Plays a WAV (base64) and resolves when it has finished. A web page cannot play audio reliably in the background. */
    @PluginMethod
    public void playAudio(PluginCall call) {
        String b64 = call.getString("wav", "");
        if (b64 == null || b64.isEmpty()) { call.resolve(); return; }
        main.post(() -> {
            finishPlay();
            try {
                java.io.File f = java.io.File.createTempFile("ds-voice", ".wav", getContext().getCacheDir());
                try (java.io.FileOutputStream out = new java.io.FileOutputStream(f)) {
                    out.write(android.util.Base64.decode(b64, android.util.Base64.DEFAULT));
                }
                playCall = call;
                player = new android.media.MediaPlayer();
                player.setAudioAttributes(voiceAttributes());
                player.setDataSource(f.getAbsolutePath());
                player.setOnCompletionListener(mp -> { f.delete(); finishPlay(); });
                player.setOnErrorListener((mp, w, e) -> { f.delete(); finishPlay(); return true; });
                player.prepare();
                // safety net (native, not a web timer): never let a stuck player block the voice loop
                main.postDelayed(playTimeout, player.getDuration() + 3000L);
                player.start();
            } catch (Exception e) {
                finishPlay();
                call.reject("audio");
            }
        });
    }

    /** With the headset mic in use, replies are "voice communication" so they play in the headset too. */
    private android.media.AudioAttributes voiceAttributes() {
        boolean bt = headset != null && headset.micActive();
        return new android.media.AudioAttributes.Builder()
            .setUsage(bt ? android.media.AudioAttributes.USAGE_VOICE_COMMUNICATION : android.media.AudioAttributes.USAGE_ASSISTANT)
            .setContentType(android.media.AudioAttributes.CONTENT_TYPE_SPEECH).build();
    }

    @PluginMethod
    public void stopAudio(PluginCall call) {
        main.post(this::finishPlay);
        call.resolve();
    }

    private void finishPlay() {
        main.removeCallbacks(playTimeout);
        if (player != null) {
            try { player.release(); } catch (Exception ignored) {}
            player = null;
        }
        if (playCall != null) {
            PluginCall c = playCall;
            playCall = null;
            c.resolve();
        }
    }

    /* ======================= text -> speech ======================= */

    @PluginMethod
    public void speak(PluginCall call) {
        String text = call.getString("text", "");
        String lang = call.getString("lang", "hi-IN");
        if (!ttsReady || text == null || text.isEmpty()) { call.resolve(); return; }
        Locale locale = Locale.forLanguageTag(lang);
        int ok = tts.isLanguageAvailable(locale);
        if (ok >= TextToSpeech.LANG_AVAILABLE) tts.setLanguage(locale);
        tts.setAudioAttributes(voiceAttributes());
        String id = "u" + (++utterance);
        synchronized (speakCalls) { speakCalls.put(id, call); }
        if (tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, id) != TextToSpeech.SUCCESS) finishSpeak(id);
    }

    @PluginMethod
    public void stopSpeaking(PluginCall call) {
        if (tts != null) tts.stop();
        synchronized (speakCalls) {
            for (PluginCall c : speakCalls.values()) c.resolve();
            speakCalls.clear();
        }
        call.resolve();
    }

    private void finishSpeak(String id) {
        PluginCall c;
        synchronized (speakCalls) { c = speakCalls.remove(id); }
        if (c != null) c.resolve();
    }

    /* ======================= hand-off ======================= */

    /** Is "change route by voice" (MapsRouteHelper) turned on in Settings → Accessibility? */
    @PluginMethod
    public void mapsHelperState(PluginCall call) {
        String on = android.provider.Settings.Secure.getString(getContext().getContentResolver(),
            android.provider.Settings.Secure.ENABLED_ACCESSIBILITY_SERVICES);
        JSObject r = new JSObject();
        r.put("enabled", on != null && on.contains(getContext().getPackageName() + "/") && on.contains("MapsRouteHelper"));
        call.resolve(r);
    }

    /** Opens Settings → Accessibility, where the rider turns on "DriveSafe · change route by voice" once. */
    @PluginMethod
    public void openMapsHelperSettings(PluginCall call) {
        Intent i = new Intent(android.provider.Settings.ACTION_ACCESSIBILITY_SETTINGS).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        getContext().startActivity(i);
        call.resolve();
    }

    @PluginMethod
    public void openUrl(PluginCall call) {
        String url = call.getString("url", "");
        JSObject r = new JSObject();
        r.put("opened", openView(url));
        call.resolve(r);
    }

    private boolean openView(String url) {
        Context ctx = getContext();
        try {
            Intent i = new Intent(url.startsWith("tel:") ? Intent.ACTION_DIAL : Intent.ACTION_VIEW, Uri.parse(url));
            if (url.startsWith("google.navigation:")) {
                i.setPackage("com.google.android.apps.maps");
                MapsRouteHelper.routeStarted(); // a new route: Maps may ask "Exit navigation?" (pressed Yes for the rider)
            }
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            ctx.startActivity(i);
            return true;
        } catch (ActivityNotFoundException e) {
            if (url.startsWith("google.navigation:")) {
                // no Google Maps app: open the same place in the browser instead
                String q = Uri.parse(url.replace("google.navigation:", "google.navigation://x?")).getQueryParameter("q");
                return openView("https://www.google.com/maps/dir/?api=1&dir_action=navigate&destination=" + Uri.encode(q == null ? "" : q));
            }
            return false;
        } catch (Exception e) {
            return false;
        }
    }

    /**
     * Carries out the backend's action (docs/ANDROID_DEVELOPER_GUIDE.md 4.3 and 4.6).
     * - directions / search / maps: ACTION_VIEW android_uri in Google Maps, web_url in the browser if Maps is missing
     * - call: auto == true (the server only sets it after the rider's हाँ) -> ACTION_CALL, else / no permission -> dialer
     * - message: auto + channel "sms" -> SmsManager sends it, else / no permission -> composer or Telegram link
     * Resolves { result: opened | called | dialer | sent | composer | failed }.
     */
    private String lastAutoKey = "";
    private long lastAutoAt = 0;

    @PluginMethod
    public void act(PluginCall call) {
        String type = call.getString("type", "");
        boolean auto = Boolean.TRUE.equals(call.getBoolean("auto", false));
        if ("sos".equals(type)) { doSos(call, auto); return; } // has its own guard: one SOS per minute
        if (auto) {
            // safety: the same call / SMS is never carried out twice within 5 s (e.g. a double "हाँ")
            String key = type + "|" + call.getString("android_uri", "") + "|" + call.getString("message", "");
            long now = android.os.SystemClock.elapsedRealtime();
            synchronized (this) {
                if (key.equals(lastAutoKey) && now - lastAutoAt < 5000) {
                    JSObject r = new JSObject();
                    r.put("result", "duplicate");
                    call.resolve(r);
                    return;
                }
                lastAutoKey = key;
                lastAutoAt = now;
            }
        }
        // a permission prompt cannot appear while another app (Maps) is in front: then act at once with what is allowed
        // (no permission -> the dial screen / composer), instead of waiting for a prompt nobody will see
        boolean inFront = getActivity() != null && getActivity().hasWindowFocus();
        if (!inFront) { doAct(call); return; }
        if (("answer_call".equals(type) || "reject_call".equals(type)) && Build.VERSION.SDK_INT >= 26
                && getPermissionState("answercalls") != PermissionState.GRANTED) {
            requestPermissionForAlias("answercalls", call, "actAfterPermission");
            return;
        }
        if ("call".equals(type) && auto && getPermissionState("phone") != PermissionState.GRANTED) {
            requestPermissionForAlias("phone", call, "actAfterPermission");
            return;
        }
        if ("message".equals(type) && auto && "sms".equals(call.getString("channel", ""))
                && getPermissionState("sms") != PermissionState.GRANTED) {
            requestPermissionForAlias("sms", call, "actAfterPermission");
            return;
        }
        doAct(call);
    }

    @PermissionCallback
    private void actAfterPermission(PluginCall call) {
        doAct(call); // refused -> doAct falls back to the dialer / composer (the rider taps)
    }

    private void doAct(PluginCall call) {
        String type = call.getString("type", "");
        String uri = call.getString("android_uri", "");
        String web = call.getString("web_url", "");
        boolean auto = Boolean.TRUE.equals(call.getBoolean("auto", false));
        Context ctx = getContext();
        String result;
        try {
            if ("call".equals(type)) {
                boolean canCall = auto && getPermissionState("phone") == PermissionState.GRANTED;
                if (canCall && placeCall(Uri.parse(uri))) {
                    result = "called";
                } else {
                    Intent i = new Intent(canCall ? Intent.ACTION_CALL : Intent.ACTION_DIAL, Uri.parse(uri));
                    ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    result = canCall ? "called" : "dialer";
                }
            } else if ("close_maps".equals(type)) {
                // "Orion, maps band karo": press Maps' own exit (needs the Maps helper switched on), then come back
                if (MapsRouteHelper.exitNavigation()) {
                    backToDriveSafeSoon(ctx); // first let the helper answer Maps' "Exit navigation?" with Yes
                    result = "closed";
                } else if (MapsRouteHelper.isOn() && bringMapsForward(ctx)) {
                    // Maps was behind DriveSafe (the rider was looking at DriveSafe): bring it forward, press its
                    // close button once it is drawn, then come back to DriveSafe
                    closeMapsSoon(ctx, 0);
                    result = "closing";
                } else {
                    IslandService.openApp(ctx);
                    result = "front";
                }
            } else if ("close_app".equals(type)) {
                IslandService.openApp(ctx); // the app DriveSafe opened goes behind; DriveSafe is in front again
                result = "front";
            } else if ("message".equals(type)) {
                String phone = call.getString("phone", "");
                String message = call.getString("message", "");
                boolean canSend = auto && "sms".equals(call.getString("channel", ""))
                    && getPermissionState("sms") == PermissionState.GRANTED && phone != null && !phone.isEmpty();
                if (canSend) {
                    SmsManager sms = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                        ? ctx.getSystemService(SmsManager.class) : SmsManager.getDefault();
                    ArrayList<String> parts = sms.divideMessage(message); // long Hindi text -> several parts
                    sms.sendMultipartTextMessage(phone, null, parts, null, null);
                    result = "sent";
                } else {
                    result = openView(uri) ? "composer" : (openView(call.getString("fallback_url", "")) ? "composer" : "failed");
                }
            } else if ("answer_call".equals(type)) {
                result = answerRinging() ? "answered" : "failed";
            } else if ("reject_call".equals(type)) {
                result = declineRinging(call.getString("phone", ""), call.getString("message", "")) ? "declined" : "failed";
            } else if ("open_app".equals(type)) {
                // "Orion, WhatsApp kholo": that app by its package; not installed -> its Play Store page
                Intent launch = ctx.getPackageManager().getLaunchIntentForPackage(call.getString("app_package", ""));
                if (launch != null) {
                    ctx.startActivity(launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                    result = "opened";
                } else {
                    result = openView(call.getString("fallback_url", "")) ? "store" : "failed";
                }
            } else if ("ride".equals(type)) {
                result = openRide(uri, call.getString("app_package", ""), call.getString("fallback_url", "")) ? "opened" : "failed";
            } else {
                result = openMaps(uri, web) ? "opened" : "failed";
            }
        } catch (Exception e) {
            result = "failed";
        }
        JSObject r = new JSObject();
        r.put("result", result);
        call.resolve(r);
    }

    /* ======================= safety: SOS, crash check, emergency contacts ======================= */

    /**
     * The backend's "sos" action (see Sos.java).
     * auto + delay_s > 0: start the countdown (the rider can still say ना)   -> { result: "armed" }
     * auto + delay_s == 0: send now                                          -> { result: "sos" }
     * not auto (no emergency contacts, or a tap on the hand-off button): the dial screen opens, the rider taps Call.
     */
    private void doSos(PluginCall call, boolean auto) {
        Context ctx = getContext();
        JSObject r = new JSObject();
        com.getcapacitor.JSArray people = call.getArray("contacts");
        if (auto && people != null && people.length() > 0) {
            Sos.save(ctx, people.toString(), call.getString("message", "")); // keep the phone's copy in step
        }
        if (!auto) {
            String phone = call.getString("phone", Sos.EMERGENCY_NUMBER);
            Sos.dial(ctx, phone == null || phone.isEmpty() ? Sos.EMERGENCY_NUMBER : phone);
            r.put("result", "dialer");
        } else if (call.getInt("delay_s", 0) > 0) {
            Sos.ack(); // the web code is talking to the rider: the phone's own voice stays quiet
            Sos.arm(ctx, call.getInt("delay_s", 0));
            r.put("result", "armed");
        } else {
            Sos.fire(ctx, false);
            r.put("result", "sos");
        }
        call.resolve(r);
    }

    /** The rider's emergency contacts, saved on the phone so an SOS works with no server: { contacts: [{name, phone}], message }. */
    @PluginMethod
    public void setEmergency(PluginCall call) {
        com.getcapacitor.JSArray people = call.getArray("contacts");
        Sos.save(getContext(), people == null ? "[]" : people.toString(), call.getString("message", ""));
        call.resolve();
    }

    /** The rider is fine / said ना: stop the countdown. Resolves { cancelled } (false = none was running). */
    @PluginMethod
    public void sosCancel(PluginCall call) {
        JSObject r = new JSObject();
        r.put("cancelled", Sos.cancel());
        call.resolve(r);
    }

    /** The web code heard "crashDetected" and asks the rider itself (so the phone's own voice stays quiet). */
    @PluginMethod
    public void crashAck(PluginCall call) {
        Sos.ack();
        call.resolve();
    }

    /** Starts the crash check as if the phone had fallen: for testing and as a demo backup. */
    @PluginMethod
    public void crashTest(PluginCall call) {
        Sos.crash(getContext());
        call.resolve();
    }

    /**
     * Cab app (v3). Uber: its official deep link opens "Choose a ride" with the drop filled in. Ola / Rapido: no public
     * drop link, so the app just opens. Not installed: its Play Store page. The rider taps Confirm in the cab app:
     * DriveSafe never books by itself.
     */
    private boolean openRide(String uri, String pkg, String store) {
        Context ctx = getContext();
        if (uri != null && !uri.isEmpty()) {
            try {
                Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(uri));
                if (pkg != null && !pkg.isEmpty()) i.setPackage(pkg);
                ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                return true;
            } catch (ActivityNotFoundException ignored) {
                // fall through: launch by package, then the Play Store
            }
        }
        if (pkg != null && !pkg.isEmpty()) {
            Intent launch = ctx.getPackageManager().getLaunchIntentForPackage(pkg);
            if (launch != null) {
                ctx.startActivity(launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                return true;
            }
        }
        return store != null && !store.isEmpty() && openView(store);
    }

    /** Google Maps first (turn-by-turn starts at once); the browser when Maps is not installed. */
    private boolean openMaps(String uri, String web) {
        Context ctx = getContext();
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, Uri.parse(uri)).setPackage("com.google.android.apps.maps");
            if (uri.startsWith("google.navigation:")) MapsRouteHelper.routeStarted();
            ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
            return true;
        } catch (ActivityNotFoundException e) {
            return openView(web.isEmpty() ? uri : web);
        }
    }

    @PluginMethod
    public void launchApp(PluginCall call) {
        String pkg = call.getString("packageName", "");
        JSObject r = new JSObject();
        Intent i = getContext().getPackageManager().getLaunchIntentForPackage(pkg);
        if (i == null) { r.put("opened", false); call.resolve(r); return; }
        i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
        try { getContext().startActivity(i); r.put("opened", true); } catch (Exception e) { r.put("opened", false); }
        call.resolve(r);
    }

    @PluginMethod
    public void isInstalled(PluginCall call) {
        String pkg = call.getString("packageName", "");
        JSObject r = new JSObject();
        boolean installed;
        try {
            getContext().getPackageManager().getPackageInfo(pkg, 0);
            installed = true;
        } catch (PackageManager.NameNotFoundException e) {
            installed = false;
        }
        r.put("installed", installed);
        call.resolve(r);
    }

    /* ======================= all permissions at the start (team decision 28 Nov) ======================= */

    private static final String[] ALL = { "microphone", "contacts", "phone", "sms", "location", "phonestate", "calllog" };

    /** Asks for microphone, contacts, phone calls, SMS and location in one go; resolves which ones were allowed. */
    @PluginMethod
    public void requestAll(PluginCall call) {
        java.util.List<String> a = new java.util.ArrayList<>(java.util.Arrays.asList(ALL));
        if (Build.VERSION.SDK_INT >= 26) a.add("answercalls"); // does not exist on Android 7
        requestPermissionForAliases(a.toArray(new String[0]), call, "allResult");
    }

    @PermissionCallback
    private void allResult(PluginCall call) {
        JSObject r = new JSObject();
        for (String alias : new String[] { "microphone", "contacts", "phone", "sms", "location", "phonestate", "calllog", "answercalls" }) {
            r.put(alias, getPermissionState(alias) == PermissionState.GRANTED);
        }
        r.put("calls", getPermissionState("phonestate") == PermissionState.GRANTED); // call detection works
        call.resolve(r);
    }

    /* ======================= contacts (guide 2c: profile.contacts) ======================= */

    /** Asks for the Contacts permission if needed, then resolves { granted, contacts: [{name, phone}] } (max 200). */
    @PluginMethod
    public void loadContacts(PluginCall call) {
        if (getPermissionState("contacts") == PermissionState.GRANTED) { readContacts(call); return; }
        requestPermissionForAlias("contacts", call, "contactsResult");
    }

    @PermissionCallback
    private void contactsResult(PluginCall call) {
        if (getPermissionState("contacts") == PermissionState.GRANTED) readContacts(call);
        else { JSObject r = new JSObject(); r.put("granted", false); r.put("contacts", new com.getcapacitor.JSArray()); call.resolve(r); }
    }

    private void readContacts(PluginCall call) {
        new Thread(() -> {
            com.getcapacitor.JSArray list = new com.getcapacitor.JSArray();
            java.util.HashSet<String> seen = new java.util.HashSet<>();
            String[] cols = {
                android.provider.ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                android.provider.ContactsContract.CommonDataKinds.Phone.NUMBER,
            };
            // favourites first, then A-Z (LAST_TIME_CONTACTED is empty since Android 10)
            String order = android.provider.ContactsContract.Contacts.STARRED + " DESC, "
                + android.provider.ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME + " ASC";
            try (android.database.Cursor c = getContext().getContentResolver().query(
                    android.provider.ContactsContract.CommonDataKinds.Phone.CONTENT_URI, cols, null, null, order)) {
                while (c != null && c.moveToNext() && list.length() < 200) {
                    String name = c.getString(0);
                    String phone = normalizePhone(c.getString(1));
                    if (name == null || name.trim().isEmpty() || phone == null) continue;
                    String key = name.trim().toLowerCase(Locale.ROOT);
                    if (!seen.add(key)) continue; // one number per name
                    JSObject o = new JSObject();
                    o.put("name", name.trim().length() > 60 ? name.trim().substring(0, 60) : name.trim());
                    o.put("phone", phone);
                    list.put(o);
                }
            } catch (Exception ignored) {
                // no contacts provider: send none (the server then uses its demo contacts)
            }
            JSObject r = new JSObject();
            r.put("granted", true);
            r.put("contacts", list);
            call.resolve(r);
        }, "ds-contacts").start();
    }

    /**
     * Searches ALL the rider's contacts (not just the first 200 that loadContacts sends to the server), the way the
     * phone's own Contacts app does: by any part of the name or the number. { contacts: [{name, phone}] }, max 50.
     */
    @PluginMethod
    public void searchContacts(PluginCall call) {
        String q = call.getString("query", "");
        if (getPermissionState("contacts") != PermissionState.GRANTED || q == null || q.trim().isEmpty()) {
            JSObject r = new JSObject(); r.put("contacts", new com.getcapacitor.JSArray()); call.resolve(r); return;
        }
        new Thread(() -> {
            com.getcapacitor.JSArray list = new com.getcapacitor.JSArray();
            java.util.HashSet<String> seen = new java.util.HashSet<>();
            Uri u = Uri.withAppendedPath(android.provider.ContactsContract.CommonDataKinds.Phone.CONTENT_FILTER_URI, Uri.encode(q.trim()));
            String[] cols = { android.provider.ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME,
                android.provider.ContactsContract.CommonDataKinds.Phone.NUMBER };
            try (android.database.Cursor c = getContext().getContentResolver().query(u, cols, null, null,
                    android.provider.ContactsContract.CommonDataKinds.Phone.DISPLAY_NAME + " ASC")) {
                while (c != null && c.moveToNext() && list.length() < 50) {
                    String name = c.getString(0);
                    String phone = normalizePhone(c.getString(1));
                    if (name == null || name.trim().isEmpty() || phone == null || !seen.add(phone)) continue;
                    JSObject o = new JSObject();
                    o.put("name", name.trim().length() > 60 ? name.trim().substring(0, 60) : name.trim());
                    o.put("phone", phone);
                    list.put(o);
                }
            } catch (Exception ignored) {}
            JSObject r = new JSObject();
            r.put("contacts", list);
            call.resolve(r);
        }, "ds-contact-search").start();
    }

    /**
     * "Who called me?": the latest missed call of the last 24 hours, else the latest incoming call. Only this one call
     * leaves the phone (for the spoken answer). name = the contact's name, or "" for an unsaved number (DriveSafe then
     * says "unknown number"). Needs the call-log permission.
     */
    @PluginMethod
    public void lastCall(PluginCall call) {
        JSObject r = new JSObject();
        if (getPermissionState("calllog") != PermissionState.GRANTED) { r.put("found", false); r.put("granted", false); call.resolve(r); return; }
        new Thread(() -> {
            JSObject out = new JSObject();
            out.put("granted", true);
            out.put("found", false);
            String[] cols = { android.provider.CallLog.Calls.NUMBER, android.provider.CallLog.Calls.CACHED_NAME,
                android.provider.CallLog.Calls.TYPE, android.provider.CallLog.Calls.DATE };
            long now = System.currentTimeMillis();
            String[] best = null; // number, cached name, kind, date
            try (android.database.Cursor c = getContext().getContentResolver().query(android.provider.CallLog.Calls.CONTENT_URI,
                    cols, null, null, android.provider.CallLog.Calls.DATE + " DESC")) {
                int seen = 0;
                while (c != null && c.moveToNext() && seen++ < 30) {
                    int type = c.getInt(2);
                    long date = c.getLong(3);
                    boolean missed = type == android.provider.CallLog.Calls.MISSED_TYPE || type == android.provider.CallLog.Calls.REJECTED_TYPE;
                    boolean incoming = type == android.provider.CallLog.Calls.INCOMING_TYPE;
                    if (missed && now - date < 24L * 3600_000L) { best = new String[] { c.getString(0), c.getString(1), "missed", String.valueOf(date) }; break; }
                    if (best == null && (incoming || missed)) best = new String[] { c.getString(0), c.getString(1), missed ? "missed" : "incoming", String.valueOf(date) };
                }
            } catch (Exception ignored) {}
            if (best != null && best[0] != null && !best[0].isEmpty()) {
                String name = best[1] != null && !best[1].trim().isEmpty() ? best[1].trim() : contactName(best[0]);
                out.put("found", true);
                out.put("name", name.length() > 60 ? name.substring(0, 60) : name);
                out.put("phone", normalizeOrRaw(best[0]));
                out.put("kind", best[2]);
                out.put("minutesAgo", (int) Math.max(0, (now - Long.parseLong(best[3])) / 60000L));
            }
            call.resolve(out);
        }, "ds-last-call").start();
    }

    /** "098765 43210" -> "+919876543210"; keeps other country codes; null when it is not a phone number. */
    private static String normalizePhone(String raw) {
        if (raw == null) return null;
        String d = raw.replaceAll("[^0-9+]", "");
        if (d.startsWith("00")) d = "+" + d.substring(2);
        if (d.startsWith("+")) return d.length() >= 8 && d.length() <= 16 ? d : null;
        if (d.startsWith("0") && d.length() == 11) d = d.substring(1);
        if (d.length() == 10) return "+91" + d;
        return d.length() >= 8 && d.length() <= 15 ? "+" + d : null;
    }

    /* ======================= microphone permission ======================= */

    @PluginMethod
    public void checkMic(PluginCall call) {
        JSObject r = new JSObject();
        r.put("granted", getPermissionState("microphone") == PermissionState.GRANTED);
        call.resolve(r);
    }

    @PluginMethod
    public void requestMic(PluginCall call) {
        if (getPermissionState("microphone") == PermissionState.GRANTED) { checkMic(call); return; }
        requestPermissionForAlias("microphone", call, "micResult");
    }

    @PermissionCallback
    private void micResult(PluginCall call) {
        checkMic(call);
    }

    /* ======================= floating island ======================= */

    private boolean overlayAllowed() {
        return Build.VERSION.SDK_INT < Build.VERSION_CODES.M || Settings.canDrawOverlays(getContext());
    }

    @PluginMethod
    public void canDrawOverlays(PluginCall call) {
        JSObject r = new JSObject();
        r.put("granted", overlayAllowed());
        call.resolve(r);
    }

    @PluginMethod
    public void requestOverlay(PluginCall call) {
        if (overlayAllowed()) { canDrawOverlays(call); return; }
        Intent i = new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION, Uri.parse("package:" + getContext().getPackageName()));
        startActivityForResult(call, i, "overlayResult");
    }

    @ActivityCallback
    private void overlayResult(PluginCall call, ActivityResult result) {
        if (call == null) return;
        canDrawOverlays(call);
    }

    @PluginMethod
    public void islandStart(PluginCall call) {
        IslandService.cancelStop();
        Intent i = new Intent(getContext(), IslandService.class);
        try {
            ContextCompat.startForegroundService(getContext(), i);
            call.resolve();
        } catch (Exception e) {
            call.reject("unknown");
        }
    }

    @PluginMethod
    public void islandStop(PluginCall call) {
        // never stopService() from outside: if the service has not called startForeground() yet, Android would crash
        // the app (ForegroundServiceDidNotStartInTimeException). The service stops itself once it is foreground.
        IslandService.requestStop();
        call.resolve();
    }

    @PluginMethod
    public void islandVisible(PluginCall call) {
        boolean visible = Boolean.TRUE.equals(call.getBoolean("visible", false));
        IslandService.setVisible(visible && overlayAllowed());
        call.resolve();
    }

    /** The app's theme: the floating card and Wispr box are dark at night too. */
    @PluginMethod
    public void islandTheme(PluginCall call) {
        boolean dark = Boolean.TRUE.equals(call.getBoolean("dark", false));
        IslandService.setDark(dark);
        // the status bar and the gesture bar take the colours of the Orion sky at the top and bottom of the screen
        // (night: AN-*, bright: AB-*), with dark or light icons to match
        android.app.Activity a = getActivity();
        if (a != null) a.runOnUiThread(() -> {
            android.view.Window w = a.getWindow();
            int top = android.graphics.Color.parseColor(dark ? "#121641" : "#E3E5FF");
            int bottom = android.graphics.Color.parseColor(dark ? "#08111F" : "#FFF5EA");
            // Capacitor draws edge to edge and pads the window: the bars show the window's own background, so that
            // background is the sky (top colour under the status bar, bottom colour under the gesture bar)
            w.getDecorView().setBackground(new android.graphics.drawable.GradientDrawable(
                android.graphics.drawable.GradientDrawable.Orientation.TOP_BOTTOM, new int[] { top, bottom }));
            w.setStatusBarColor(android.graphics.Color.TRANSPARENT);
            w.setNavigationBarColor(android.graphics.Color.TRANSPARENT);
            androidx.core.view.WindowInsetsControllerCompat c = androidx.core.view.WindowCompat.getInsetsController(w, w.getDecorView());
            c.setAppearanceLightStatusBars(!dark);
            c.setAppearanceLightNavigationBars(!dark);
        });
        call.resolve();
    }

    /** Wispr mode: show the text box on the island (Wispr Flow types into it while DriveSafe is in the background). */
    @PluginMethod
    public void islandWispr(PluginCall call) {
        IslandService.setWispr(Boolean.TRUE.equals(call.getBoolean("enabled", false)), call.getString("hint", ""),
            call.getString("send", ""), call.getString("help", ""));
        call.resolve();
    }

    @PluginMethod
    public void islandUpdate(PluginCall call) {
        IslandService.update(
            call.getString("mode", "idle"),
            call.getString("title", ""),
            call.getString("text", ""),
            call.getString("yes", "हाँ"),
            call.getString("no", "ना")
        );
        call.resolve();
    }

    /* ======================= incoming calls by voice ======================= */

    private android.content.BroadcastReceiver callReceiver;
    private volatile String callState = "idle";
    private boolean ringAnnounced = false;
    private final Runnable ringWithoutNumber = () -> announceRing(null);

    /**
     * While DriveSafe is ON: "incomingCall" {name, phone} when the phone rings (name "" = not in contacts), and
     * "callState" {state: ringing | offhook | idle}. During a call (offhook) DriveSafe never records: the call owns
     * the microphone and the Bluetooth headset. Needs the "calls" permission (asked with the others at the start).
     */
    @PluginMethod
    public void watchCalls(PluginCall call) {
        boolean on = Boolean.TRUE.equals(call.getBoolean("enabled", false));
        main.post(() -> {
            if (on && getPermissionState("phonestate") == PermissionState.GRANTED) startCallWatch();
            else if (!on) stopCallWatch();
            JSObject r = new JSObject();
            r.put("watching", callReceiver != null);
            call.resolve(r);
        });
    }

    private void startCallWatch() {
        if (callReceiver != null) return;
        callReceiver = new android.content.BroadcastReceiver() {
            @Override
            public void onReceive(Context c, Intent i) {
                String st = i.getStringExtra(android.telephony.TelephonyManager.EXTRA_STATE);
                @SuppressWarnings("deprecation")
                String number = i.getStringExtra(android.telephony.TelephonyManager.EXTRA_INCOMING_NUMBER);
                onPhoneState(st, number);
            }
        };
        android.content.IntentFilter f = new android.content.IntentFilter(android.telephony.TelephonyManager.ACTION_PHONE_STATE_CHANGED);
        if (Build.VERSION.SDK_INT >= 33) getContext().registerReceiver(callReceiver, f, Context.RECEIVER_EXPORTED);
        else getContext().registerReceiver(callReceiver, f);
        // switched ON in the middle of a call: start from the real state (never listen into a call that is on)
        try {
            android.telephony.TelephonyManager tm = (android.telephony.TelephonyManager) getContext().getSystemService(Context.TELEPHONY_SERVICE);
            @SuppressWarnings("deprecation") int cs = tm.getCallState();
            if (cs == android.telephony.TelephonyManager.CALL_STATE_OFFHOOK) onPhoneState(android.telephony.TelephonyManager.EXTRA_STATE_OFFHOOK, null);
        } catch (Exception ignored) {}
    }

    private void stopCallWatch() {
        if (callReceiver == null) return;
        try { getContext().unregisterReceiver(callReceiver); } catch (Exception ignored) {}
        callReceiver = null;
        main.removeCallbacks(ringWithoutNumber);
        callState = "idle";      // OFF during a call: the IDLE event will not come to us any more
        ringAnnounced = false;
        if (headset != null) headset.clearCall();
    }

    /** Android sends RINGING twice (without, then with the number): announce once, with the number if it comes. */
    private void onPhoneState(String st, String number) {
        String state = android.telephony.TelephonyManager.EXTRA_STATE_RINGING.equals(st) ? "ringing"
            : android.telephony.TelephonyManager.EXTRA_STATE_OFFHOOK.equals(st) ? "offhook" : "idle";
        if ("ringing".equals(state)) {
            if (!"ringing".equals(callState)) { ringAnnounced = false; emitCallState(state); }
            callState = state;
            if (ringAnnounced) return;
            if (number != null && !number.isEmpty()) { main.removeCallbacks(ringWithoutNumber); announceRing(number); }
            else { main.removeCallbacks(ringWithoutNumber); main.postDelayed(ringWithoutNumber, 700); }
            return;
        }
        main.removeCallbacks(ringWithoutNumber);
        if (state.equals(callState)) return;
        callState = state;
        if ("offhook".equals(state)) {
            stopRecorder();                 // never record a phone call
            headset.pauseForCall();         // the call owns the Bluetooth headset now
        } else {
            headset.resumeAfterCall();      // call over: DriveSafe takes the headset mic back (if it had it)
        }
        emitCallState(state);
    }

    private void announceRing(String number) {
        if (ringAnnounced || !"ringing".equals(callState)) return;
        ringAnnounced = true;
        JSObject e = new JSObject();
        e.put("phone", number == null ? "" : normalizeOrRaw(number));
        e.put("name", number == null ? "" : contactName(number));
        notifyListeners("incomingCall", e);
    }

    private void emitCallState(String state) {
        JSObject e = new JSObject();
        e.put("state", state);
        notifyListeners("callState", e);
    }

    private static String normalizeOrRaw(String n) {
        String p = normalizePhone(n);
        return p != null ? p : n;
    }

    /** The caller's name from the rider's contacts, or "" (then DriveSafe says "unknown number"). */
    private String contactName(String number) {
        if (getPermissionState("contacts") != PermissionState.GRANTED) return "";
        Uri u = Uri.withAppendedPath(android.provider.ContactsContract.PhoneLookup.CONTENT_FILTER_URI, Uri.encode(number));
        try (android.database.Cursor c = getContext().getContentResolver().query(u,
                new String[] { android.provider.ContactsContract.PhoneLookup.DISPLAY_NAME }, null, null, null)) {
            if (c != null && c.moveToFirst()) {
                String name = c.getString(0);
                return name == null ? "" : (name.length() > 60 ? name.substring(0, 60) : name);
            }
        } catch (Exception ignored) {}
        return "";
    }

    /**
     * The rider's call after "हाँ". TelecomManager.placeCall is not an activity start, so it works while Maps is in front
     * (Android blocks a background app from opening the call screen). On speaker unless a headset is connected.
     */
    @android.annotation.SuppressLint("MissingPermission") // checked by the caller
    private boolean placeCall(Uri uri) {
        try {
            android.telecom.TelecomManager tm = (android.telecom.TelecomManager) getContext().getSystemService(Context.TELECOM_SERVICE);
            Bundle extras = new Bundle();
            extras.putBoolean(android.telecom.TelecomManager.EXTRA_START_CALL_WITH_SPEAKERPHONE, headset == null || !headset.connected());
            android.telecom.PhoneAccountHandle sim = callingSim(tm);
            if (sim != null) extras.putParcelable(android.telecom.TelecomManager.EXTRA_PHONE_ACCOUNT_HANDLE, sim);
            tm.placeCall(uri, extras);
            return true;
        } catch (Exception e) {
            android.util.Log.w("DriveSafe", "placeCall failed, trying the call screen", e);
            return false;
        }
    }

    /**
     * Dual-SIM phones set to "ask every time" show a SIM chooser before the call; behind Maps nobody sees it and the
     * call never starts. Use the default SIM, else the first SIM that can call. null = let Android decide (one SIM).
     */
    @android.annotation.SuppressLint("MissingPermission") // READ_PHONE_STATE is asked at setup; refused -> null
    private android.telecom.PhoneAccountHandle callingSim(android.telecom.TelecomManager tm) {
        try {
            android.telecom.PhoneAccountHandle d = tm.getDefaultOutgoingPhoneAccount("tel");
            if (d != null) return d;
            java.util.List<android.telecom.PhoneAccountHandle> all = tm.getCallCapablePhoneAccounts();
            return all.size() > 1 ? all.get(0) : null;
        } catch (SecurityException e) {
            return null;
        }
    }

    /** After हाँ: stop listening, give the headset to the call, answer. */
    @android.annotation.SuppressLint("MissingPermission") // checked in act()
    private boolean answerRinging() {
        if (Build.VERSION.SDK_INT < 26 || !"ringing".equals(callState)) return false;
        stopRecorder();
        if (Looper.myLooper() == Looper.getMainLooper()) {
            headset.pauseForCall(); // already on the main thread (e.g. right after a permission prompt)
        } else {
            java.util.concurrent.CountDownLatch released = new java.util.concurrent.CountDownLatch(1);
            main.post(() -> { headset.pauseForCall(); released.countDown(); });
            try { released.await(1, java.util.concurrent.TimeUnit.SECONDS); } catch (InterruptedException ignored) {}
        }
        android.telecom.TelecomManager tm = (android.telecom.TelecomManager) getContext().getSystemService(Context.TELECOM_SERVICE);
        try { tm.acceptRingingCall(); return true; } catch (Exception e) { return false; }
    }

    /** After ना: end the ringing call, then text the caller (only with a number and the SMS permission). */
    @android.annotation.SuppressLint("MissingPermission") // checked in act()
    private boolean declineRinging(String phone, String message) {
        if (Build.VERSION.SDK_INT < 28) return false; // ending a call needs Android 9+
        android.telecom.TelecomManager tm = (android.telecom.TelecomManager) getContext().getSystemService(Context.TELECOM_SERVICE);
        boolean ended;
        try { ended = tm.endCall(); } catch (Exception e) { ended = false; }
        if (ended && phone != null && !phone.isEmpty() && message != null && !message.isEmpty()
                && getPermissionState("sms") == PermissionState.GRANTED) {
            try {
                SmsManager sms = Build.VERSION.SDK_INT >= Build.VERSION_CODES.S
                    ? getContext().getSystemService(SmsManager.class) : SmsManager.getDefault();
                sms.sendMultipartTextMessage(phone, null, sms.divideMessage(message), null, null);
            } catch (Exception ignored) {}
        }
        return ended;
    }

    /* ======================= Bluetooth headset / helmet ======================= */

    /** { connected, hasMic, active, route: "bluetooth" | "phone", name } */
    @PluginMethod
    public void headsetStatus(PluginCall call) {
        main.post(() -> call.resolve(headset.state()));
    }

    /** DriveSafe ON: use the headset's microphone if it has one (falls back to the phone mic by itself). */
    @PluginMethod
    public void headsetMicStart(PluginCall call) {
        main.post(() -> headset.start(ok -> call.resolve(headset.state())));
    }

    /** DriveSafe OFF: give the audio back (music and Maps voice play normally again). */
    @PluginMethod
    public void headsetMicStop(PluginCall call) {
        main.post(() -> { headset.stop(); call.resolve(headset.state()); });
    }

    /**
     * Headset / helmet button = talk to DriveSafe. Short press -> "headsetButton" {press: "short"}, long press
     * (0.8 s+) -> {press: "long"}. Android sends the button to the app that played audio last, so this works best
     * right after DriveSafe has spoken; while a phone call is on, the button belongs to the call.
     */
    @PluginMethod
    public void headsetButtons(PluginCall call) {
        boolean on = Boolean.TRUE.equals(call.getBoolean("enabled", false));
        main.post(() -> {
            if (on && session == null) {
                session = new android.media.session.MediaSession(getContext(), "DriveSafe");
                session.setCallback(new android.media.session.MediaSession.Callback() {
                    @Override
                    public boolean onMediaButtonEvent(Intent intent) {
                        android.view.KeyEvent k = Build.VERSION.SDK_INT >= 33
                            ? intent.getParcelableExtra(Intent.EXTRA_KEY_EVENT, android.view.KeyEvent.class)
                            : intent.getParcelableExtra(Intent.EXTRA_KEY_EVENT);
                        if (k == null) return false;
                        int code = k.getKeyCode();
                        boolean ours = code == android.view.KeyEvent.KEYCODE_HEADSETHOOK
                            || code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE
                            || code == android.view.KeyEvent.KEYCODE_MEDIA_PLAY
                            || code == android.view.KeyEvent.KEYCODE_MEDIA_PAUSE;
                        if (!ours) return false;
                        if (k.getAction() == android.view.KeyEvent.ACTION_UP) {
                            JSObject e = new JSObject();
                            e.put("press", k.getEventTime() - k.getDownTime() >= 800 ? "long" : "short");
                            notifyListeners("headsetButton", e);
                        }
                        return true;
                    }
                });
                session.setPlaybackState(new android.media.session.PlaybackState.Builder()
                    .setActions(android.media.session.PlaybackState.ACTION_PLAY_PAUSE
                        | android.media.session.PlaybackState.ACTION_PLAY | android.media.session.PlaybackState.ACTION_PAUSE)
                    .setState(android.media.session.PlaybackState.STATE_PAUSED, 0, 1f).build());
                session.setActive(true);
            } else if (!on && session != null) {
                session.release();
                session = null;
            }
            call.resolve();
        });
    }

    @PluginMethod
    public void bringToFront(PluginCall call) {
        IslandService.openApp(getContext());
        call.resolve();
    }
}
