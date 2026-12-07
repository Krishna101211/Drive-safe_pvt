import { useEffect, useRef } from 'react';
import type { DriveController, Snapshot } from '../core/driveController';
import { DriveSafeNative, type IslandMode } from '../native/DriveSafeNative';
import { reopenAction } from '../platform/android';
import type { UiLang } from '../data/settings';
import { copy } from './copy';

/** The island's own few words, in the rider's language (everything else comes from the backend). */
const ISLAND: Record<UiLang, { listening: string; yes: string; no: string }> = {
  hi: { listening: 'सुन रहा हूँ', yes: 'हाँ', no: 'ना' },
  mr: { listening: 'ऐकतोय', yes: 'हो', no: 'नाही' },
  en: { listening: 'Listening', yes: 'Yes', no: 'No' },
  kn: { listening: 'ಕೇಳ್ತಿದ್ದೀನಿ', yes: 'ಹೌದು', no: 'ಬೇಡ' },
};

/** What the floating island shows. All words come from the backend's `ui` (or the live transcript). */
export function islandView(s: Snapshot, lang: UiLang = 'hi'): { mode: IslandMode; title: string; text: string } {
  const ui = s.ui;
  if (ui?.screen === 'confirm' && ui.card) return { mode: 'confirm', title: ui.card.hint, text: ui.card.question };
  if (ui?.screen === 'handoff' && ui.handoff) return { mode: 'done', title: ui.status, text: ui.handoff.title };
  if (ui && (ui.screen === 'unclear' || ui.screen === 'gave_up')) return { mode: 'error', title: ui.status, text: s.heard };
  if (s.state === 'speaking' && s.reply) return { mode: 'speaking', title: 'DriveSafe', text: s.reply };
  if (s.partial) return { mode: 'listening', title: (ISLAND[lang] ?? ISLAND.hi).listening, text: s.partial };
  return { mode: 'idle', title: 'DriveSafe ON', text: '' };
}

/**
 * The floating "top island" (design 02): while DriveSafe is ON a foreground service keeps the mic usable;
 * when the rider leaves the app the island shows over Maps / the dialer and can take हाँ / ना.
 * Switching OFF removes it.
 */
/** One tap = one answer: a second हाँ / ना within 1.5 s is dropped, so a call or SMS can never run twice. */
let lastAnswerAt = 0;
function once(): boolean {
  const now = Date.now();
  if (now - lastAnswerAt < 1500) return false;
  lastAnswerAt = now;
  return true;
}

export function useIsland(ctrl: DriveController, snap: Snapshot, onBackground: (bg: boolean) => void, lang: UiLang = 'hi',
  wispr: { on: boolean; submit: (text: string) => void } = { on: false, submit: () => undefined }, dark = false) {
  const bg = useRef(false);
  const last = useRef('');
  const words = ISLAND[lang] ?? ISLAND.hi;
  const wordsRef = useRef(words);
  wordsRef.current = words;
  const submitRef = useRef(wispr.submit);
  submitRef.current = wispr.submit;

  // Wispr mode: the island gets a text box the Wispr Flow keyboard types into while DriveSafe is in the background
  useEffect(() => {
    const c = copy(lang);
    void DriveSafeNative.islandWispr({ enabled: wispr.on && snap.active, hint: c.wisprBox, send: c.wisprSend, help: c.wisprIslandHelp })
      .catch(() => undefined);
  }, [wispr.on, snap.active, lang]);
  // the floating card follows the app's theme (no white flash over Maps at night)
  useEffect(() => { void DriveSafeNative.islandTheme({ dark }).catch(() => undefined); }, [dark]);
  useEffect(() => {
    const sub = DriveSafeNative.addListener('islandText', (e) => submitRef.current(e.text));
    return () => { void sub.then((h) => h.remove()).catch(() => undefined); };
  }, []);

  useEffect(() => {
    if (snap.active) void DriveSafeNative.islandStart().catch(() => undefined);
    else void DriveSafeNative.islandStop().catch(() => undefined);
  }, [snap.active]);

  useEffect(() => {
    const show = (b: boolean) => {
      bg.current = b;
      onBackground(b);
      void DriveSafeNative.islandVisible({ visible: b && ctrl.getSnapshot().active }).catch(() => undefined);
    };
    const subs = [
      DriveSafeNative.addListener('appPause', () => show(true)),
      DriveSafeNative.addListener('appResume', () => show(false)),
      DriveSafeNative.addListener('islandTap', () => ctrl.manualWake()),
      // tap on the island right after a call / message / route: open the dialer / SMS app / Maps again
      DriveSafeNative.addListener('islandAction', () => { const a = ctrl.getSnapshot().action; if (a) reopenAction(a); }),
      DriveSafeNative.addListener('islandYes', () => { if (once()) void ctrl.answer(ctrl.getSnapshot().ui?.card?.yes ?? wordsRef.current.yes); }),
      DriveSafeNative.addListener('islandNo', () => { if (once()) void ctrl.answer(ctrl.getSnapshot().ui?.card?.no ?? wordsRef.current.no); }),
    ];
    return () => { subs.forEach((p) => void p.then((h) => h.remove())); };
  }, [ctrl, onBackground]);

  // keep the island's words in step with the conversation
  useEffect(() => {
    if (!bg.current || !snap.active) return;
    const v = islandView(snap, lang);
    const key = JSON.stringify(v);
    if (key === last.current) return;
    last.current = key;
    void DriveSafeNative.islandUpdate({ ...v, yes: snap.ui?.card?.yes ?? words.yes, no: snap.ui?.card?.no ?? words.no }).catch(() => undefined);
  }, [snap, lang]); // eslint-disable-line react-hooks/exhaustive-deps
}
