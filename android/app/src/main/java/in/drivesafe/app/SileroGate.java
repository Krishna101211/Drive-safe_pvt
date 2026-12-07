package in.drivesafe.app;

import android.content.Context;
import android.util.Log;

import com.k2fsa.sherpa.onnx.SileroVadModelConfig;
import com.k2fsa.sherpa.onnx.Vad;
import com.k2fsa.sherpa.onnx.VadModelConfig;

/**
 * Silero VAD (a small neural network, 0.6 MB, via sherpa-onnx) answers one question 30 times a second: "is this a
 * human voice?". Fans, wind, engines, traffic and rain score near 0 even when they are loud; a voice scores near 1
 * even when it is soft. VoiceDetector combines this with its own loudness rules (VoiceDetector.push(rms, p)).
 *
 * If the model cannot load (old phone, missing file) get() returns null and the detector works as before, on
 * loudness alone: the app never breaks because of it.
 */
final class SileroGate {
    private static final String TAG = "DriveSafeVad";
    static final int WINDOW = 512; // 32 ms at 16 kHz: the window Silero is trained on

    private static SileroGate instance;
    private static boolean failed;

    private final Vad vad;
    private final float[] window = new float[WINDOW];
    private int fill = 0;
    private float last = -1f;

    /** The shared detector, loaded on first use; null if it cannot run on this phone. */
    static synchronized SileroGate get(Context context) {
        if (instance == null && !failed) {
            try {
                instance = new SileroGate(context);
            } catch (Throwable t) { // UnsatisfiedLinkError, missing asset, ...
                failed = true;
                Log.w(TAG, "Silero VAD unavailable, using loudness only: " + t);
            }
        }
        return instance;
    }

    private SileroGate(Context context) {
        SileroVadModelConfig silero = new SileroVadModelConfig();
        silero.setModel("silero_vad.onnx");
        silero.setThreshold(0.5f);
        silero.setMinSilenceDuration(0.25f);
        silero.setMinSpeechDuration(0.1f);
        silero.setWindowSize(WINDOW);
        silero.setMaxSpeechDuration(10f);
        VadModelConfig config = new VadModelConfig();
        config.setSileroVadModelConfig(silero);
        config.setSampleRate(16000);
        config.setNumThreads(1);
        config.setProvider("cpu");
        vad = new Vad(context.getAssets(), config);
    }

    /** A new sentence: forget the last one (Silero remembers the sound it heard just before). */
    synchronized void reset() {
        vad.reset();
        fill = 0;
        last = -1f;
    }

    /** Feed one frame of 16-bit audio; returns the latest voice probability 0..1, or -1 before the first window. */
    synchronized float push(short[] frame, int n) {
        for (int i = 0; i < n; i++) {
            window[fill++] = frame[i] / 32768f;
            if (fill == WINDOW) {
                last = vad.compute(window.clone());
                fill = 0;
            }
        }
        return last;
    }
}
