package in.drivesafe.app;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.media.AudioDeviceCallback;
import android.media.AudioDeviceInfo;
import android.media.AudioManager;
import android.os.Build;
import android.os.Handler;

import com.getcapacitor.JSObject;

/**
 * Bluetooth headset / helmet microphone for DriveSafe.
 *
 * A Bluetooth earphone plays music over A2DP (speaker only). Its microphone is only reachable over the "call"
 * profile (HFP / SCO, or LE Audio), so while DriveSafe is ON and a headset with a mic is connected we route the
 * phone's communication audio to it:
 *   Android 12+ : AudioManager.setCommunicationDevice(headset)        (the supported way)
 *   Android 7-11: startBluetoothSco() + wait for SCO_AUDIO_STATE_CONNECTED (max 3 s)
 * The recorder then uses AudioSource.VOICE_COMMUNICATION, and DriveSafe's own voice is played as voice
 * communication, so both go through the headset. If the headset disconnects mid-ride we fall back to the phone mic
 * at once and tell the app ("headset" event). Nothing here needs a runtime permission (MODIFY_AUDIO_SETTINGS is
 * a normal permission; BLUETOOTH, for SCO on Android 11 and older, too).
 */
final class HeadsetAudio {
    interface Listener { void onChange(JSObject state); }

    private static final int SCO_TIMEOUT_MS = 3000;

    private final Context ctx;
    private final AudioManager am;
    private final Handler main;
    private final Listener listener;
    private volatile boolean micOn = false;
    private boolean wanted = false;          // the app asked for the headset mic (DriveSafe is ON)
    private boolean modeChanged = false;     // only give back an audio mode we changed (never touch a phone call's)
    private boolean onCall = false;          // a phone call owns the headset: never take it back during the call
    private BroadcastReceiver scoReceiver;
    private Runnable scoTimeout;
    private final AudioDeviceCallback devices = new AudioDeviceCallback() {
        @Override public void onAudioDevicesAdded(AudioDeviceInfo[] added) { if (hasBluetooth(added)) changed(true); }
        @Override public void onAudioDevicesRemoved(AudioDeviceInfo[] removed) { if (hasBluetooth(removed)) changed(false); }
    };

    HeadsetAudio(Context ctx, Handler main, Listener listener) {
        this.ctx = ctx.getApplicationContext();
        this.am = (AudioManager) this.ctx.getSystemService(Context.AUDIO_SERVICE);
        this.main = main;
        this.listener = listener;
        am.registerAudioDeviceCallback(devices, main);
    }

    boolean micActive() { return micOn; }

    /** A Bluetooth headset / earphone is connected (any profile). */
    boolean connected() {
        for (AudioDeviceInfo d : am.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) if (isBluetooth(d.getType())) return true;
        return false;
    }

    /** The headset's microphone, or null if the connected headset has none (or none is connected). */
    AudioDeviceInfo micDevice() {
        if (Build.VERSION.SDK_INT >= 31) {
            for (AudioDeviceInfo d : am.getAvailableCommunicationDevices()) {
                int t = d.getType();
                if (t == AudioDeviceInfo.TYPE_BLUETOOTH_SCO || t == AudioDeviceInfo.TYPE_BLE_HEADSET) return d;
            }
            return null;
        }
        for (AudioDeviceInfo d : am.getDevices(AudioManager.GET_DEVICES_INPUTS)) {
            if (d.getType() == AudioDeviceInfo.TYPE_BLUETOOTH_SCO) return d;
        }
        return null;
    }

    String name() {
        for (AudioDeviceInfo d : am.getDevices(AudioManager.GET_DEVICES_OUTPUTS)) {
            if (isBluetooth(d.getType()) && d.getProductName() != null) return d.getProductName().toString();
        }
        return "";
    }

    JSObject state() {
        JSObject s = new JSObject();
        s.put("connected", connected());
        s.put("hasMic", micDevice() != null);
        s.put("active", micOn);
        s.put("route", micOn ? "bluetooth" : "phone");
        s.put("name", name());
        return s;
    }

    interface Done { void done(boolean ok); }

    /** Route the microphone to the headset. done(false) = no headset mic: the phone mic is used. Main thread.
     * Exactly one answer per call: a start that is cancelled (OFF, a phone call) answers false. */
    void start(Done done) {
        wanted = true;
        if (micOn) { done.done(true); return; }
        if (onCall) { done.done(false); return; } // during a call the headset belongs to the call
        if (pending != null) { waiters.add(done); return; } // already starting (A2DP + HFP connect = two callbacks)
        AudioDeviceInfo dev = micDevice();
        if (dev == null) { done.done(false); return; }
        try {
            am.setMode(AudioManager.MODE_IN_COMMUNICATION);
            modeChanged = true;
            if (Build.VERSION.SDK_INT >= 31) {
                micOn = am.setCommunicationDevice(dev);
                if (!micOn) stopRouting();
                done.done(micOn);
                return;
            }
            pending = done;
            startLegacySco();
        } catch (Exception e) {
            stopRouting();
            done.done(false);
        }
    }

    private Done pending;                                      // the legacy SCO start in progress
    private final java.util.List<Done> waiters = new java.util.ArrayList<>();
    private boolean scoRequested = false;                      // startBluetoothSco() was called: always undo it

    private void finishPending(boolean ok) {
        Done d = pending;
        pending = null;
        java.util.List<Done> w = new java.util.ArrayList<>(waiters);
        waiters.clear();
        if (d != null) d.done(ok);
        for (Done x : w) x.done(ok);
    }

    @SuppressWarnings("deprecation")
    private void startLegacySco() {
        scoReceiver = new BroadcastReceiver() {
            @Override public void onReceive(Context c, Intent i) {
                if (isInitialStickyBroadcast()) return; // the last state from before (e.g. a call's): not ours
                int st = i.getIntExtra(AudioManager.EXTRA_SCO_AUDIO_STATE, AudioManager.SCO_AUDIO_STATE_ERROR);
                if (st == AudioManager.SCO_AUDIO_STATE_CONNECTED && pending != null) {
                    main.removeCallbacks(scoTimeout);
                    micOn = true;
                    finishPending(true);
                } else if (st == AudioManager.SCO_AUDIO_STATE_DISCONNECTED && micOn) {
                    stopRouting();
                    notifyChange();
                }
            }
        };
        if (Build.VERSION.SDK_INT >= 33) {
            ctx.registerReceiver(scoReceiver, new IntentFilter(AudioManager.ACTION_SCO_AUDIO_STATE_UPDATED), Context.RECEIVER_NOT_EXPORTED);
        } else {
            ctx.registerReceiver(scoReceiver, new IntentFilter(AudioManager.ACTION_SCO_AUDIO_STATE_UPDATED));
        }
        scoTimeout = () -> {
            if (pending == null) return;
            stopRouting(); // the headset never opened its mic: keep using the phone mic (answers false)
        };
        main.postDelayed(scoTimeout, SCO_TIMEOUT_MS);
        scoRequested = true;
        am.startBluetoothSco();
        am.setBluetoothScoOn(true);
    }

    /** A phone call starts (or is about to be answered): let go of the headset so the call gets it cleanly. */
    void pauseForCall() {
        onCall = true;
        stopRouting();
    }

    /** The call ended: if DriveSafe is still ON, use the headset mic again. */
    void resumeAfterCall() {
        if (!onCall) return;
        onCall = false;
        if (wanted) start(ok -> notifyChange());
    }

    /** Call watching stopped (DriveSafe OFF): forget any call state so the next ride can use the headset. */
    void clearCall() {
        onCall = false;
    }

    /** DriveSafe switched OFF: give the audio back to normal (music, Maps voice over A2DP). */
    void stop() {
        wanted = false;
        stopRouting();
    }

    @SuppressWarnings("deprecation")
    private void stopRouting() {
        boolean was = micOn;
        micOn = false;
        if (scoTimeout != null) main.removeCallbacks(scoTimeout);
        if (scoReceiver != null) { try { ctx.unregisterReceiver(scoReceiver); } catch (Exception ignored) {} scoReceiver = null; }
        if (modeChanged || was || scoRequested) {
            try {
                if (Build.VERSION.SDK_INT >= 31) {
                    am.clearCommunicationDevice();
                } else if (scoRequested) {
                    am.setBluetoothScoOn(false);
                    am.stopBluetoothSco();
                }
                if (modeChanged) am.setMode(AudioManager.MODE_NORMAL);
            } catch (Exception ignored) {
                // audio service busy (e.g. a phone call): Android restores routing itself after the call
            }
        }
        modeChanged = false;
        scoRequested = false;
        finishPending(false); // a start that was still waiting gets its answer: phone mic
    }

    void release() {
        stop();
        try { am.unregisterAudioDeviceCallback(devices); } catch (Exception ignored) {}
    }

    private void changed(boolean added) {
        if (!added && micOn && micDevice() == null) stopRouting();          // headset gone: phone mic, at once
        if (added && wanted && !micOn) { start(ok -> notifyChange()); return; } // headset back while ON: use it
        notifyChange();
    }

    private void notifyChange() {
        if (listener != null) listener.onChange(state());
    }

    private static boolean hasBluetooth(AudioDeviceInfo[] ds) {
        for (AudioDeviceInfo d : ds) if (isBluetooth(d.getType())) return true;
        return false;
    }

    private static boolean isBluetooth(int t) {
        if (t == AudioDeviceInfo.TYPE_BLUETOOTH_A2DP || t == AudioDeviceInfo.TYPE_BLUETOOTH_SCO) return true;
        return Build.VERSION.SDK_INT >= 31 && (t == AudioDeviceInfo.TYPE_BLE_HEADSET || t == AudioDeviceInfo.TYPE_BLE_SPEAKER);
    }
}
