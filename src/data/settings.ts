import type { Contact, Profile, Vehicle } from '../core/types';

/** हिन्दी | मराठी | ಕನ್ನಡ | English. Hinglish speech is understood in all of them. */
export type UiLang = 'hi' | 'en' | 'mr' | 'kn';

export type Settings = {
  lang: UiLang;
  vehicle: Vehicle;
  city: string;
  home: string;
  /** true = never call Sarvam/Groq (browser speech + device voice only) */
  freeOnly: boolean;
  wakeRequired: boolean;
  threshold: number;
  /** people SOS texts and calls, in order (max 3). Added by voice: "Mummy ko emergency contact banao" */
  emergencyContacts: Contact[];
  /** light = sunlight, dark = night. Changed in the ☰ menu or by voice ("dark mode") */
  theme: 'light' | 'dark';
  /** the Wispr Flow switch in the ☰ menu: the rider talks to DriveSafe through Wispr Flow */
  wispr: boolean;
  /** "Orion" first: DriveSafe acts only when the rider says its name ("Orion, Aai ko call karo"). SOS words and
   * answers to DriveSafe's own question never need it. Switch in the ☰ menu (off = every sentence counts). */
  orion: boolean;
};

export const DEFAULTS: Settings = {
  lang: 'hi',
  vehicle: 'bike',
  city: 'Pune',
  home: '',
  freeOnly: false,
  wakeRequired: false,
  threshold: 0.5,
  emergencyContacts: [],
  theme: 'light',
  wispr: false,
  orion: true,
};

export const CITIES = ['Pune', 'Mumbai', 'Bengaluru', 'Delhi', 'Hyderabad', 'Chennai', 'Kolkata', 'Ahmedabad', 'Jaipur', 'Lucknow'];

const KEY = 'drivesafe.settings.v3';

/** What the backend needs to know about the rider (see TurnRequest.profile). */
export function toProfile(s: Settings): Profile {
  return { city: s.city || null, vehicle: s.vehicle, home: s.home.trim() || null, places: [],
    emergency_contacts: (s.emergencyContacts ?? []).map(({ name, phone }) => ({ name, phone })) };
}

/** Words that help speech-to-text spell local names correctly. */
export function keyterms(s: Settings): string[] {
  return [s.city].filter(Boolean);
}

/** localStorage can throw (private mode) or be missing (tests). Never let that crash the app. */
export function loadSettings(): Settings {
  try {
    const raw = typeof localStorage !== 'undefined' ? localStorage.getItem(KEY) : null;
    const s = raw ? { ...DEFAULTS, ...JSON.parse(raw) } : { ...DEFAULTS };
    if (!['hi', 'en', 'mr', 'kn'].includes(s.lang)) s.lang = 'hi'; // Marathi / Kannada stay after a restart
    if (s.theme !== 'dark') s.theme = 'light';
    s.wispr = s.wispr === true;
    s.orion = s.orion !== false;
    if (!Array.isArray(s.emergencyContacts)) s.emergencyContacts = [];
    return s;
  } catch {
    return { ...DEFAULTS };
  }
}

export function saveSettings(s: Settings): void {
  try {
    if (typeof localStorage !== 'undefined') localStorage.setItem(KEY, JSON.stringify(s));
  } catch {
    /* ignore */
  }
}
