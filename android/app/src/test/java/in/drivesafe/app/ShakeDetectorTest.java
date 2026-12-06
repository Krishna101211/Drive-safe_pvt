package in.drivesafe.app;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

public class ShakeDetectorTest {
    /** feeds a jolt pattern at 50 Hz: peaks of `peakG` every `everyMs`, 1 g in between; returns how often it fired */
    private static int feed(ShakeDetector d, long startMs, long durationMs, long everyMs, float peakG) {
        int fired = 0;
        for (long t = startMs; t < startMs + durationMs; t += 20) {
            float g = (t - startMs) % everyMs < 20 ? peakG : 1.0f;
            if (d.onSample(t, g)) fired++;
        }
        return fired;
    }

    @Test public void hardShakeByHandFires() {
        assertEquals(1, feed(new ShakeDetector(), 0, 2000, 250, 3.5f));
    }

    @Test public void bikeVibrationDoesNotFire() {
        assertEquals(0, feed(new ShakeDetector(), 0, 60_000, 100, 1.8f)); // constant buzz below 2.7 g
    }

    @Test public void onePotholeDoesNotFire() {
        ShakeDetector d = new ShakeDetector();
        assertFalse(d.onSample(0, 4.0f));
        assertFalse(d.onSample(150, 3.0f));
        assertEquals(0, feed(d, 200, 10_000, 1000, 1.2f));
    }

    @Test public void slowBumpsSpreadOutDoNotFire() {
        assertEquals(0, feed(new ShakeDetector(), 0, 20_000, 1500, 3.0f)); // a hard bump every 1.5 s on a bad road
    }

    @Test public void onlyOncePer30Seconds() {
        ShakeDetector d = new ShakeDetector();
        assertEquals(1, feed(d, 0, 4000, 250, 3.5f));
        assertEquals(0, feed(d, 4000, 10_000, 250, 3.5f));
        assertTrue(feed(d, 40_000, 3000, 250, 3.5f) >= 1);
    }
}
