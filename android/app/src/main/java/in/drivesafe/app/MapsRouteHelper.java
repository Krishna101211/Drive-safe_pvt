package in.drivesafe.app;

import android.accessibilityservice.AccessibilityService;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;

import java.util.List;
import java.util.Locale;

/**
 * Changes the route without a tap. When the rider says "Orion, take me to X instead" while Google Maps is already
 * guiding, Maps asks "Exit navigation?" before it starts the new route. The rider has already decided (by voice), so
 * this service presses Maps' own "Yes" for them.
 *
 * It does two things and nothing else:
 * - after a voice route change: presses Maps' "Yes" on "Exit navigation?" (below);
 * - after "Orion, maps band karo": presses Maps' own close-navigation button (exitNavigation()).
 * For both:
 * - only inside Google Maps (accessibility_maps_helper.xml limits it to com.google.android.apps.maps);
 * - only within 15 s after DriveSafe itself started a new route (routeStarted()); any other time it does nothing;
 * - only on that question ("Exit navigation?" / "नेविगेशन से बाहर निकलें?" ...), only its "Yes" button, once.
 * It reads nothing else on the screen and sends nothing anywhere. The rider turns it on once in Settings.
 */
public class MapsRouteHelper extends AccessibilityService {
    private static final long WINDOW_MS = 15_000;
    private static volatile long routeAt = 0;

    /** DriveSafe just asked Maps for a new route: for 15 s, an "Exit navigation?" question may be answered "Yes". */
    public static void routeStarted() {
        routeAt = SystemClock.elapsedRealtime();
    }

    private static volatile MapsRouteHelper running;

    @Override
    protected void onServiceConnected() {
        running = this;
    }

    @Override
    public boolean onUnbind(android.content.Intent intent) {
        running = null;
        return super.onUnbind(intent);
    }

    /** Maps' own "close / exit navigation" button (its label in the phone's language). */
    private static final String[] EXIT_BUTTON = {
        "close navigation", "exit navigation", "end navigation", "नेविगेशन बंद करें", "नेविगेशन से बाहर निकलें",
        "नेविगेशन बंद करा", "नेव्हिगेशन बंद करा", "नेव्हिगेशनमधून बाहेर पडा", "ನ್ಯಾವಿಗೇಶನ್ ಮುಚ್ಚಿ", "ನ್ಯಾವಿಗೇಶನ್‌ನಿಂದ ನಿರ್ಗಮಿಸಿ",
    };

    /**
     * "Orion, maps band karo": the rider asked by voice to stop the navigation. Presses Maps' own close button (and,
     * through onAccessibilityEvent, its "Exit navigation?" Yes). Only when this helper is switched on and Maps is in
     * front; returns false otherwise (DriveSafe then just comes to the front).
     */
    public static boolean exitNavigation() {
        MapsRouteHelper s = running;
        if (s == null) return false;
        AccessibilityNodeInfo root = s.getRootInActiveWindow();
        if (root == null || root.getPackageName() == null
            || !"com.google.android.apps.maps".contentEquals(root.getPackageName())) return false;
        routeAt = SystemClock.elapsedRealtime(); // a following "Exit navigation?" may be answered Yes
        for (String label : EXIT_BUTTON) {
            for (AccessibilityNodeInfo n : root.findAccessibilityNodeInfosByText(label)) {
                AccessibilityNodeInfo b = n;
                while (b != null && !b.isClickable()) b = b.getParent();
                if (b != null && b.performAction(AccessibilityNodeInfo.ACTION_CLICK)) return true;
            }
        }
        return false;
    }

    private static final String[] QUESTION = {
        "exit navigation", "नेविगेशन से बाहर", "नेव्हिगेशनमधून बाहेर", "ನ್ಯಾವಿಗೇಶನ್‌ನಿಂದ ನಿರ್ಗಮಿಸ", "ನ್ಯಾವಿಗೇಶನ್ ನಿಂದ ನಿರ್ಗಮಿಸ",
    };
    private static final String[] YES = { "yes", "हाँ", "हां", "होय", "हो", "ಹೌದು" };

    @Override
    public void onAccessibilityEvent(AccessibilityEvent event) {
        if (routeAt == 0 || SystemClock.elapsedRealtime() - routeAt > WINDOW_MS) return;
        if (event == null || event.getPackageName() == null
            || !"com.google.android.apps.maps".contentEquals(event.getPackageName())) return;
        AccessibilityNodeInfo root = getRootInActiveWindow();
        if (root == null || !asksToExit(root)) return;
        for (String word : YES) {
            List<AccessibilityNodeInfo> found = root.findAccessibilityNodeInfosByText(word);
            for (AccessibilityNodeInfo n : found) {
                CharSequence t = n.getText();
                if (t == null || !t.toString().trim().equalsIgnoreCase(word)) continue; // the button itself, not a sentence
                AccessibilityNodeInfo b = n;
                while (b != null && !b.isClickable()) b = b.getParent();
                if (b != null && b.performAction(AccessibilityNodeInfo.ACTION_CLICK)) {
                    routeAt = 0; // once per route
                    return;
                }
            }
        }
    }

    private static boolean asksToExit(AccessibilityNodeInfo root) {
        for (String q : QUESTION) {
            List<AccessibilityNodeInfo> found = root.findAccessibilityNodeInfosByText(q);
            for (AccessibilityNodeInfo n : found) {
                CharSequence t = n.getText();
                if (t != null && t.toString().toLowerCase(Locale.ROOT).contains(q)) return true;
            }
        }
        return false;
    }

    @Override
    public void onInterrupt() { }
}
