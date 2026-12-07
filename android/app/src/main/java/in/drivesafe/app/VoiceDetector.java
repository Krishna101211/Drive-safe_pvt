package in.drivesafe.app;

import java.util.ArrayList;
import java.util.List;

/**
 * Decides, 20 ms at a time, whether the rider is speaking, so silence and road noise are never sent anywhere
 * (no upload, no cost, and DriveSafe never answers a sound nobody said).
 *
 * Tuned on real voice clips (Hindi / English / Marathi) mixed with traffic noise, against silence, steady traffic,
 * traffic that suddenly gets louder, horns and passing vehicles. Python twin used for tuning:
 * scratchpad vad/vad_sim.py. Result: noise ignored 18/18 (old recorder: 1/18); speech caught 110/110 real clips in
 * quiet and 110/110 in traffic. (A stricter rhythm rule, tuned on fewer clips, rejected "राहुलला फोन लाव": fixed.)
 *
 * How:
 *  1. Noise floor = the quietest 20 ms of the last second. It drops at once and rises slowly, so it follows
 *     traffic without swallowing the rider's voice.
 *  2. A sentence starts when sound stays ~5 dB above the floor for minSpeechMs (short dips allowed).
 *  3. It ends after endSilenceMs below the floor or below 12 % of the rider's own loudest moment. Adaptive: while
 *     the rider has said very little (under SHORT_VOICE_MS: just "Orion", or "Orion ... umm"), the wait is
 *     shortEndSilenceMs instead, so a rider who says the name and then thinks is not cut off; a full sentence
 *     still ends quickly.
 *  4. Steady-noise guard: 1.5 s of "voice" that never rises and falls (engine, wind, a long horn) is dropped
 *     and the floor jumps to that level.
 *  5. Before anything is sent: enough voiced time, a voice that varies (not a flat tone), and no 1.5 s+ smooth
 *     swell without a single syllable dip (a passing truck; even a short sentence has dips).
 *  6. Silero VAD (SileroGate, a small neural network) adds its "is this a human voice?" probability p to every
 *     frame. With it: a sentence starts only on a voice (a fan, wind or a truck getting louder never starts one, a
 *     soft voice over a loud fan does), it ends when the VOICE stops even if the fan goes on, and a clip with less
 *     than AI_MIN_VOICE_MS of real voice is never sent. p < 0 = no model: rules 1-5 alone, exactly as before.
 */
final class VoiceDetector {
    static final int FRAME_MS = 20;
    static final double ABS_MIN = 150;          // raw RMS of 16-bit audio; quieter is never voice
    static final double START_RATIO = 1.8;      // start: this many times the noise floor (~5 dB)
    static final double END_RATIO = 1.6;        // still voice while above this (soft word endings)
    static final double PEAK_END = 0.12;        // or above 12 % of the loudest moment of this sentence
    static final int GAP_MS = 120;              // dips allowed inside the first word
    static final int RING = 50;                 // 50 x 20 ms = 1 s of history for the noise floor
    static final int STEADY_CHECK_MS = 1500;
    static final double STEADY_DB = 1.5;        // voiced frames varying less than this (std dev) = not a voice
    static final double SYLLABLE_DIP_DB = 3.0;
    static final int LONG_MS = 1500;            // only a dip-free swell this long is a vehicle, not a voice
    static final float P_START_LOUD = 0.3f;     // Silero: loud enough AND this likely a voice -> may start
    static final float P_START_SURE = 0.7f;     // Silero: surely a voice -> may start even below the loudness bar
    static final float P_KEEP = 0.15f;          // Silero: under this the "voice" is the fan / wind -> counts as silence
    static final float P_VOICE = 0.5f;          // Silero: a frame of real voice (for the AI_MIN_VOICE_MS check)
    static final int AI_MIN_VOICE_MS = 200;     // a clip with less real voice than this is never sent

    enum Event { NONE, CANDIDATE_START, DROP, SPEAKING, END, TIMEOUT }

    static final int SHORT_VOICE_MS = 1000;    // voiced time below this = probably only the name so far
    private final int minSpeechMs, endSilenceMs, shortEndSilenceMs, maxSpeechMs, maxWaitMs;
    private final double[] ring = new double[RING];
    private int ringFill = 0, ringPos = 0;
    private double floor = -1, peak = 0;
    private boolean speaking = false;
    private int candMs = 0, gapMs = 0, silenceMs = 0, speechMs = 0, waitedMs = 0, steadyResets = 0;
    private final List<Double> voicedDb = new ArrayList<>();
    private boolean ai = false;   // Silero gave at least one probability for this sentence
    private int aiVoiceMs = 0;    // time Silero was sure it heard a voice
    private float lastP = -1f;
    private String verdict = "";

    VoiceDetector(int minSpeechMs, int endSilenceMs, int maxSpeechMs, int maxWaitMs) {
        this(minSpeechMs, endSilenceMs, endSilenceMs, maxSpeechMs, maxWaitMs);
    }

    VoiceDetector(int minSpeechMs, int endSilenceMs, int shortEndSilenceMs, int maxSpeechMs, int maxWaitMs) {
        this.minSpeechMs = minSpeechMs;
        this.endSilenceMs = endSilenceMs;
        this.shortEndSilenceMs = Math.max(endSilenceMs, shortEndSilenceMs);
        this.maxSpeechMs = maxSpeechMs;
        this.maxWaitMs = maxWaitMs;
    }

    static double rms(short[] frame, int n) {
        double sum = 0;
        for (int i = 0; i < n; i++) sum += (double) frame[i] * frame[i];
        return n > 0 ? Math.sqrt(sum / n) : 0;
    }

    static double db(double x) { return 20 * Math.log10(Math.max(x, 1e-9)); }

    boolean isSpeaking() { return speaking; }
    boolean inCandidate() { return candMs > 0; }
    double floorDb() { return db(Math.max(floor, 1)); }
    /** the background level (raw RMS) the detector settled on */
    double floorRms() { return Math.max(floor, 0); }
    /** average level of the voiced frames (raw RMS), 0 if none */
    double speechRms() {
        if (voicedDb.isEmpty()) return 0;
        double sum = 0;
        for (double d : voicedDb) sum += Math.pow(10, d / 20);
        return sum / voicedDb.size();
    }
    double peakDb() { return db(Math.max(peak, 1)); }
    String verdict() { return verdict; }

    /** Feed one 20 ms frame's RMS (loudness only: no voice model). */
    Event push(double rms) {
        return push(rms, -1f);
    }

    /** Feed one 20 ms frame's RMS and Silero's voice probability p (0..1, or < 0 when there is no model). */
    Event push(double rms, float p) {
        boolean model = p >= 0;
        lastP = p;
        if (model) {
            ai = true;
            if (p >= P_VOICE && (speaking || candMs > 0)) aiVoiceMs += FRAME_MS; // only inside this sentence
        }
        ring[ringPos] = rms;
        ringPos = (ringPos + 1) % RING;
        if (ringFill < RING) ringFill++;
        double rmin = Double.MAX_VALUE;
        for (int i = 0; i < ringFill; i++) rmin = Math.min(rmin, ring[i]);
        if (floor < 0 || rmin < floor) floor = rmin;
        else floor += (rmin - floor) * (speaking ? 0.02 : 0.15);
        double startThr = Math.max(ABS_MIN, floor * START_RATIO);

        if (!speaking) {
            waitedMs += FRAME_MS;
            boolean loud = rms > startThr;
            boolean starts = model ? (loud && p >= P_START_LOUD) || (p >= P_START_SURE && rms > ABS_MIN) : loud;
            if (starts) {
                Event e = candMs == 0 ? Event.CANDIDATE_START : Event.NONE;
                candMs += FRAME_MS;
                gapMs = 0;
                voicedDb.add(db(rms));
                peak = Math.max(peak, rms);
                if (candMs >= minSpeechMs) { speaking = true; speechMs = candMs; return Event.SPEAKING; }
                return e;
            }
            if (candMs > 0) {
                gapMs += FRAME_MS;
                if (gapMs > GAP_MS) { resetSentence(); return Event.DROP; }
                return Event.NONE;
            }
            if (waitedMs >= maxWaitMs) { verdict = "timeout"; return Event.TIMEOUT; }
            return Event.NONE;
        }

        speechMs += FRAME_MS;
        peak = Math.max(peak, rms);
        boolean loudVoice = rms > Math.max(ABS_MIN, Math.max(floor * END_RATIO, peak * PEAK_END));
        // with the model: loud but not a voice (fan, wind) is silence; a sure voice counts even when soft
        boolean voice = model ? (loudVoice && p >= P_KEEP) || p >= P_START_SURE : loudVoice;
        if (voice) voicedDb.add(db(rms));
        silenceMs = voice ? 0 : silenceMs + FRAME_MS;
        int window = STEADY_CHECK_MS / FRAME_MS;
        if (silenceMs == 0 && voicedDb.size() >= window && !(model && p >= P_VOICE)
                && std(voicedDb.subList(voicedDb.size() - window, voicedDb.size())) < STEADY_DB) {
            // a flat sound (engine, wind, long horn): not a voice. Drop it and learn this as the new floor.
            resetSentence();
            speaking = false;
            floor = rms;
            waitedMs = 0;
            steadyResets++;
            return Event.DROP;
        }
        int voicedMs = speechMs - silenceMs;
        int endAfter = voicedMs < SHORT_VOICE_MS ? shortEndSilenceMs : endSilenceMs;
        if (silenceMs >= endAfter || speechMs >= maxSpeechMs) return Event.END;
        return Event.NONE;
    }

    /** After END: is this worth sending? Sets verdict() for the log. */
    boolean accept() {
        int ms = voicedDb.size() * FRAME_MS;
        if (!speaking) { verdict = "no-speech"; return false; }
        if (ms < minSpeechMs) { verdict = "too-short " + ms + "ms"; return false; }
        if (ai && aiVoiceMs < AI_MIN_VOICE_MS) { verdict = "not-a-voice " + aiVoiceMs + "ms"; return false; }
        double sd = std(voicedDb);
        if (sd < STEADY_DB) { verdict = String.format(java.util.Locale.ROOT, "steady %.1fdB", sd); return false; }
        int syl = syllables(voicedDb);
        if (ms >= LONG_MS && syl == 0) {
            verdict = "no-rhythm " + syl + " in " + ms + "ms";
            return false;
        }
        verdict = String.format(java.util.Locale.ROOT, "speech %dms std %.1fdB syl %d resets %d%s", ms, sd, syl, steadyResets,
            ai ? " voice " + aiVoiceMs + "ms" : "");
        return true;
    }

    /** Loud background: the app can suggest the headset mic. */
    boolean noisy() { return floorDb() > db(32768) - 30 && peakDb() - floorDb() < 13; }

    private void resetSentence() {
        candMs = 0; gapMs = 0; silenceMs = 0; speechMs = 0; peak = 0; aiVoiceMs = 0;
        voicedDb.clear();
    }

    private static double std(List<Double> xs) {
        if (xs.isEmpty()) return 0;
        double m = 0;
        for (double x : xs) m += x;
        m /= xs.size();
        double v = 0;
        for (double x : xs) v += (x - m) * (x - m);
        return Math.sqrt(v / xs.size());
    }

    /** Loudness dips (3-frame smoothed): peak -> fall >= 3 dB -> rise >= 3 dB = one syllable boundary. */
    static int syllables(List<Double> dbs) {
        int n = dbs.size(), count = 0;
        boolean falling = false;
        double hi = Double.NaN, lo = Double.NaN;
        for (int i = 0; i < n; i++) {
            int a = Math.max(0, i - 1), b = Math.min(n, i + 2);
            double s = 0;
            for (int j = a; j < b; j++) s += dbs.get(j);
            double v = s / (b - a);
            if (Double.isNaN(hi)) { hi = lo = v; continue; }
            if (!falling) {
                hi = Math.max(hi, v);
                if (hi - v >= SYLLABLE_DIP_DB) { falling = true; lo = v; }
            } else {
                lo = Math.min(lo, v);
                if (v - lo >= SYLLABLE_DIP_DB) { count++; falling = false; hi = v; }
            }
        }
        return count;
    }
}
