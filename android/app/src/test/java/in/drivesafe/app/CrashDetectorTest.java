package in.drivesafe.app;

import static org.junit.Assert.assertEquals;

import org.junit.Test;

/** Feeds made-up accelerometer samples (50 per second) and counts how often a crash is reported. */
public class CrashDetectorTest {

    private final CrashDetector d = new CrashDetector();
    private long t = 0;
    private int crashes = 0;

    /** ms of samples at a steady level; wobble adds a +/- swing on alternate samples (a moving bike). */
    private void feed(long ms, float g, float wobble) {
        for (long end = t + ms; t < end; t += 20) {
            float v = g + ((t / 20) % 2 == 0 ? wobble : -wobble);
            if (d.onSample(t, v)) crashes++;
        }
    }

    private void feed(long ms, float g) { feed(ms, g, 0f); }

    @Test
    public void dropThenLyingStillIsACrash() {
        feed(1000, 1.0f);   // in the hand
        feed(400, 0.05f);   // falling
        feed(60, 6.0f);     // lands
        feed(300, 1.6f, 0.5f); // bounces
        feed(3000, 1.0f);   // lies still
        assertEquals(1, crashes);
    }

    @Test
    public void softLandingOnACushionStillCounts() {
        feed(500, 1.0f);
        feed(300, 0.1f);
        feed(40, 2.2f);     // a cushion: a much softer hit than the floor
        feed(3000, 1.0f);
        assertEquals(1, crashes);
    }

    @Test
    public void veryHardHitWithoutAFallIsACrash() {
        feed(500, 1.0f, 0.3f); // riding
        feed(40, 5.0f);        // hit
        feed(3000, 1.0f);      // lying still
        assertEquals(1, crashes);
    }

    @Test
    public void speedBumpWhileRidingIsNotACrash() {
        feed(1000, 1.0f, 0.4f);
        feed(120, 0.2f);       // wheels leave the ground
        feed(60, 3.0f);        // lands
        feed(6000, 1.0f, 0.4f); // the ride goes on: the phone is never still
        assertEquals(0, crashes);
    }

    @Test
    public void puttingThePhoneOnATableIsNotACrash() {
        feed(1000, 1.0f, 0.1f);
        feed(40, 1.7f);     // set down firmly
        feed(4000, 1.0f);
        assertEquals(0, crashes);
    }

    @Test
    public void walkingWithThePhoneIsNotACrash() {
        for (int step = 0; step < 20; step++) {
            feed(100, 0.6f);
            feed(100, 1.5f);
        }
        feed(3000, 1.0f);
        assertEquals(0, crashes);
    }

    @Test
    public void oneCrashIsReportedOnceThenIgnoredForAWhile() {
        for (int i = 0; i < 2; i++) {
            feed(400, 0.05f);
            feed(60, 6.0f);
            feed(3000, 1.0f);
        }
        assertEquals(1, crashes); // the second drop is inside the 30 s quiet time
        feed(30_000, 1.0f);
        feed(400, 0.05f);
        feed(60, 6.0f);
        feed(3000, 1.0f);
        assertEquals(2, crashes);
    }
}
