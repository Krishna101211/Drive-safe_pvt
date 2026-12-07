package in.drivesafe.app;

import android.content.Context;
import android.util.Log;

import com.k2fsa.sherpa.onnx.FeatureConfig;
import com.k2fsa.sherpa.onnx.KeywordSpotter;
import com.k2fsa.sherpa.onnx.KeywordSpotterConfig;
import com.k2fsa.sherpa.onnx.KeywordSpotterResult;
import com.k2fsa.sherpa.onnx.OnlineModelConfig;
import com.k2fsa.sherpa.onnx.OnlineStream;
import com.k2fsa.sherpa.onnx.OnlineTransducerModelConfig;

/**
 * Hears the name "Orion" in the SOUND of a sentence (sherpa-onnx keyword spotting, zipformer GigaSpeech 3.3M,
 * Apache-2.0, 5 MB, on the phone, nothing sent anywhere). Speech-to-text sometimes writes the name in a way no list
 * holds ("Oreo", "O Rayon"); this tells the app the rider did say it.
 *
 * On its own it is not trusted (it also reacts to "Orient"): the app counts the name only when this hears it AND the
 * first words of the transcript look like the name (wake.ts stripWake, nameHeard). Only the first 2 s are checked:
 * that is where a rider calls DriveSafe. Keywords: assets/kws/orion_keywords.txt ("ORION", "ORIAN", "OH RYAN").
 * If the model cannot load, heard() is always false and the text check works alone, as before.
 */
final class OrionSpotter {
    private static final String TAG = "DriveSafeKws";
    private static final int RATE = 16000;
    private static final int FIRST_MS = 2000;

    private static OrionSpotter instance;
    private static boolean failed;
    private final KeywordSpotter spotter;

    static synchronized OrionSpotter get(Context context) {
        if (instance == null && !failed) {
            try {
                instance = new OrionSpotter(context);
            } catch (Throwable t) {
                failed = true;
                Log.w(TAG, "Orion keyword spotting unavailable, text check only: " + t);
            }
        }
        return instance;
    }

    private OrionSpotter(Context context) {
        OnlineTransducerModelConfig transducer = new OnlineTransducerModelConfig();
        transducer.setEncoder("kws/encoder.int8.onnx");
        transducer.setDecoder("kws/decoder.int8.onnx");
        transducer.setJoiner("kws/joiner.int8.onnx");
        OnlineModelConfig model = new OnlineModelConfig();
        model.setTransducer(transducer);
        model.setTokens("kws/tokens.txt");
        model.setNumThreads(1);
        model.setProvider("cpu");
        FeatureConfig feat = new FeatureConfig();
        feat.setSampleRate(RATE);
        feat.setFeatureDim(80);
        KeywordSpotterConfig config = new KeywordSpotterConfig();
        config.setFeatConfig(feat);
        config.setModelConfig(model);
        config.setKeywordsFile("kws/orion_keywords.txt");
        config.setMaxActivePaths(4);
        config.setKeywordsScore(1.5f);      // tested on clips: hears "Orion", "Hey Orion", "Orion ... (pause)"
        config.setKeywordsThreshold(0.2f);  // and not "onion", "Oreo" or a sentence without the name
        config.setNumTrailingBlanks(1);
        spotter = new KeywordSpotter(context.getAssets(), config);
    }

    /** Did the rider say "Orion" at the start of this sentence? pcm = 16 kHz mono 16-bit (the recorded sentence). */
    synchronized boolean heard(byte[] pcm) {
        int samples = Math.min(pcm.length / 2, RATE * FIRST_MS / 1000);
        float[] audio = new float[samples];
        for (int i = 0; i < samples; i++) {
            short s = (short) ((pcm[2 * i] & 0xff) | (pcm[2 * i + 1] << 8)); // little-endian
            audio[i] = s / 32768f;
        }
        OnlineStream stream = spotter.createStream("");
        try {
            stream.acceptWaveform(audio, RATE);
            stream.acceptWaveform(new float[RATE * 6 / 10], RATE); // 0.6 s of quiet lets the last word finish
            stream.inputFinished();
            while (spotter.isReady(stream)) {
                spotter.decode(stream);
                KeywordSpotterResult r = spotter.getResult(stream);
                if (r.getKeyword() != null && !r.getKeyword().isEmpty()) return true;
            }
            return false;
        } finally {
            stream.release();
        }
    }
}
