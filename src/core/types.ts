/** Shapes shared with the FastAPI backend (see backend/app/schemas.py and /api/docs). */

export type Lang = 'hi' | 'en' | 'hinglish' | 'mr' | 'kn';
export type Vehicle = 'bike' | 'car';

/** Browser / Android speech engines only know BCP-47 codes. Hinglish is recognised as Hindi. */
export const webLang = (l: Lang): 'hi-IN' | 'en-IN' | 'mr-IN' | 'kn-IN' =>
  (l === 'en' ? 'en-IN' : l === 'mr' ? 'mr-IN' : l === 'kn' ? 'kn-IN' : 'hi-IN');

export type Heard = {
  text: string;
  /** the phone heard the name "Orion" in the sound itself (on-device keyword spotting) */
  nameHeard?: boolean;
  /** 0 = engine gives none */
  confidence: number;
  provider?: string;
  /** language the speech engine detected: DriveSafe replies in it */
  language?: 'en' | 'hi' | 'mr' | 'kn' | null;
  /** how far the voice stood above the road while recording (the recorder measures it) */
  noise?: Noise;
};
export type Noise = 'quiet' | 'noisy' | 'loud';

export type SavedPlace = { name: string; address: string };
export type Contact = { name: string; phone: string; aliases?: string[] };
/** one call from the phone's call log, for "who called me?" (name "" = not in contacts) */
export type CallInfo = { name: string; phone: string; kind: 'missed' | 'incoming' | 'outgoing'; minutes_ago: number };
export type Profile = {
  city: string | null;
  vehicle: Vehicle;
  home: string | null;
  places: SavedPlace[];
  /** the Android app sends the rider's contacts; the website uses the server's demo contacts */
  contacts?: Contact[];
  /** people SOS texts (all) and calls (the first). Kept on the phone, sent with each request, never stored on the server */
  emergency_contacts?: Contact[];
};

/** What DriveSafe asked: request = "what do you need?", destination = "where to?", query = "what to find?" */
export type Asked = 'request' | 'destination' | 'query' | 'confirm' | 'who' | 'message' | 'pick';
export type Mode = 'two_wheeler' | 'driving' | 'walking' | 'transit';
export type Pending = {
  ask: Asked;
  intent?: 'directions' | 'change_destination' | 'search_nearby' | 'show_place' | 'route_info' | 'traffic' | 'call' | 'message'
    | 'ride' | 'incoming_call' | 'sos' | 'crash_check' | 'emergency_contact' | null;
  destination?: string | null;
  contact?: Contact | null;
  message?: string | null;
  options?: Contact[];
  origin?: string | null;
  mode?: Mode | null;
  stops?: string[];
  avoid?: ('tolls' | 'highways')[];
};
export type TurnContext = { pending: Pending | null; last_reply: string | null; misses: number;
  /** the place Maps is guiding to: a new place said while navigating changes the route without a yes / no card */
  navigating?: string | null };

export type Action = {
  type: 'directions' | 'route_preview' | 'open_maps' | 'search' | 'show_place' | 'traffic' | 'call' | 'message' | 'ride'
    | 'answer_call' | 'reject_call' | 'sos' | 'read_calls' | 'close_maps' | 'close_app' | 'open_app';
  /** sos: who gets the location SMS (all) and the call (first). Empty = the 112 dial screen opens */
  contacts?: Contact[];
  /** sos: seconds the phone waits before sending, so the rider can still say ना. 0 = now */
  delay_s?: number;
  /** ride: Android package of the cab app (Uber / Ola / Rapido) */
  app_package?: string | null;
  /** e.g. sms: when Telegram is not installed */
  fallback_url?: string | null;
  phone?: string | null;
  message?: string | null;
  label: string;
  web_url: string;
  android_uri: string;
  mode?: Mode | null;
  /** null = from the current location */
  origin?: string | null;
  /** places to pass on the way (max 3) */
  stops?: string[];
  /** tolls / highways: applied by the Android Maps intent only */
  avoid?: string[];
  /** Android only: the app performs it itself (places the call / sends the SMS) */
  auto?: boolean;
  channel?: 'sms' | 'telegram' | null;
};

export type TurnRequest = {
  /** the app: is the Maps helper (accessibility) on? off = "maps band karo" can't stop Google's navigation */
  maps_helper?: boolean | null;
  /** "incoming_call" (Android): the phone rings; crash = the phone felt a hard fall; sos_fired = the phone sent the
   * SOS by itself (nobody answered) */
  event?: 'start' | 'utterance' | 'incoming_call' | 'crash' | 'sos_fired' | 'call_info';
  /** event "call_info": the call the phone found for "who called me?" (null = none) */
  call_info?: CallInfo | null;
  /** event "incoming_call": who is calling (name "" = not in contacts) */
  caller?: Contact | null;
  text?: string;
  lang: Lang;
  context?: TurnContext | null;
  profile: Profile;
  /** "android": the app places calls / sends SMS itself after हाँ. The website sends "web". */
  platform?: 'web' | 'android';
  /** language detected by speech-to-text */
  spoken_lang?: 'en' | 'hi' | 'mr' | 'kn' | null;
  /** in noise DriveSafe asks the rider to speak up */
  noise?: Noise;
  /** the app: the language picked after ON is fixed (heard and answered only in it; "मराठीत बोल" changes it) */
  lock_lang?: boolean;
};

/** A setting the rider changed by voice ("मराठीत बोल", "dark mode", "Wispr चालू करो"): the app saves it. */
export type SettingsChange = { lang?: 'hi' | 'en' | 'mr' | 'kn'; vehicle?: Vehicle; theme?: 'light' | 'dark'; wispr?: boolean };

export type UiIcon = 'maps' | 'call' | 'telegram' | 'delivery' | 'search' | 'traffic' | 'ride';
/** What the website and the app show for a turn (built by the server so both always match). */
export type Ui = {
  screen: 'listening' | 'confirm' | 'handoff' | 'unclear' | 'gave_up';
  highlight: string | null;
  status: string;
  card: { icon: UiIcon; title: string; subtitle: string; question: string; hint: string; yes: string; no: string } | null;
  handoff: { icon: UiIcon; title: string; subtitle: string; button: string; hint: string } | null;
  try_saying: string[];
  tries: { used: number; max: number } | null;
  /** seconds until the phone sends the SOS by itself (shown on the card) */
  countdown?: number | null;
};

export type TurnResponse = {
  intent: { intent: string; [k: string]: unknown };
  reply: string;
  reply_lang: string;
  action: Action | null;
  context: TurnContext;
  session: 'continue' | 'end';
  expect: Asked | null;
  understood_by: 'rules' | 'llm' | 'meaning' | 'none';
  ui: Ui;
  /** save this on the device (the server keeps nothing) */
  profile_update?: { emergency_contacts?: Contact[]; settings?: SettingsChange } | null;
};

export type Budget = Record<string, { used: number; limit: number; left: number }>;

export type ServerConfig = {
  release: string;
  features: Record<string, boolean>;
  languages: Lang[];
  /** wispr: the server has a Wispr Flow key (else the Wispr switch uses the Wispr Flow keyboard) */
  stt: { order: string[]; sarvam: boolean; groq: boolean; wispr?: boolean };
  tts: { sarvam: boolean };
  nlu_llm: boolean;
  budget: Budget;
  demo_job: { customer_name: string; address: string; pickup_name?: string; pickup_address?: string };
};
