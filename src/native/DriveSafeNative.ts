import { Capacitor, registerPlugin, type PluginListenerHandle } from '@capacitor/core';

/**
 * Our own Android plugin (android/app/src/main/java/in/drivesafe/app/DriveSafeNativePlugin.java).
 * One small plugin instead of several third-party ones: phone speech recognition, phone voice,
 * opening Maps / the dialer / other apps, and the floating "top island" over other apps.
 */
export type IslandMode = 'idle' | 'listening' | 'speaking' | 'confirm' | 'done' | 'error';

export type CallState = 'ringing' | 'offhook' | 'idle';

/** route = which microphone DriveSafe hears through right now */
export type HeadsetState = { connected: boolean; hasMic: boolean; active: boolean; route: 'bluetooth' | 'phone'; name: string };

export interface DriveSafeNativePlugin {
  /* speech -> text (Android SpeechRecognizer). Rejects with a message that is one of our SpeechErrorCodes. */
  speechAvailable(): Promise<{ available: boolean }>;
  listen(opts: { lang: string }): Promise<{ text: string; confidence: number }>;
  stopListening(): Promise<void>;
  /** records ONE sentence natively (works behind Maps); rejects no-speech / not-allowed / aborted.
   * Silence, steady traffic, horns and passing vehicles never resolve (VoiceDetector.java).
   * noise = quiet | noisy | loud (how far the voice stood above the road), snr in dB. */
  recordUtterance(opts?: { maxWaitMs?: number; endSilenceMs?: number; shortEndSilenceMs?: number; minSpeechMs?: number; maxSpeechMs?: number }): Promise<{
    wav: string; route: 'bluetooth' | 'phone'; noisy: boolean; why: string; noise?: 'quiet' | 'noisy' | 'loud'; snr?: number;
    /** the phone heard "Orion" in the sound itself (OrionSpotter.java) */
    orion?: boolean }>;
  stopRecording(): Promise<void>;

  /* text -> speech (Android TextToSpeech). Resolves when the sentence has been spoken. */
  speak(opts: { text: string; lang: string }): Promise<void>;
  /** plays a WAV (base64) natively and resolves when it ends: works behind other apps */
  playAudio(opts: { wav: string }): Promise<void>;
  stopAudio(): Promise<void>;
  stopSpeaking(): Promise<void>;

  /* hand-off: carries out the backend's action (Maps, call after हाँ, SMS after हाँ) */
  act(action: Record<string, unknown>): Promise<{ result: 'opened' | 'called' | 'dialer' | 'sent' | 'composer' | 'answered'
    | 'declined' | 'duplicate' | 'armed' | 'sos' | 'failed' }>;

  /* safety: SOS and the crash check (android/.../Sos.java). The phone owns the countdown and the sending. */
  /** the rider's emergency contacts, kept on the phone so an SOS works with no server */
  setEmergency(opts: { contacts: { name: string; phone: string }[]; message?: string }): Promise<void>;
  /** the rider is fine / said ना: stop the countdown */
  sosCancel(): Promise<{ cancelled: boolean }>;
  /** "crashDetected" was heard and the app is asking the rider (the phone's own voice stays quiet) */
  crashAck(): Promise<void>;
  /** start the crash check as if the phone had fallen (testing, demo backup) */
  crashTest(): Promise<void>;
  openUrl(opts: { url: string }): Promise<{ opened: boolean }>;
  launchApp(opts: { packageName: string }): Promise<{ opened: boolean }>;
  isInstalled(opts: { packageName: string }): Promise<{ installed: boolean }>;

  /* every permission at the start: microphone, contacts, phone calls, SMS, location (for the SOS message), calls */
  /** calls = call detection works (phone state); calllog = caller's number (and SOS: was the call picked up?);
   * answercalls = answer / decline by voice; location = where the rider is, for the SOS message */
  requestAll(): Promise<{ microphone: boolean; contacts: boolean; phone: boolean; sms: boolean; location: boolean;
    calls: boolean; calllog: boolean; answercalls: boolean }>;

  /* incoming calls by voice (while ON): "incomingCall" when the phone rings, "callState" ringing / offhook / idle */
  watchCalls(opts: { enabled: boolean }): Promise<{ watching: boolean }>;

  /* the rider's contacts (asks the Contacts permission first; max 200) */
  loadContacts(): Promise<{ granted: boolean; contacts: { name: string; phone: string }[] }>;
  /** "who called me?": the latest missed call of the last 24 h, else the latest incoming call (name "" = unknown) */
  lastCall(): Promise<{ found: boolean; granted: boolean; name?: string; phone?: string; kind?: 'missed' | 'incoming'; minutesAgo?: number }>;
  /** searches ALL contacts on the phone by part of a name or number (loadContacts returns only the first 200) */
  searchContacts(opts: { query: string }): Promise<{ contacts: { name: string; phone: string }[] }>;

  /* microphone permission */
  checkMic(): Promise<{ granted: boolean }>;
  requestMic(): Promise<{ granted: boolean }>;

  /* floating island ("display over other apps") */
  canDrawOverlays(): Promise<{ granted: boolean }>;
  /** opens Android's settings page for this permission; resolves when the rider comes back */
  requestOverlay(): Promise<{ granted: boolean }>;
  /** DriveSafe switched ON: start the foreground service (keeps the mic usable while minimised) */
  islandStart(): Promise<void>;
  /** DriveSafe switched OFF: stop the service and remove the island */
  islandStop(): Promise<void>;
  /** show or hide the island (shown only while the app is minimised and DriveSafe is ON) */
  islandVisible(opts: { visible: boolean }): Promise<void>;
  islandUpdate(opts: { mode: IslandMode; title: string; text: string; yes?: string; no?: string }): Promise<void>;
  /** Wispr mode: a text box on the island that the Wispr Flow keyboard types into over other apps ("islandText") */
  islandWispr(opts: { enabled: boolean; hint?: string; send?: string; help?: string }): Promise<void>;
  /** the app's theme: the floating card and Wispr box are dark at night too */
  islandTheme(opts: { dark: boolean }): Promise<void>;
  /** bring DriveSafe back to the front */
  bringToFront(): Promise<void>;
  /** Android back on the last screen: send DriveSafe to the background (it keeps listening while ON) */
  minimize(): Promise<void>;
  /** the Exit button: stop the floating orb and close the app */
  exitApp(): Promise<void>;
  /** the rider's language: the phone's own SOS voice, SOS SMS and notification follow it */
  setLang(opts: { lang: 'hi' | 'mr' | 'en' | 'kn' }): Promise<void>;
  /** Android's Bluetooth screen (connect / disconnect a headset there) */
  openBluetoothSettings(): Promise<void>;
  /** "Change route by voice" (Android accessibility helper that presses Maps' "Yes" on "Exit navigation?"): on? */
  mapsHelperState(): Promise<{ enabled: boolean }>;
  /** Settings → Accessibility, to turn the helper on once */
  openMapsHelperSettings(): Promise<void>;

  /* Bluetooth headset / helmet: its microphone while DriveSafe is ON (falls back to the phone mic by itself) */
  headsetStatus(): Promise<HeadsetState>;
  headsetMicStart(): Promise<HeadsetState>;
  headsetMicStop(): Promise<HeadsetState>;
  /** headset button = talk to DriveSafe ("headsetButton" event) */
  headsetButtons(opts: { enabled: boolean }): Promise<void>;

  addListener(event: 'speechPartial', fn: (e: { text: string }) => void): Promise<PluginListenerHandle>;
  addListener(event: 'headset', fn: (e: HeadsetState) => void): Promise<PluginListenerHandle>;
  addListener(event: 'incomingCall', fn: (e: { name: string; phone: string }) => void): Promise<PluginListenerHandle>;
  addListener(event: 'callState', fn: (e: { state: CallState }) => void): Promise<PluginListenerHandle>;
  addListener(event: 'headsetButton', fn: (e: { press: 'short' | 'long' }) => void): Promise<PluginListenerHandle>;
  addListener(event: 'islandTap' | 'islandYes' | 'islandNo' | 'islandAction' | 'appPause' | 'appResume', fn: () => void): Promise<PluginListenerHandle>;
  /** crashDetected: a hard fall, the countdown is running. sosFired: nobody answered, the phone sent the SOS. */
  addListener(event: 'crashDetected' | 'sosFired', fn: () => void): Promise<PluginListenerHandle>;
  /** the Android back button / gesture (only sent while the app listens for it; otherwise the app is minimised) */
  addListener(event: 'backButton', fn: () => void): Promise<PluginListenerHandle>;
  /** words Wispr Flow typed into the island's box (DriveSafe in the background) */
  addListener(event: 'islandText', fn: (e: { text: string }) => void): Promise<PluginListenerHandle>;
}

export const DriveSafeNative = registerPlugin<DriveSafeNativePlugin>('DriveSafeNative');

export const isNative = (): boolean => Capacitor.isNativePlatform();
