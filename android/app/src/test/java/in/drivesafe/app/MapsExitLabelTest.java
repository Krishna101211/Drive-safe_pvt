package in.drivesafe.app;

import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

import org.junit.Test;

/** "Orion, maps band karo" presses only Maps' own exit / close-navigation button, never a sentence that mentions it. */
public class MapsExitLabelTest {
    @Test public void maps_exit_button_labels_match() {
        assertTrue(MapsRouteHelper.isExitLabel(null, "Close navigation"));
        assertTrue(MapsRouteHelper.isExitLabel("Exit navigation", null));
        assertTrue(MapsRouteHelper.isExitLabel("Exit", null));
        assertTrue(MapsRouteHelper.isExitLabel(null, " END "));
        assertTrue(MapsRouteHelper.isExitLabel("नेविगेशन बंद करें", null));
        assertTrue(MapsRouteHelper.isExitLabel("बाहर निकलें", null));
        assertTrue(MapsRouteHelper.isExitLabel(null, "ನ್ಯಾವಿಗೇಶನ್ ಮುಚ್ಚಿ"));
    }

    @Test public void words_inside_other_text_do_not_match() {
        assertFalse(MapsRouteHelper.isExitLabel("Take exit 4 towards Hosur", null));
        assertFalse(MapsRouteHelper.isExitLabel("Weekend traffic", null));
        assertFalse(MapsRouteHelper.isExitLabel("Re-centre", "Recenter"));
        assertFalse(MapsRouteHelper.isExitLabel("", null));
        assertFalse(MapsRouteHelper.isExitLabel(null, null));
    }
}
