package in.drivesafe.app;

import java.io.ByteArrayOutputStream;
import java.util.ArrayDeque;

/**
 * Decides, 20 ms at a time, what is the rider's voice and what is the road (pure logic, no Android: unit tested).
 *
 * 1. A high-pass filter removes engine and wind rumble (below ~150 Hz) from what we measure AND from what we upload.
 * 2. The noise floor follows the background, so "loud" always means "louder than the road right now".
 * 3. A voice goes up and down with every syllable. A horn, a revving engine or a sudden roar of traffic stays flat:
 *    a flat sound is dropped (never uploaded) and becomes the new noise floor.
 * 4. It reports how noisy it was (quiet / noisy / loud), so DriveSafe can ask the rider to speak up instead of guessing.
 */
final class NoiseGate {
    enum State { WAITING, SPEAKING, ENDED, TIMEOUT }

    static final double MIN_LEVEL = 150;      // 16-bit units: below this nothing counts as a voice
    static final double OVER_FLOOR = 2.5;     // a voice is at least this much louder than the background
    static final double FLAT_RATIO = 1.4;     // a frame within this factor of the loudest one is "at full level"
    static final double FLAT_SHARE = 0.8;     // this share of frames at full level = a flat sound, not a voice
    static final int FLAT_CHECK_MS = 1000;    // a sound that stayed flat this long is noise
    static final int PRE_ROLL_FRAMES = 20;    // 0.4 s kept before the first loud frame (soft start of a name)
    private static final double HP = 0.944;   // one-pole high-pass, ~150 Hz at 16 kHz

    private final int rate, maxWaitMs, endSilenceMs, minSpeechMs, maxSpeechMs;
    private final ByteArrayOutputStream pcm = new ByteArrayOutputStream();
    private final ArrayDeque<short[]> preRoll = new ArrayDeque<>();
    private State state = State.WAITING;
    private double floor = 120, peak = 0, prevIn = 0, prevOut = 0, prevIn2 = 0, prevOut2 = 0;
    private double voicedSum, noiseAtStart = 120;
    private double[] levels = new double[512];
    private int voicedFrames, speechMs, silenceMs, waitedMs, dropped;

    NoiseGate(int rate, int maxWaitMs, int endSilenceMs, int minSpeechMs, int maxSpeechMs) {
        this.rate = rate; this.maxWaitMs = maxWaitMs; this.endSilenceMs = endSilenceMs;
        this.minSpeechMs = minSpeechMs; this.maxSpeechMs = maxSpeechMs;
    }

    /** Feed one frame (it is filtered in place). Returns where we are; stop feeding on ENDED or TIMEOUT. */
    State push(short[] frame, int n) {
        if (state == State.ENDED || state == State.TIMEOUT || n <= 0) return state;
        int ms = n * 1000 / rate;
        double level = filter(frame, n);
        double threshold = Math.max(MIN_LEVEL, floor * OVER_FLOOR);

        if (state == State.WAITING) {
            waitedMs += ms;
            if (level > threshold) {
                if (speechMs == 0) { // first loud frame: start with the 0.4 s before it
                    noiseAtStart = floor;
                    for (short[] f : preRoll) write(f, f.length);
                }
                voiced(level);
                speechMs += ms; write(frame, n);
                if (speechMs >= minSpeechMs) state = State.SPEAKING;
            } else {
                reset();
                floor = floor * 0.95 + level * 0.05; // learn the background
                preRoll.addLast(java.util.Arrays.copyOf(frame, n));
                if (preRoll.size() > PRE_ROLL_FRAMES) preRoll.removeFirst();
                if (waitedMs >= maxWaitMs) state = State.TIMEOUT;
            }
            return state;
        }

        write(frame, n); speechMs += ms;
        // the sentence ends when it gets quieter than ~12% of the rider's own voice (the road stays below that)
        boolean voice = level > Math.max(threshold, peak * 0.12);
        if (voice) { voiced(level); silenceMs = 0; } else silenceMs += ms;
        boolean ended = silenceMs >= endSilenceMs || speechMs >= maxSpeechMs;
        if (flat() && (ended || voicedFrames * ms >= FLAT_CHECK_MS)) { // a horn or a roar, not a voice
            floor = Math.max(floor, voicedSum / voicedFrames / OVER_FLOOR * 1.2);
            dropped++;
            waitedMs += speechMs;
            reset();
            preRoll.clear();
            state = waitedMs >= maxWaitMs ? State.TIMEOUT : State.WAITING;
        } else if (ended) {
            state = State.ENDED;
        }
        return state;
    }

    /** The recorded sentence (16-bit mono PCM, filtered), or null if nobody spoke. */
    byte[] audio() { return state == State.ENDED ? pcm.toByteArray() : null; }

    double noiseRms() { return noiseAtStart; }
    double speechRms() { return voicedFrames == 0 ? 0 : voicedSum / voicedFrames; }
    /** How far the voice stood above the road, in dB. */
    double snrDb() { return 20 * Math.log10(Math.max(1, speechRms()) / Math.max(1, noiseRms())); }
    /** Flat sounds (horn, engine) thrown away during this recording. */
    int dropped() { return dropped; }

    /** quiet: fine. noisy: heard, but less sure. loud: the voice barely stood out. */
    String level() { return level(noiseRms(), speechRms(), 32768); }

    static String level(double noise, double speech, double fullScale) {
        double n = noise / fullScale, snr = 20 * Math.log10(Math.max(1e-6, speech) / Math.max(1e-6, noise));
        if (snr < 8 || n > 0.045) return "loud";
        if (snr < 15 || n > 0.012) return "noisy";
        return "quiet";
    }

    /** A horn stays at full level almost all the time; a voice is there only at the top of each syllable. */
    private boolean flat() {
        if (voicedFrames < 10) return false;
        int full = 0;
        for (int i = 0; i < voicedFrames; i++) if (levels[i] * FLAT_RATIO >= peak) full++;
        return full >= voicedFrames * FLAT_SHARE;
    }

    private void voiced(double level) {
        if (voicedFrames == levels.length) levels = java.util.Arrays.copyOf(levels, levels.length * 2);
        levels[voicedFrames++] = level;
        voicedSum += level;
        if (level > peak) peak = level;
    }

    private void reset() {
        pcm.reset();
        speechMs = 0; silenceMs = 0; voicedFrames = 0; voicedSum = 0; peak = 0;
    }

    /** High-pass in place; returns the RMS of the filtered frame. */
    private double filter(short[] frame, int n) {
        double sum = 0;
        for (int i = 0; i < n; i++) {
            double mid = HP * (prevOut + frame[i] - prevIn); // two passes: rumble drops to about a seventh
            prevIn = frame[i]; prevOut = mid;
            double out = HP * (prevOut2 + mid - prevIn2);
            prevIn2 = mid; prevOut2 = out;
            frame[i] = (short) Math.max(Short.MIN_VALUE, Math.min(Short.MAX_VALUE, Math.round(out)));
            sum += out * out;
        }
        return Math.sqrt(sum / n);
    }

    private void write(short[] s, int n) {
        for (int i = 0; i < n; i++) { pcm.write(s[i] & 0xff); pcm.write((s[i] >> 8) & 0xff); }
    }
}
