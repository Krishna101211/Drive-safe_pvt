package in.drivesafe.app;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNotNull;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.util.Random;

/** Feeds made-up sound (16 kHz, 20 ms frames): road noise, horns, engine rumble and a voice that goes up and down. */
public class NoiseGateTest {

    private static final int RATE = 16000, FRAME = 320;
    private final Random rnd = new Random(7);
    private NoiseGate gate = new NoiseGate(RATE, 6000, 600, 300, 8000);
    private NoiseGate.State state = NoiseGate.State.WAITING;
    private long n = 0;

    private short clip(double v) { return (short) Math.max(-32768, Math.min(32767, v)); }

    /** Hiss like wind and tyres. */
    private void road(int ms, double amp) {
        for (int f = 0; f < ms / 20; f++) {
            short[] s = new short[FRAME];
            for (int i = 0; i < FRAME; i++) s[i] = clip(rnd.nextGaussian() * amp);
            state = gate.push(s, FRAME);
        }
    }

    /** A steady tone: a horn (around 420 Hz) or engine rumble (around 60 Hz). */
    private void tone(int ms, double hz, double amp, double roadAmp) {
        for (int f = 0; f < ms / 20; f++) {
            short[] s = new short[FRAME];
            for (int i = 0; i < FRAME; i++, n++) s[i] = clip(amp * Math.sin(2 * Math.PI * hz * n / RATE) + rnd.nextGaussian() * roadAmp);
            state = gate.push(s, FRAME);
        }
    }

    /** A voice: a 220 Hz tone whose loudness rises and falls four times a second, like syllables. */
    private void voice(int ms, double amp, double roadAmp) {
        for (int f = 0; f < ms / 20; f++) {
            double syllable = 0.25 + 0.75 * Math.abs(Math.sin(Math.PI * f * 20 / 250.0));
            short[] s = new short[FRAME];
            for (int i = 0; i < FRAME; i++, n++) {
                s[i] = clip(amp * syllable * Math.sin(2 * Math.PI * 220 * n / RATE) + rnd.nextGaussian() * roadAmp);
            }
            state = gate.push(s, FRAME);
        }
    }

    @Test
    public void aSentenceInAQuietRoomIsRecorded() {
        road(500, 30);
        voice(1200, 6000, 30);
        road(800, 30);
        assertEquals(NoiseGate.State.ENDED, state);
        assertNotNull(gate.audio());
        assertEquals("quiet", gate.level());
    }

    @Test
    public void silenceTimesOutAndUploadsNothing() {
        road(6200, 30);
        assertEquals(NoiseGate.State.TIMEOUT, state);
        assertNull(gate.audio());
    }

    @Test
    public void steadyTrafficIsNotMistakenForAVoice() {
        road(6200, 1500); // loud from the first moment: the floor has to catch up
        assertEquals(NoiseGate.State.TIMEOUT, state);
        assertNull(gate.audio());
    }

    @Test
    public void aLongHornIsDroppedAndNeverUploaded() {
        road(600, 200);
        tone(1500, 420, 9000, 200);
        assertEquals(NoiseGate.State.WAITING, state);
        assertEquals(1, gate.dropped());
        assertNull(gate.audio());
    }

    @Test
    public void aShortHornIsDroppedToo() {
        road(600, 200);
        tone(500, 420, 9000, 200);
        road(800, 200);
        assertEquals(NoiseGate.State.WAITING, state);
        assertEquals(1, gate.dropped());
    }

    @Test
    public void engineRumbleIsNeverUploaded() {
        road(400, 30);
        tone(3000, 60, 3000, 30); // strong 60 Hz rumble: the filter cuts most of it, the rest is flat
        assertEquals(NoiseGate.State.WAITING, state);
        assertNull(gate.audio());
    }

    @Test
    public void aVoiceOverTrafficIsStillRecordedAndMarkedNoisy() {
        road(2000, 600);
        voice(1200, 9000, 600);
        road(800, 600);
        assertEquals(NoiseGate.State.ENDED, state);
        assertTrue(gate.level(), !gate.level().equals("quiet"));
    }

    @Test
    public void aVoiceRightAfterAHornIsRecorded() {
        road(600, 200);
        tone(1500, 420, 9000, 200); // dropped, the floor goes up
        road(1200, 200);            // the floor settles again
        voice(1200, 9000, 200);
        road(800, 200);
        assertEquals(NoiseGate.State.ENDED, state);
        assertNotNull(gate.audio());
    }

    @Test
    public void aShortHaanIsRecorded() {
        road(500, 30);
        voice(360, 6000, 30);
        road(700, 30);
        assertEquals(NoiseGate.State.ENDED, state);
    }

    @Test
    public void levelsFromNoiseAndVoice() {
        assertEquals("quiet", NoiseGate.level(60, 3000, 32768));
        assertEquals("noisy", NoiseGate.level(500, 4000, 32768));
        assertEquals("loud", NoiseGate.level(1800, 4000, 32768));
        assertEquals("loud", NoiseGate.level(300, 600, 32768)); // quiet place, but the voice barely stood out
    }
}
