package in.drivesafe.app;

import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertNull;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class CallChainTest {

    private static List<String[]> people(String... names) {
        List<String[]> out = new ArrayList<>();
        for (String n : names) out.add(new String[] { n, "+91" + n.hashCode() });
        return out;
    }

    @Test
    public void callsTheFirstContactFirst() {
        CallChain c = new CallChain(people("Mummy", "Rahul"));
        assertEquals("Mummy", c.start()[0]);
    }

    @Test
    public void nobodyPicksUpSoTheNextOneIsCalledOnceThroughTheList() {
        CallChain c = new CallChain(people("Mummy", "Rahul", "Aditya"));
        c.start();
        assertEquals("Rahul", c.onCallEnded(0)[0]);
        assertEquals("Aditya", c.onCallEnded(0)[0]);
        assertNull(c.onCallEnded(0)); // everyone was tried: stop, never loop
        assertTrue(c.done());
    }

    @Test
    public void aCallThatWasPickedUpEndsTheChain() {
        CallChain c = new CallChain(people("Mummy", "Rahul"));
        c.start();
        assertNull(c.onCallEnded(42));
        assertTrue(c.done());
        assertNull(c.onCallEnded(0));
    }

    @Test
    public void stillOnTheLineMeansAnswered() {
        CallChain c = new CallChain(people("Mummy", "Rahul"));
        c.start();
        c.onStillTalking();
        assertNull(c.onCallEnded(0));
    }

    @Test
    public void stoppedByTheRider() {
        CallChain c = new CallChain(people("Mummy", "Rahul"));
        c.start();
        c.stop();
        assertNull(c.onCallEnded(0));
    }

    @Test
    public void noContacts() {
        CallChain c = new CallChain(new ArrayList<>(Arrays.<String[]>asList()));
        assertNull(c.start());
        assertTrue(c.done());
    }
}
