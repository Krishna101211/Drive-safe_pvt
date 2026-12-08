import { useCallback, useEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import { getConfig, pickApiBase } from '../api/client';
import { brainWithContacts, preloadContacts } from './contacts';
import { DriveController, type DriveConfig } from '../core/driveController';
import type { Contact, ServerConfig, SettingsChange, TurnRequest, TurnResponse } from '../core/types';
import { toProfile, type Settings } from '../data/settings';
import { openAction } from '../platform/android';
import { NativeCloudSpeechProvider } from '../speech/NativeCloudSpeechProvider';
import { DriveSafeNative, isNative, type HeadsetState } from '../native/DriveSafeNative';
import { NativeSpeechProvider } from '../speech/NativeSpeechProvider';
import { WisprTextProvider } from '../speech/WisprTextProvider';
import { syncEmergencyContacts, withSafety } from './safety';
import { createAppSpeaker } from './voice';
import type { CallInfo } from '../core/types';

/** "who called me?": the phone's call log (the latest missed call of the last day, else the latest incoming call). */
async function readLastCall(): Promise<CallInfo | null> {
  if (!isNative()) return null;
  const r = await DriveSafeNative.lastCall();
  if (!r.found || !r.phone) return null;
  return { name: r.name ?? '', phone: r.phone, kind: r.kind ?? 'missed', minutes_ago: Math.max(0, r.minutesAgo ?? 0) };
}

/**
 * The Android app's DriveController: the same backend brain as the website (POST /api/v1/turn with
 * platform "android"), wired to the phone:
 *   speech -> text: Sarvam/Groq through our server, else the phone's SpeechRecognizer (guide 4.5)
 *   voice:          Sarvam through our server, played natively (also while floating); phone voice = optional fallback
 *   actions:        android_uri in Google Maps; after हाँ, auto call / SMS (guide 4.3, 4.6)
 *   safety:         spoken SOS, the crash check after a hard fall, emergency contacts added by voice (src/app/safety.ts)
 */
/** How the Wispr Flow switch works right now: off, through our server's Wispr key (hands-free), or the Wispr box
 * (Wispr Flow types into DriveSafe; used when the server has no Wispr key). */
export type WisprMode = 'off' | 'api' | 'keyboard';

/** Settings the rider changed by voice ("मराठीत बोल", "dark mode") come back in profile_update.settings. */
/** Tells the server whether the Maps helper is on, so "maps band karo" is answered honestly (checked on each request:
 * the rider may have switched it on in Settings meanwhile). */
function withMapsHelper(brain: (r: TurnRequest) => Promise<TurnResponse>) {
  return async (req: TurnRequest) => {
    const maps_helper = isNative() ? await DriveSafeNative.mapsHelperState().then((r) => r.enabled).catch(() => null) : null;
    return brain({ ...req, maps_helper });
  };
}

function withSettings(brain: (r: TurnRequest) => Promise<TurnResponse>, onSettings: (c: SettingsChange) => void) {
  return async (req: TurnRequest) => {
    const res = await brain(req);
    const change = res.profile_update?.settings;
    if (change) onSettings(change);
    return res;
  };
}

export function useAppDrive(settings: Settings, onEmergencyContacts: (list: Contact[]) => void,
  onSettings: (c: SettingsChange) => void = () => undefined) {
  const [server, setServer] = useState<ServerConfig | null>(null);
  const [checked, setChecked] = useState(false);
  const [background, setBackground] = useState(false);
  const [headset, setHeadset] = useState<HeadsetState | null>(null);
  const [noisy, setNoisy] = useState(false);

  useEffect(() => {
    let live = true;
    preloadContacts();
    void pickApiBase().then(getConfig).then((c) => {
      if (!live) return;
      setServer(c);
      setChecked(true);
    });
    return () => { live = false; };
  }, []);

  const cloudStt = !!server && server.stt.order.length > 0 && !settings.freeOnly;
  const cloudVoice = !!server && server.tts.sarvam && !settings.freeOnly;

  const settingsRef = useRef(settings);
  settingsRef.current = settings;
  const cfgRef = useRef<DriveConfig | null>(null);
  // the language picked after ON is locked: no auto-detect, no flipping in road noise ("मराठीत बोल" changes it)
  // "Orion" first (☰ menu): only sentences with the name count; SOS words and answers to DriveSafe always do
  cfgRef.current = { lang: settings.lang, profile: toProfile(settings), threshold: settings.threshold,
    wakeRequired: true, lockLang: true }; // "Orion" first, always (no switch)
  const voiceRef = useRef(cloudVoice);
  voiceRef.current = cloudVoice;
  const saveEmergency = useRef(onEmergencyContacts);
  saveEmergency.current = onEmergencyContacts;
  const saveSettings = useRef(onSettings);
  saveSettings.current = onSettings;
  const wisprText = useMemo(() => new WisprTextProvider(), []);
  const wisprMode: WisprMode = !settings.wispr ? 'off' : server?.stt.wispr && !settings.freeOnly ? 'api' : 'keyboard';

  // Voice: Sarvam, played by the phone (src/app/voice.ts). Phone TTS fallback: VOICE.deviceVoiceFallback (off).
  const speaker = useMemo(() => createAppSpeaker(() => voiceRef.current), []);

  const ctrl = useMemo(
    () => new DriveController(() => cfgRef.current!, [new NativeSpeechProvider()], {
      // the backend decides everything; "android" = it may mark a confirmed call / SMS as auto: true
      // platform "android" + the rider's contacts (asked the first time a call / message is asked), then the safety wiring
      brain: withSettings(withSafety(withMapsHelper(brainWithContacts), (list) => saveEmergency.current(list)), (c) => saveSettings.current(c)),
      speak: speaker.speak,
      readCalls: readLastCall,
      cancelSpeech: speaker.cancel,
      openUrl: () => false,
      openAction,
    }),
    [speaker],
  );
  const snap = useSyncExternalStore(ctrl.subscribe.bind(ctrl), ctrl.getSnapshot, ctrl.getSnapshot);

  // Cloud speech first, also in the background over Maps: it records natively inside DriveSafe, which keeps the mic
  // through its foreground service (the web recorder and the Google recogniser both stop when the app is hidden).
  const applyProviders = useCallback((bg: boolean) => {
    setBackground(bg);
    // Wispr box: Wispr Flow types into DriveSafe, so DriveSafe's own mic stays off: on the home screen into the
    // Wispr box, over Maps into the box on the floating island. DriveSafe takes words only from Wispr Flow.
    if (wisprMode === 'keyboard') { ctrl.setProviders([wisprText]); return; }
    const engine = wisprMode === 'api' ? 'wispr' as const : undefined;
    ctrl.setProviders(cloudStt
      // no hint words: sending the city ("Pune") made Sarvam hear "Pune" in background noise
      ? [new NativeCloudSpeechProvider(() => [], () => settingsRef.current.city || null,
          (a) => setNoisy(a.noisy && a.route === 'phone'), () => ({ lock: true, engine })), new NativeSpeechProvider()]
      : [new NativeSpeechProvider()]);
  }, [ctrl, cloudStt, wisprMode, wisprText]);
  useEffect(() => {
    applyProviders(background);
    // a switch of engine mid-ride: stop the one that is listening now, the loop starts the new one
    if (ctrl.getSnapshot().state === 'listening') ctrl.restartListening();
  }, [applyProviders]); // eslint-disable-line react-hooks/exhaustive-deps

  // the phone's own SOS voice, SOS SMS and notification speak the rider's language too
  useEffect(() => { if (isNative()) void DriveSafeNative.setLang({ lang: settings.lang }).catch(() => undefined); }, [settings.lang]);

  useEffect(() => () => {
    ctrl.stop(); // leaving the screen releases the microphone...
    if (isNative()) { // ...and gives back the headset, the headset button and call watching
      void DriveSafeNative.headsetMicStop().catch(() => undefined);
      void DriveSafeNative.headsetButtons({ enabled: false }).catch(() => undefined);
      void DriveSafeNative.watchCalls({ enabled: false }).catch(() => undefined);
    }
  }, [ctrl]);

  // Bluetooth headset / helmet: while ON, DriveSafe hears through its mic (and speaks into it). Plugging it in or
  // out mid-ride switches by itself (HeadsetAudio.java); OFF gives the audio back to music and Maps.
  useEffect(() => {
    if (!isNative()) return;
    let live = true;
    void DriveSafeNative.headsetStatus().then((h) => live && setHeadset(h)).catch(() => undefined);
    const subs = [
      DriveSafeNative.addListener('headset', (h) => setHeadset(h)),
      // headset / helmet button while ON: cut DriveSafe short and listen right away
      DriveSafeNative.addListener('headsetButton', () => { if (ctrl.getSnapshot().active) ctrl.talkNow(); }),
      // incoming calls by voice: "Rahul का कॉल है, उठाऊँ?"; during a call DriveSafe does not listen
      DriveSafeNative.addListener('incomingCall', (c) => void ctrl.incomingCall(c)),
      DriveSafeNative.addListener('callState', (e) => ctrl.callState(e.state)),
    ];
    return () => {
      live = false;
      subs.forEach((s) => void s.then((h) => h.remove()));
    };
  }, [ctrl]);
  // Only while ON: the headset mic and the headset button. While OFF the button stays with the rider's music app
  // (pressing play must never switch DriveSafe on), and an audio mode DriveSafe never changed is never touched.
  const wasActive = useRef(false);
  useEffect(() => {
    if (!isNative()) return;
    if (snap.active === wasActive.current) return;
    wasActive.current = snap.active;
    const call = snap.active ? DriveSafeNative.headsetMicStart() : DriveSafeNative.headsetMicStop();
    void call.then(setHeadset).catch(() => undefined);
    void DriveSafeNative.headsetButtons({ enabled: snap.active }).catch(() => undefined);
    void DriveSafeNative.watchCalls({ enabled: snap.active }).catch(() => undefined);
    if (!snap.active) setNoisy(false);
  }, [snap.active]);


  // the phone keeps its own copy of the emergency contacts: an SOS must work with no server
  const emergencyKey = JSON.stringify(settings.emergencyContacts ?? []);
  useEffect(() => syncEmergencyContacts(JSON.parse(emergencyKey) as Contact[]), [emergencyKey]);

  // a hard fall / an SOS the phone sent by itself: bring it into the conversation ("आप ठीक हैं?")
  useEffect(() => {
    const subs = [
      DriveSafeNative.addListener('crashDetected', () => void ctrl.event('crash')),
      DriveSafeNative.addListener('sosFired', () => void ctrl.event('sos_fired')),
    ];
    return () => { subs.forEach((p) => void p.then((h) => h.remove()).catch(() => undefined)); };
  }, [ctrl]);

  return { ctrl, snap, server, serverChecked: checked, cloudStt, cloudVoice, applyProviders, headset, noisy, wisprText, wisprMode };
}
