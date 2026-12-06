package in.drivesafe.app;

import java.util.List;

/**
 * Who the SOS calls next (pure logic, no Android: unit tested).
 *
 * The first emergency contact is called. When that call ends without being picked up (the call log shows 0 seconds
 * of talking), the next one is called, and so on, once through the list. A call that was picked up ends the chain.
 * If no finished call shows up in the log within the wait time, the call is taken as answered and still going on.
 */
final class CallChain {
    static final long WAIT_MS = 90_000; // ringing never lasts this long: no log entry by now = they are talking

    private final List<String[]> people; // [name, phone]
    private int index = -1;
    private boolean done;

    CallChain(List<String[]> people) { this.people = people; }

    /** The first person to call, or null if the list is empty. */
    String[] start() { return advance(); }

    /** The call just ended. talkedSeconds = 0 means nobody picked up. Returns who to call next, or null = stop. */
    String[] onCallEnded(long talkedSeconds) {
        if (done) return null;
        if (talkedSeconds > 0) { done = true; return null; }
        return advance();
    }

    /** No finished call in the log after WAIT_MS: someone is on the line. */
    void onStillTalking() { done = true; }

    void stop() { done = true; }
    boolean done() { return done; }
    String[] current() { return index >= 0 && index < people.size() ? people.get(index) : null; }

    private String[] advance() {
        index++;
        if (index >= people.size()) { done = true; return null; }
        return people.get(index);
    }
}
