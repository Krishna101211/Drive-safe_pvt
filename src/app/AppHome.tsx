import { useEffect, useRef, useState, type ReactNode } from 'react';
import type { Snapshot } from '../core/driveController';
import type { Contact, SettingsChange, Ui, UiIcon } from '../core/types';
import type { Settings, UiLang } from '../data/settings';
import { DriveSafeNative, isNative, type HeadsetState } from '../native/DriveSafeNative';
import { micGranted, reopenAction, requestMic } from '../platform/android';
import {
  Back, Bike, Cab, Car, Check, Cross, Keyboard, Message, Mic, Phone, PhoneDown, Pin, Refresh, Search, Send, Warning,
} from '../ui/lineIcons';
import { Highlighted } from '../ui/parts';
import { useMic } from '../ui/useMic';
import { copy, LANG_NAME, LANGS } from './copy';
import { EmergencyPicker } from './AppSetup';
import { DEBUG } from './debug';
import { Avatar, CountdownRing, Sheet, useCountdown } from './glass';
import { Brand, Glow, MenuGlyph, OrionSphere, Sky, WithOrion, type GlowTone, type OrionMood } from './orion';
import { HelpScreen, RotatingExample } from './HelpScreen';
import { SideMenu } from './SideMenu';
import { useAppDrive, type WisprMode } from './useAppDrive';
import { useBackButton } from './useBack';
import { useIsland } from './useIsland';

type Props = {
  settings: Settings; onChange: (s: Settings) => void; onSetup: () => void;
  onToggleTheme: (from?: { x: number; y: number }) => void;
};
type Card = NonNullable<Ui['card']>;

/** The dock (design AN-02 / AN-04): plain glowing icons, no boxes. A tap says what the rider would say out loud. */
const DOCK: { key: 'route' | 'call' | 'message' | 'cab'; tone: GlowTone; icon: ReactNode; say: Record<UiLang, string> }[] = [
  { key: 'route', tone: 'sky', icon: <Pin size={30} stroke={2.1} />, say: { hi: 'मैप्स खोलो', en: 'Open maps', mr: 'मॅप्स उघड', kn: 'ಮ್ಯಾಪ್ಸ್ ತೆರೆ' } },
  { key: 'call', tone: 'violet', icon: <Phone size={30} stroke={2.1} />, say: { hi: 'कॉल करो', en: 'Make a call', mr: 'कॉल कर', kn: 'ಕಾಲ್ ಮಾಡು' } },
  { key: 'message', tone: 'indigo', icon: <Message size={30} stroke={2.1} />, say: { hi: 'मैसेज भेजो', en: 'Send a message', mr: 'मेसेज पाठव', kn: 'ಮೆಸೇಜ್ ಕಳಿಸು' } },
  { key: 'cab', tone: 'amber', icon: <Cab size={30} stroke={2.1} />, say: { hi: 'कैब बुक करो', en: 'Book a cab', mr: 'कॅब बुक कर', kn: 'ಕ್ಯಾಬ್ ಬುಕ್ ಮಾಡು' } },
];

/** The picture on the yes / no card: a little map for places (design AN-07), a glowing icon for the rest. */
function KindTile({ icon }: { icon: UiIcon }) {
  if (icon === 'maps' || icon === 'search' || icon === 'traffic') {
    return (
      <span className="o-thumb" aria-hidden="true">
        <svg width="60" height="60" viewBox="0 0 60 60"><path d="M0 38 L60 20 M16 0 L28 60" stroke="var(--map-road)" strokeWidth="5" />
          <path d="M8 52 C 20 42, 28 38, 38 28" stroke="var(--map-route)" strokeWidth="3" fill="none" strokeDasharray="4 4" /></svg>
        <span style={{ color: 'var(--map-route)' }}>{icon === 'search' ? <Search size={24} /> : <Pin size={24} />}</span>
      </span>
    );
  }
  const tone: GlowTone = icon === 'call' ? 'violet' : icon === 'ride' ? 'amber' : 'indigo';
  const glyph = icon === 'call' ? <Phone size={28} /> : icon === 'ride' ? <Cab size={30} /> : icon === 'telegram' ? <Send size={26} /> : <Message size={28} />;
  return <span className="o-thumb o-soft" aria-hidden="true" style={{ background: 'var(--soft)' }}><Glow tone={tone}>{glyph}</Glow></span>;
}

function orbMood(s: Snapshot): OrionMood {
  const unclear = !!s.ui && (s.ui.screen === 'unclear' || s.ui.screen === 'gave_up');
  if (!s.active && s.state === 'idle') return 'off';
  if (unclear && !s.partial) return 'unclear';
  if (s.state === 'speaking') return 'replying';
  if (s.state === 'processing' || s.state === 'executing' || s.state === 'activating') return 'thinking';
  return 'on';
}

/* ---------- full screens: incoming call (AN-09), SOS (AN-10), crash check (AN-11) ---------- */

export function IncomingCall({ card, known, lang, say }: { card: Card; known: boolean; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  return (
    <main className="scr g-enter" aria-live="assertive">
      <Sky />
      <header className="o-head o-head-split">
        <Brand />
        <span className="o-pill o-glass"><Phone size={18} /> {c.incoming}</span>
      </header>
      <div className="scr-body scr-center" style={{ gap: 20 }}>
        <div className={'o-caller' + (known ? '' : ' unknown')} aria-hidden="true">{known ? Array.from(card.title)[0]?.toUpperCase() : <Phone size={64} />}</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
          <span className="o-caller-name">{known ? card.title : c.unknownNote}</span>
          {card.subtitle && <span className="o-caller-sub">{card.subtitle}</span>}
        </div>
        <h1 className="o-big" style={{ marginTop: 6 }}>{c.pickUp}</h1>
      </div>
      <footer className="scr-foot">
        <div className="o-pair">
          <button type="button" className="o-btn o-btn-88 o-btn-call o-glass" onClick={() => say(card.no)}><PhoneDown size={24} stroke={2.6} /> {card.no}</button>
          <button type="button" className="o-btn o-btn-88 o-btn-call o-btn-main" onClick={() => say(card.yes)}><Phone size={24} stroke={2.6} /> {card.yes}</button>
        </div>
        <p className="o-hint" style={{ marginTop: 2 }}><Mic size={18} /> {c.callHint}</p>
      </footer>
    </main>
  );
}

export function SosCountdown({ card, seconds, people, lang, say }: { card: Card; seconds: number; people: Contact[]; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  const left = useCountdown(seconds, card.question);
  return (
    <main className="scr g-enter" aria-live="assertive">
      <Sky tone="sos" />
      <header className="o-head">
        {/* back = stop the SOS and go back to the home screen (same as "ना") */}
        <button type="button" className="o-round o-glass" onClick={() => say(card.no)} aria-label={`${c.back} · ${c.sosStopBtn}`}><Back /></button>
        <span style={{ flex: 1, display: 'flex', justifyContent: 'center' }}><span className="o-sos-pill">SOS</span></span>
        <span className="o-spacer" />
      </header>
      <div className="scr-body scr-center" style={{ gap: 22 }}>
        <CountdownRing left={left} total={seconds} tone="red" size={160} />
        <div>
          <h1 className="o-big">{c.sosCalling}</h1>
          <p className="o-line">{c.sosStop}</p>
        </div>
        <div className="o-sos-box o-glass">
          {people.length === 0 && <p>{c.sosNoOne}</p>}
          {people.map((p, n) => (
            <div key={p.phone} className="o-person o-soft">
              <Avatar name={p.name} size={40} i={n} />
              <b>{p.name}</b>
              <small>{n === 0 ? c.smsCall : c.smsThenCall}</small>
            </div>
          ))}
          {people.length > 0 && <p><Send size={18} /> {c.sosFoot}</p>}
        </div>
      </div>
      <footer className="scr-foot">
        <div className="o-pair">
          <button type="button" className="o-btn o-btn-72 o-glass" onClick={() => say(card.no)}><Cross size={24} /> {c.sosStopBtn}</button>
          <button type="button" className="o-btn o-btn-72 o-btn-red" onClick={() => say(card.yes)}>{c.sosSendBtn}</button>
        </div>
      </footer>
    </main>
  );
}

export function CrashCheck({ card, seconds, lang, say }: { card: Card; seconds: number; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  const left = useCountdown(seconds, card.question);
  return (
    <main className="scr g-enter" aria-live="assertive">
      <Sky tone="crash" />
      <header className="o-head" style={{ gap: 12 }}>
        {/* back = "I'm okay": the countdown stops and the home screen comes back */}
        <button type="button" className="o-round o-glass" onClick={() => say(card.yes)} aria-label={`${c.back} · ${c.imOk}`}><Back /></button>
        <div className="o-crash-banner"><Warning size={20} /> {c.crashBanner}</div>
      </header>
      <div className="scr-body scr-center" style={{ gap: 24 }}>
        <h1 className="o-big" style={{ fontSize: 'clamp(26px, 8vw, 30px)', lineHeight: 1.3 }}>{c.crashTitle}</h1>
        <CountdownRing left={left} total={seconds} tone="amber" size={170} />
        <p className="o-line" style={{ fontSize: 17, lineHeight: 1.5 }}>{c.crashLine}</p>
      </div>
      <footer className="scr-foot">
        <button type="button" className="o-btn o-btn-72 o-btn-main" onClick={() => say(card.yes)}><Check size={24} stroke={2.6} /> {c.imOk}</button>
        <button type="button" className="o-btn o-btn-72 o-btn-red" onClick={() => say(card.no)}><Warning size={24} /> {c.needHelp}</button>
        <p className="o-hint" style={{ marginTop: 4, fontSize: 15 }}><Mic size={18} /> {c.crashSay}</p>
      </footer>
    </main>
  );
}

/* ---------- SOS people (from the ☰ menu): add / remove up to three, national numbers, setup again ---------- */

/**
 * The emergency people screen (same look as the ☰ menu, same picker as setup step 6): search the phone's contacts by
 * typing or by voice, add up to three, tap one to remove it. The phone keeps its own copy for an SOS with no server.
 */
export function SosPeople({ settings, onChange, onBack, onSetup }: {
  settings: Settings; onChange: (s: Settings) => void; onBack: () => void; onSetup: () => void;
}) {
  const c = copy(settings.lang);
  return (
    <section className="o-menu" role="dialog" aria-label={c.contacts}>
      <Sky />
      <header className="o-menu-head">
        <button type="button" className="o-round o-glass" onClick={onBack} aria-label={c.backToMenu}><Back size={22} /></button>
        <div style={{ flex: 1, minWidth: 0 }}>
          <h2 style={{ margin: 0, fontSize: 26, lineHeight: 1.15 }}>{c.sosTitle}</h2>
        </div>
      </header>
      <p className="o-line" style={{ marginTop: 4 }}>{c.sosLine}</p>
      <EmergencyPicker lang={settings.lang} chosen={settings.emergencyContacts ?? []}
        onChange={(list) => onChange({ ...settings, emergencyContacts: list })} />
      <span className="o-menu-gap" />
      <div className="o-pair o-pair-wide" style={{ flex: 'none', marginTop: 16 }}>
        <button type="button" className="o-btn o-glass" onClick={onSetup}><Glow tone="green"><Refresh size={20} /></Glow> {c.setupAgain}</button>
        <button type="button" className="o-btn o-btn-main" onClick={onBack}><Check size={22} stroke={2.6} /> {c.done}</button>
      </div>
    </section>
  );
}

/**
 * The home screen (design AN-02 OFF, AN-04 listening, AN-07 yes / no, AN-09–AN-11 safety). Every word on the cards
 * comes from the backend's `ui` object of each turn; only the short labels are local (copy.ts).
 */
export default function AppHome({ settings, onChange, onSetup, onToggleTheme }: Props) {
  const emergency = settings.emergencyContacts ?? [];
  // always the latest settings: a voice change and an emergency contact can arrive in the same moment
  const latest = useRef(settings);
  latest.current = settings;
  const setEmergency = (list: Contact[]) => onChange({ ...latest.current, emergencyContacts: list });
  // "मराठीत बोल", "मैं कार चला रहा हूँ", "dark mode", "Wispr चालू करो": saved like a tap in the menu
  const fromVoice = (ch: SettingsChange) => onChange({ ...latest.current, ...ch });
  const { ctrl, snap, server, serverChecked, applyProviders, headset, noisy, wisprText, wisprMode } =
    useAppDrive(settings, setEmergency, fromVoice);
  useIsland(ctrl, snap, applyProviders, settings.lang, { on: wisprMode === 'keyboard', submit: (t) => wisprText.submit(t) },
    settings.theme === 'dark');
  useMic(snap.active && wisprMode !== 'keyboard');
  const [wisprWaiting, setWisprWaiting] = useState(false);
  useEffect(() => wisprText.onWaiting(setWisprWaiting), [wisprText]);

  const start = async () => {
    // the mic permission is asked when the rider first switches ON, if setup was skipped
    if (!(await micGranted()) && !(await requestMic())) return;
    void ctrl.start();
  };
  const stop = () => {
    ctrl.stop();
    void DriveSafeNative.sosCancel().catch(() => undefined); // switching OFF by hand also stops an SOS countdown
  };
  const exit = () => {
    stop();
    if (isNative()) void DriveSafeNative.exitApp().catch(() => undefined);
    else window.close();
  };
  return (
    <HomeView settings={settings} snap={snap} offline={serverChecked && !server} headset={headset} noisy={noisy}
      onStart={() => void start()} onStop={stop} onSay={(t) => void ctrl.answer(t)} onToggleTheme={onToggleTheme}
      onChange={onChange} onExit={exit} onBluetooth={() => void DriveSafeNative.openBluetoothSettings().catch(() => undefined)}
      wispr={{ mode: wisprMode, waiting: wisprWaiting, submit: (t) => wisprText.submit(t) }}
      onRemoveEmergency={(p) => setEmergency(emergency.filter((e) => e.phone !== p.phone))} onSetup={onSetup}
      onCrashTest={() => void DriveSafeNative.crashTest()} />
  );
}

/** The Wispr box (design AN-05): Wispr Flow (its keyboard) types the rider's words here; a short pause or Enter sends them. */
function WisprBox({ lang, waiting, onSubmit }: { lang: UiLang; waiting: boolean; onSubmit: (text: string) => void }) {
  const c = copy(lang);
  const [text, setText] = useState('');
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const send = (t: string) => {
    if (timer.current) clearTimeout(timer.current);
    if (!t.trim()) return;
    onSubmit(t);
    setText('');
  };
  useEffect(() => () => { if (timer.current) clearTimeout(timer.current); }, []);
  return (
    <section className="o-wispr o-glass dimmable" aria-label="Wispr Flow">
      <span className="o-wispr-title"><Keyboard size={20} stroke={2} /> Wispr Flow</span>
      <div className="o-wispr-row o-soft">
        <textarea value={text} rows={1} autoFocus placeholder={c.wisprBox} aria-label={c.wisprBox} lang={lang}
          onChange={(e) => {
            const t = e.target.value;
            setText(t);
            if (timer.current) clearTimeout(timer.current);
            // Wispr Flow types a whole sentence at once: 1.5 s without new words = the rider has finished
            timer.current = setTimeout(() => send(t), 1500);
          }}
          onKeyDown={(e) => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); send(text); } }} />
        <button type="button" className="o-send" disabled={!text.trim()} onClick={() => send(text)} aria-label={c.wisprSend}>
          <Send size={20} />
        </button>
      </div>
      <small>{waiting ? c.wisprHelp : c.wisprWait}</small>
    </section>
  );
}

/** "Before you start" (design AN-03): every time DriveSafe is switched ON the rider picks the language and bike / car. */
function StartSheet({ settings, onChange, onStart, onClose }: {
  settings: Settings; onChange: (s: Settings) => void; onStart: () => void; onClose: () => void;
}) {
  const c = copy(settings.lang);
  return (
    <Sheet label={c.startTitle} onClose={onClose} closeLabel={c.close} className="tall" grab={false}>
      <div className="o-sheet-top" style={{ paddingRight: 56 }}>
        <div>
          <h2>{c.startTitle}</h2>
          <p>{c.startLine}</p>
        </div>
      </div>
      <div className="o-group">
        <b className="o-group-label">{c.language}</b>
        <div className="o-chips" role="radiogroup" aria-label={c.language}>
          {LANGS.map((l) => (
            <button key={l} type="button" role="radio" aria-checked={settings.lang === l} lang={l}
              onClick={() => onChange({ ...settings, lang: l })}>{LANG_NAME[l]}</button>
          ))}
        </div>
      </div>
      <div className="o-group">
        <b className="o-group-label">{c.vehicle}</b>
        <div className="o-chips" role="radiogroup" aria-label={c.vehicle}>
          <button type="button" role="radio" aria-checked={settings.vehicle === 'bike'} onClick={() => onChange({ ...settings, vehicle: 'bike' })}>
            <Bike size={18} /> {c.bike}
          </button>
          <button type="button" role="radio" aria-checked={settings.vehicle === 'car'} onClick={() => onChange({ ...settings, vehicle: 'car' })}>
            <Car size={18} /> {c.car}
          </button>
        </div>
      </div>
      <button type="button" className="o-btn o-btn-main" onClick={onStart}><Check size={24} stroke={2.6} /> {c.turnOn}</button>
    </Sheet>
  );
}

type ViewProps = {
  settings: Settings; snap: Snapshot; offline: boolean; headset: HeadsetState | null; noisy: boolean;
  /** the ON switch: first the "before you start" sheet (language + bike / car), then onStart */
  onStart: () => void; onStop: () => void;
  onSay: (text: string) => void; onToggleTheme: (from?: { x: number; y: number }) => void;
  onChange: (s: Settings) => void; onExit: () => void; onBluetooth: () => void;
  wispr?: { mode: WisprMode; waiting: boolean; submit: (text: string) => void };
  onRemoveEmergency: (p: Contact) => void; onSetup: () => void; onCrashTest?: () => void;
  /** open at first (the gallery and tests): the ☰ menu, the SOS people or "before you start" */
  openPanel?: 'menu' | 'safety' | 'start' | 'help' | null;
};

/**
 * What the home screen shows for a conversation snapshot (design AN-02 OFF, AN-04 listening, AN-05 Wispr box,
 * AN-07 yes / no). No microphone or server in here: easy to test. Every word on the cards comes from the backend's
 * `ui` object of each turn; only the short labels are local (copy.ts).
 */
export function HomeView({
  settings, snap, offline, headset, noisy, onStart, onStop, onSay, onToggleTheme, onChange, onExit, onBluetooth, wispr,
  onSetup, onCrashTest, openPanel = null,
}: ViewProps) {
  const c = copy(settings.lang);
  const emergency = settings.emergencyContacts ?? [];
  /** what is open over the home screen: the ☰ menu, the SOS people (from the menu), or "before you start" */
  const [panel, setPanel] = useState<'menu' | 'safety' | 'start' | 'help' | null>(openPanel);
  const wisprMode = wispr?.mode ?? 'off';
  useBackButton(() => {
    if (panel === 'safety' || panel === 'help') { setPanel('menu'); return true; } // back from a sub-screen = the menu again
    if (panel) { setPanel(null); return true; }
    // back on the crash check = "I'm okay" (its ना means "send help"); on any other yes / no card = ना
    if (card) { say(snap.pending === 'crash_check' ? card.yes : card.no); return true; }
    if (handoff && handoffKey !== closedHandoff) { setClosedHandoff(handoffKey); return true; }
    return false;
  });
  const say = onSay;
  const onToggle = () => {
    if (snap.active) onStop();
    else setPanel('start');
  };

  const ui = snap.ui;
  const mood = orbMood(snap);
  const words = snap.partial || snap.heard;
  const card = snap.active && ui?.screen === 'confirm' && ui.card ? ui.card : null;
  const handoff = ui?.screen === 'handoff' && ui.handoff && snap.action ? ui.handoff : null;
  // a closed hand-off sheet stays closed until the next hand-off
  const handoffKey = handoff ? `${handoff.title}|${snap.action?.label ?? ''}|${snap.heard}` : '';
  const [closedHandoff, setClosedHandoff] = useState('');
  const unclear = snap.active && !!ui && (ui.screen === 'unclear' || ui.screen === 'gave_up');

  // "too noisy" only when the road really drowned the voice, and only for a few seconds (not after every sentence)
  const loud = snap.active && (snap.noise === 'loud' || noisy);
  const [noiseShown, setNoiseShown] = useState(loud);
  useEffect(() => {
    if (!loud) return;
    setNoiseShown(true);
    const t = setTimeout(() => setNoiseShown(false), 4000);
    return () => clearTimeout(t);
  }, [loud, snap.heard]);

  // a yes / no card (or a full-screen question) needs the whole screen: close the keyboard the Wispr box opened
  const asking = !!card;
  useEffect(() => {
    if (asking && document.activeElement instanceof HTMLElement) document.activeElement.blur();
  }, [asking]);

  // the safety questions take the whole screen: they must be impossible to miss
  if (card && snap.pending === 'incoming_call') return <IncomingCall card={card} known={!!ui?.highlight} lang={settings.lang} say={say} />;
  if (card && snap.pending === 'sos') {
    return <SosCountdown card={card} seconds={ui?.countdown ?? 8} people={emergency} lang={settings.lang} say={say} />;
  }
  if (card && snap.pending === 'crash_check') return <CrashCheck card={card} seconds={ui?.countdown ?? 20} lang={settings.lang} say={say} />;

  const listening = c.listening.replace('…', '');
  const status = snap.partial ? listening : mood === 'thinking' ? ui?.status ?? '…' : ui?.status ?? listening;
  const noiseOn = snap.active && noiseShown;
  const keyboard = snap.active && wisprMode === 'keyboard' && !!wispr;
  const showHandoff = !!(handoff && snap.action && handoffKey !== closedHandoff);
  const dimmed = !!card || showHandoff || panel === 'start';
  const sphere = !snap.active ? 'min(52vw, 26dvh, 210px)' : keyboard ? 'min(40vw, 19dvh, 160px)' : 'min(54vw, 27dvh, 220px)';
  const tapDock = (text: string) => (snap.active ? say(text) : setPanel('start'));

  const theSwitch = (
    <button type="button" role="switch" aria-checked={snap.active} className="o-switch o-glass" onClick={onToggle}
      aria-label={snap.active ? c.switchOff : c.switchOn}>
      <span className="o-track"><span className="o-knob" /></span>
      <span className="o-switch-label">{snap.active ? c.isOn : c.turnOn}</span>
    </button>
  );

  return (
    <main className={'scr' + (dimmed ? ' dimmed' : '')}>
      <Sky constellation={snap.active ? undefined : 'home'} />
      <header className="o-head dimmable">
        <button type="button" className="o-menu-btn" onClick={() => setPanel('menu')} aria-label={c.menu} aria-expanded={panel === 'menu'}>
          <MenuGlyph />
        </button>
        <Brand />
      </header>

      {noiseOn && <div className="o-banner dimmable" role="status"><Mic size={18} /> {headset?.active ? c.noisyHeadset : c.noisy}</div>}
      {offline && <div className="o-banner o-banner-red dimmable" role="status"><Warning size={18} /> {c.offline}</div>}

      <section className="o-stage dimmable" aria-live="polite">
        <OrionSphere size={sphere} mood={mood} />
        {!snap.active ? (
          <>
            <div className="o-rest">
              <b>{c.resting}</b>
              <span>{c.offHint}</span>
            </div>
            {theSwitch}
          </>
        ) : (
          <>
            <p className="o-status">{status}</p>
            {words ? (
              <p className={'o-words' + (unclear ? ' unclear' : '')} key={words}>
                “{unclear ? words : <Highlighted text={words} word={snap.partial ? null : ui?.highlight ?? null} />}”
              </p>
            ) : (
              // "Orion" first: tell the rider how to talk, until DriveSafe is asking something itself
              wisprMode !== 'keyboard' && !snap.pending && mood === 'on' && (
                <>
                  <p className="o-say">{snap.awake ? c.orionAwake : <WithOrion text={c.orionHint} />}</p>
                  {!snap.awake && <RotatingExample lang={settings.lang} onOpen={() => setPanel('help')} />}
                </>
              )
            )}
          </>
        )}
        {snap.notice && <p className="o-notice">{snap.notice}</p>}
      </section>

      {keyboard && wispr && <WisprBox lang={settings.lang} waiting={wispr.waiting} onSubmit={wispr.submit} />}

      {snap.active && <div className="o-switch-row dimmable">{theSwitch}</div>}

      {unclear && (ui?.try_saying ?? []).length > 0 ? (
        <section className="o-try o-glass dimmable" aria-label={c.trySaying}>
          <b>{c.trySaying}</b>
          <div className="o-try-chips">
            {(ui?.try_saying ?? []).map((t) => <button key={t} type="button" className="o-soft" onClick={() => say(t)}>“{t}”</button>)}
          </div>
        </section>
      ) : (
        <nav className="o-dock dimmable" aria-label={c.shortcuts}>
          {DOCK.map((d) => (
            <button key={d.key} type="button" onClick={() => tapDock(d.say[settings.lang])}>
              <Glow tone={d.tone}>{d.icon}</Glow>
              {c[d.key]}
            </button>
          ))}
        </nav>
      )}

      {DEBUG && snap.active && onCrashTest && (
        <div className="o-switch-row dimmable"><button type="button" className="o-pill o-glass" onClick={onCrashTest}>Crash check test</button></div>
      )}

      {card && (
        // closing the card (swipe down, tap outside) = ना: nothing happens without the rider's हाँ
        <Sheet label={card.question} onClose={() => say(card.no)} closeLabel={card.no} close={false} fade>
          <div className="o-place o-soft">
            <KindTile icon={card.icon} />
            <span>
              <b>{card.title}</b>
              {card.subtitle && <small>{card.subtitle}</small>}
            </span>
          </div>
          <h1 className="o-question">{card.question}</h1>
          <p className="o-hint"><Mic size={20} /> {c.sayYesNoOrion}</p>
          <div className="o-pair">
            <button type="button" className="o-btn o-btn-88 o-glass" onClick={() => say(card.no)}><Cross size={24} stroke={2.6} /> {card.no}</button>
            <button type="button" className="o-btn o-btn-88 o-btn-main" onClick={() => say(card.yes)}><Check size={24} stroke={2.6} /> {card.yes}</button>
          </div>
        </Sheet>
      )}

      {showHandoff && handoff && (
        <Sheet label={handoff.title} onClose={() => setClosedHandoff(handoffKey)} closeLabel={c.close} role="status" className="o-sheet-center">
          <span className="o-done-tick"><Check size={42} stroke={3} /></span>
          <h1 className="o-question">{handoff.title}</h1>
          {handoff.subtitle && <p>{handoff.subtitle}</p>}
          <button type="button" className="o-btn o-btn-main" onClick={() => reopenAction(snap.action!)}>
            <KindGlyph icon={handoff.icon} /> {handoff.button || c.openAgain}
          </button>
          {handoff.hint && <p>{handoff.hint}</p>}
        </Sheet>
      )}

      {panel === 'start' && (
        <StartSheet settings={settings} onChange={onChange} onClose={() => setPanel(null)}
          onStart={() => { setPanel(null); onStart(); }} />
      )}

      {panel === 'menu' && (
        <SideMenu settings={settings} headset={headset} wisprMode={wisprMode} emergencyCount={emergency.length}
          onChange={onChange} onToggleTheme={onToggleTheme} onClose={() => setPanel(null)}
          onSos={() => { setPanel(null); say('emergency'); }}
          onContacts={() => setPanel('safety')} onBluetooth={onBluetooth} onHelp={() => setPanel('help')}
          onSetup={() => { setPanel(null); onSetup(); }} onExit={onExit} />
      )}

      {panel === 'help' && <HelpScreen lang={settings.lang} onBack={() => setPanel('menu')} />}

      {panel === 'safety' && (
        <SosPeople settings={settings} onChange={onChange} onBack={() => setPanel('menu')}
          onSetup={() => { setPanel(null); onSetup(); }} />
      )}
    </main>
  );
}

function KindGlyph({ icon }: { icon: UiIcon }) {
  if (icon === 'call') return <Phone size={24} />;
  if (icon === 'ride') return <Cab size={24} />;
  if (icon === 'telegram') return <Send size={22} />;
  if (icon === 'delivery') return <Message size={22} />;
  return <Pin size={24} />;
}
