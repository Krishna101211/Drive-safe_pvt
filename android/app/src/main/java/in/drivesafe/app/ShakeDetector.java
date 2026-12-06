package in.drivesafe.app;

/**
 * A deliberate hard shake = "check on me" (pure logic, no Android: unit tested).
 *
 * The rider shakes the phone hard by hand when they cannot speak, or the phone is thrown about in a fall that never
 * ends lying still. It starts the same crash check as a fall: "आप ठीक हैं?", a countdown, "ठीक हूँ" stops it.
 *
 * A shake is: at least SHAKES sharp jolts (above SHAKE_G, each at least GAP_MS after the previous one) within
 * WINDOW_MS. A bike's vibration, a pothole or a speed bump gives one or two jolts, far below that, and a phone in a
 * pocket on a walk stays under 2 g.
 */
final class ShakeDetector {
    static final float SHAKE_G = 2.7f;     // a hand shaking the phone hard reaches 3-5 g; riding stays far lower
    static final int SHAKES = 5;
    static final long GAP_MS = 120;        // one jolt = one peak, not every sample of it
    static final long WINDOW_MS = 2500;
    static final long COOLDOWN_MS = 30_000;

    private final long[] peaks = new long[SHAKES];
    private int count = 0;
    private long lastPeak = -1, lastFired = -COOLDOWN_MS;

    /**
     * @param tMs time in ms (monotonic)
     * @param g   size of the acceleration in g (1.0 = at rest)
     * @return true once, when a hard shake is recognised
     */
    boolean onSample(long tMs, float g) {
        if (g < SHAKE_G || (lastPeak >= 0 && tMs - lastPeak < GAP_MS)) return false;
        lastPeak = tMs;
        peaks[count % SHAKES] = tMs;
        count++;
        if (count < SHAKES) return false;
        long oldest = peaks[count % SHAKES]; // the peak SHAKES-1 before this one
        if (tMs - oldest > WINDOW_MS || tMs - lastFired < COOLDOWN_MS) return false;
        lastFired = tMs;
        count = 0;
        return true;
    }
}
