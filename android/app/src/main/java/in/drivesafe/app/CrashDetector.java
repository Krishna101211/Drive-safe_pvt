package in.drivesafe.app;

/**
 * Decides from the accelerometer alone whether the phone (and so the rider) took a hard fall.
 *
 * A crash is: an impact, then the phone lying still.
 *   impact = one very hard hit (IMPACT_G), or a short free fall followed by a landing (LAND_G)
 *   still  = close to 1 g for STILL_MS, checked after the bounce has settled
 * A pothole or a speed bump is an impact too, but the ride goes on, so the phone never lies still and nothing happens.
 * Putting the phone down on a table has no impact, so nothing happens either.
 *
 * Pure logic, no Android classes: tested in CrashDetectorTest. Tuned on drop tests, not on real crashes.
 */
final class CrashDetector {

    static final float IMPACT_G = 3.5f;
    static final float FALL_G = 0.4f;
    static final long FALL_MS = 80;
    static final float LAND_G = 1.8f;
    static final long LAND_WINDOW_MS = 1000;
    static final long SETTLE_MS = 700;
    static final long STILL_MS = 1500;
    static final float STILL_BAND = 0.2f;
    static final long WATCH_MS = 4000;
    static final long COOLDOWN_MS = 30_000;

    private static final int IDLE = 0, SETTLING = 1, WATCHING = 2;

    private int state = IDLE;
    private long fallStart = -1, fellAt = -1, impactAt, watchStart, stillSince = -1;
    private long quietUntil = Long.MIN_VALUE;

    /**
     * @param tMs time of the sample in milliseconds (any clock that only goes forward)
     * @param g   size of the acceleration in g (1.0 = at rest, 0 = free fall)
     * @return true exactly once per crash
     */
    boolean onSample(long tMs, float g) {
        if (tMs < quietUntil) return false;
        switch (state) {
            case IDLE:
                if (g < FALL_G) {
                    if (fallStart < 0) fallStart = tMs;
                } else {
                    if (fallStart >= 0 && tMs - fallStart >= FALL_MS) fellAt = tMs;
                    fallStart = -1;
                    boolean landed = fellAt >= 0 && tMs - fellAt <= LAND_WINDOW_MS && g >= LAND_G;
                    if (g >= IMPACT_G || landed) {
                        state = SETTLING;
                        impactAt = tMs;
                        fellAt = -1;
                    }
                }
                return false;
            case SETTLING:
                if (tMs - impactAt >= SETTLE_MS) {
                    state = WATCHING;
                    watchStart = tMs;
                    stillSince = -1;
                }
                return false;
            default: // WATCHING
                if (Math.abs(g - 1f) <= STILL_BAND) {
                    if (stillSince < 0) stillSince = tMs;
                    if (tMs - stillSince >= STILL_MS) {
                        reset();
                        quietUntil = tMs + COOLDOWN_MS;
                        return true;
                    }
                } else {
                    stillSince = -1; // still moving
                }
                if (tMs - watchStart > WATCH_MS) reset(); // the ride went on: a bump, not a crash
                return false;
        }
    }

    private void reset() {
        state = IDLE;
        fallStart = -1;
        fellAt = -1;
        stillSince = -1;
    }
}
