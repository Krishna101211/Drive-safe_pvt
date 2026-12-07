package in.drivesafe.app;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/**
 * VoiceDetector with Silero's "is this a voice?" probability p next to the loudness. Loudness numbers are raw RMS of
 * 16-bit audio, one value per 20 ms frame; p is what Silero says for that moment.
 */
public class VoiceDetectorSileroTest {
    private final VoiceDetector vad = new VoiceDetector(160, 850, 1500, 8000, 6000);
    private VoiceDetector.Event last = VoiceDetector.Event.NONE;
    private boolean started = false, ended = false, timedOut = false;

    private void feed(int ms, double rms, double wobble, float p) {
        for (int f = 0; f < ms / 20 && !ended && !timedOut; f++) {
            double r = rms + (f % 3 == 0 ? wobble : f % 3 == 1 ? -wobble : 0); // a voice rises and falls
            last = vad.push(r, p);
            if (last == VoiceDetector.Event.SPEAKING) started = true;
            if (last == VoiceDetector.Event.END) ended = true;
            if (last == VoiceDetector.Event.TIMEOUT) timedOut = true;
        }
    }

    /** Speech: syllables of ~160 ms with a dip of ~80 ms between them (a voice rises and falls). */
    private void voice(int ms, double rms, float p) {
        for (int f = 0; f < ms / 20 && !ended; f++) {
            last = vad.push(f % 12 < 8 ? rms : rms * 0.4, p);
            if (last == VoiceDetector.Event.SPEAKING) started = true;
            if (last == VoiceDetector.Event.END) ended = true;
        }
    }

    @Test
    public void aLoudFanNeverStartsASentence() {
        feed(400, 300, 0, 0.02f);      // a quiet room
        feed(6000, 3000, 900, 0.02f);   // the fan / wind gets loud and gusty: Silero says "not a voice"
        assertFalse(started);
        assertTrue(timedOut);
    }

    @Test
    public void aVoiceOverAFanEndsWhenTheVoiceStopsNotWhenTheFanDoes() {
        feed(1000, 2000, 50, 0.02f);    // the fan
        voice(1600, 6000, 0.92f);        // "Orion, take me to Pune station"
        assertTrue(started);
        assertFalse(ended);
        feed(1200, 2600, 300, 0.03f);   // the fan goes on (loud), the rider has stopped talking
        assertTrue(ended);
        assertTrue(vad.verdict(), vad.accept());
        assertTrue(vad.verdict(), vad.verdict().contains("voice"));
    }

    @Test
    public void aSoftVoiceStartsEvenBelowTheLoudnessBar() {
        feed(600, 300, 0, 0.02f);       // quiet background
        feed(1400, 450, 120, 0.9f);     // a soft voice: under 1.8 x the floor, but surely a voice
        assertTrue(started);
    }

    @Test
    public void aLoudSoundThatIsNotAVoiceIsNeverSent() {
        feed(400, 300, 0, 0.02f);
        feed(1200, 5000, 2000, 0.35f);  // a clatter / shout far away: loud, Silero unsure
        feed(1600, 300, 0, 0.02f);
        assertTrue(ended);
        assertFalse(vad.accept());
        assertTrue(vad.verdict(), vad.verdict().startsWith("not-a-voice"));
    }

    @Test
    public void withoutTheModelItWorksOnLoudnessAlone() {
        VoiceDetector plain = new VoiceDetector(160, 850, 1500, 8000, 6000);
        VoiceDetector.Event e = VoiceDetector.Event.NONE;
        for (int f = 0; f < 20; f++) e = plain.push(300);
        boolean end = false;
        for (int f = 0; f < 80 && !end; f++) end = plain.push(f % 12 < 8 ? 6000 : 2400) == VoiceDetector.Event.END;
        for (int f = 0; f < 100 && !end; f++) end = plain.push(300) == VoiceDetector.Event.END;
        assertTrue(end);
        assertTrue(plain.verdict(), plain.accept());
        assertFalse(plain.verdict().contains("voice")); // no model: the verdict has no Silero part
    }
}
