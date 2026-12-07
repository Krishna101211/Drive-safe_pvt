import { postTurn } from '../api/client';
import type { Contact, TurnRequest, TurnResponse } from '../core/types';
import { DriveSafeNative } from '../native/DriveSafeNative';
import { trace } from './debug';

/**
 * The rider's own contacts for "call Rahul" / "Rahul ko bolo…" (guide 2c: profile.contacts, max 200).
 * The Contacts permission is asked the first time the rider asks to call or message someone, not before.
 * Contacts are only sent to our backend with each request; they are never stored on the server.
 */
const GRANTED = 'drivesafe.contacts.granted';

let contacts: Contact[] | null = null; // null = not loaded yet
let asked = false;

function remembered(): boolean {
  try { return localStorage.getItem(GRANTED) === '1'; } catch { return false; }
}
function remember(granted: boolean): void {
  try { localStorage.setItem(GRANTED, granted ? '1' : '0'); } catch { /* ignore */ }
}

async function load(): Promise<void> {
  try {
    const r = await DriveSafeNative.loadContacts();
    remember(r.granted);
    contacts = r.granted ? r.contacts : [];
  } catch {
    contacts = [];
  }
}

/** Already allowed earlier: load them quietly at start (no prompt). */
export function preloadContacts(): void {
  if (remembered() && contacts === null) void load();
}

/* ---- the person the rider names may not be in the first 200 contacts (favourites, then A-Z) ---- */

// Devanagari -> rough English letters, enough to search a contact saved as "Vishal" from "विशाल"
const V: Record<string, string> = { 'अ': 'a', 'आ': 'a', 'इ': 'i', 'ई': 'i', 'उ': 'u', 'ऊ': 'u', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au', 'ऑ': 'o', 'ऎ': 'e', 'ऒ': 'o' };
const M: Record<string, string> = { 'ा': 'a', 'ि': 'i', 'ी': 'i', 'ु': 'u', 'ू': 'u', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au', 'ॉ': 'o', 'ृ': 'ri', 'ॆ': 'e', 'ॊ': 'o' };
const C: Record<string, string> = { 'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'च': 'ch', 'छ': 'chh', 'ज': 'j', 'झ': 'jh', 'ट': 't', 'ठ': 'th',
  'ड': 'd', 'ढ': 'dh', 'ण': 'n', 'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n', 'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm',
  'य': 'y', 'र': 'r', 'ल': 'l', 'ळ': 'l', 'व': 'v', 'श': 'sh', 'ष': 'sh', 'स': 's', 'ह': 'h', 'क़': 'q', 'ज़': 'z', 'फ़': 'f' };
export function toLatin(word: string): string {
  let out = '';
  // Kannada sits at the same places in Unicode as Devanagari (old ISCII layout): "ರಾಹುಲ್" -> "राहुल" by a fixed shift
  const dev = word.normalize('NFC').replace(/[\u0C80-\u0CFF]/g, (k) => String.fromCharCode(k.charCodeAt(0) - 0x380));
  const ch = Array.from(dev.replace(/\u093C/g, '').replace(/[\u200C\u200D]/g, ''));
  for (let i = 0; i < ch.length; i++) {
    const c = ch[i];
    if (C[c]) {
      out += C[c];
      const n = ch[i + 1];
      if (n && M[n]) { out += M[n]; i++; } else if (n === '\u094D') { i++; } else if (n && n !== 'ं' && i + 1 < ch.length) out += 'a';
    } else out += V[c] ?? M[c] ?? (/[a-z0-9]/i.test(c) ? c : c === 'ं' || c === 'ँ' ? 'n' : '');
  }
  return out.toLowerCase();
}

// words that are never a name (commands, "to", respect words), in the languages riders speak
const NOT_A_NAME = new Set(['call', 'phone', 'karo', 'kar', 'lagao', 'lav', 'ko', 'la', 'message', 'bhejo', 'bolo', 'sang', 'pathav',
  'kholo', 'sir', 'ji', 'bhai', 'bhaiya', 'dada', 'tai', 'please', 'emergency', 'contact', 'banao', 'banav', 'aur', 'and', 'the', 'to',
  'कॉल', 'काल', 'फोन', 'फ़ोन', 'करो', 'कर', 'करा', 'लगाओ', 'लाव', 'लावा', 'को', 'ला', 'मैसेज', 'मेसेज', 'भेजो', 'बोलो', 'सांग', 'सांगा',
  'पाठव', 'सर', 'जी', 'भाई', 'भैया', 'दादा', 'ताई', 'इमरजेंसी', 'इमर्जन्सी', 'कॉन्टैक्ट', 'कॉन्टॅक्ट', 'बनाओ', 'बनव', 'और', 'आणि', 'मुझे', 'मला',
  'ಕಾಲ್', 'ಫೋನ್', 'ಮಾಡು', 'ಮಾಡಿ', 'ಮೆಸೇಜ್', 'ಕಳಿಸು', 'ಸರ್', 'ಅಣ್ಣ', 'ಅಕ್ಕ', 'ಎಮರ್ಜೆನ್ಸಿ', 'ಕಾಂಟ್ಯಾಕ್ಟ್', 'ಮತ್ತು', 'ನನಗೆ']);

/** Up to 4 short search keys from what the rider said: "विशाल सरला फोन लाव" -> ["vis"]. */
export function nameKeys(text: string): string[] {
  const keys: string[] = [];
  for (const raw of (text || '').split(/[\s,.।?!]+/)) {
    let w = raw.trim();
    if (!w || NOT_A_NAME.has(w.toLowerCase())) continue;
    w = w.replace(/(ला|ना|ले|को|कडे|चा|ची|चे|ने)$/u, '');           // "विशालला" -> "विशाल"
    w = w.replace(/(ಅವರಿಗೆ|ರಿಗೆ|ನಿಗೆ|ಗೆ|ಕ್ಕೆ)$/u, '');                // "ರಾಹುಲ್ಗೆ" -> "ರಾಹುಲ್"
    if (!w || NOT_A_NAME.has(w.toLowerCase())) continue;            // "सरला" -> "सर" (sir): not a name either
    const latin = /[\u0900-\u097F\u0C80-\u0CFF]/.test(w) ? toLatin(w) : w.toLowerCase().replace(/[^a-z]/g, '');
    if (latin.length < 3 || NOT_A_NAME.has(latin)) continue;
    const k = latin.slice(0, 3);
    if (!keys.includes(k)) keys.push(k);
    if (keys.length >= 4) break;
  }
  return keys;
}

async function spokenContacts(text: string | undefined): Promise<Contact[]> {
  if (!text || contacts === null) return []; // never asked / not allowed: nothing to search
  const keys = nameKeys(text);
  if (!keys.length) return [];
  const lists = await Promise.all(keys.map((q) => DriveSafeNative.searchContacts({ query: q }).then((r) => r.contacts).catch(() => [])));
  return lists.flat();
}

async function withContacts(req: TurnRequest): Promise<TurnRequest> {
  const base = contacts ?? [];
  const extra = await spokenContacts(req.text);
  const seen = new Set<string>();
  const merged = [...extra, ...base].filter((c) => !seen.has(c.phone) && seen.add(c.phone)).slice(0, 200);
  return { ...req, platform: 'android', profile: merged.length ? { ...req.profile, contacts: merged } : req.profile };
}

/**
 * POST /api/v1/turn for the Android app. If the backend says this is a call or message and we have not asked for
 * contacts yet, ask now, then send the same sentence again with the rider's contacts.
 */
export async function brainWithContacts(req: TurnRequest): Promise<TurnResponse> {
  trace('turn ->', { text: req.text ?? req.event, pending: req.context?.pending?.ask ?? null, contacts: contacts?.length ?? 0 });
  const res = await postTurn(await withContacts(req));
  trace('turn <-', { intent: res.intent?.intent, action: res.action?.type ?? null, auto: res.action?.auto ?? null, expect: res.expect, reply: res.reply });
  const intent = res.intent?.intent;
  if ((intent === 'call' || intent === 'message') && contacts === null && !asked) {
    asked = true;
    await load();
    const loaded = contacts as Contact[] | null; // set by load() above
    if (loaded && loaded.length) return postTurn(await withContacts(req));
  }
  return res;
}

/** Contacts were allowed in setup (all permissions at the start): load them now, without asking again. */
export function contactsAllowed(granted: boolean): void {
  remember(granted);
  contacts = null;
  asked = !granted; // refused: don't ask again at the first call
  if (granted) void load();
}
