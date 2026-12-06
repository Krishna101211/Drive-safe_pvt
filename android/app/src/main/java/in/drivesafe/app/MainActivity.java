package in.drivesafe.app;

import androidx.activity.OnBackPressedCallback;

import android.os.Bundle;

import com.getcapacitor.BridgeActivity;

public class MainActivity extends BridgeActivity {
    @Override
    public void onCreate(Bundle savedInstanceState) {
        // our own plugin lives in this app (not in node_modules), so register it before the bridge starts
        registerPlugin(DriveSafeNativePlugin.class);
        super.onCreate(savedInstanceState);
        // Android back: the screens handle it (setup goes one step back, an open card closes). With nothing to go
        // back to, DriveSafe goes to the background instead of closing, so a ride in progress keeps its voice.
        getOnBackPressedDispatcher().addCallback(this, new OnBackPressedCallback(true) {
            @Override
            public void handleOnBackPressed() {
                if (!DriveSafeNativePlugin.backToJs()) moveTaskToBack(true);
            }
        });
    }
}
