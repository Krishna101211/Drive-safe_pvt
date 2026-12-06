import { useRef, useState, type ReactNode } from 'react';
import type { Snapshot } from '../core/driveController';
import type { Contact, Ui, UiIcon } from '../core/types';
import type { Settings, UiLang } from '../data/settings';
import { DriveSafeNative, type HeadsetState } from '../native/DriveSafeNative';
import { micGranted, reopenAction, requestMic } from '../platform/android';
import {
  Cab, Check, Cross, Headset, Message, Mic, Moon, Phone, PhoneDown, Pin, Search, Send, Settings as Gear, Sun, Warning,
} from '../ui/lineIcons';
import { Highlighted } from '../ui/parts';
import { useMic } from '../ui/useMic';
import { copy } from './copy';
import { DEBUG } from './debug';
import { dialEmergency, EMERGENCY_NUMBERS } from './emergencyNumbers';
import { Avatar, CountdownRing, GlassOrb, Sheet, useCountdown, type OrbMood } from './glass';
import { useAppDrive } from './useAppDrive';
import { useBackButton } from './useBack';
import { useIsland } from './useIsland';

type Props = {
  settings: Settings; onChange: (s: Settings) => void; onSetup: () => void;
  onToggleTheme: (from?: { x: number; y: number }) => void;
};
type Card = NonNullable<Ui['card']>;

/** The dock (design A08/A09). A tap says the same thing out loud would, through the backend. */
const DOCK: { key: 'route' | 'call' | 'message' | 'cab'; tone: string; icon: ReactNode; say: Record<UiLang, string> }[] = [
  { key: 'route', tone: 'indigo', icon: <Pin size={22} />, say: { hi: 'मैप्स खोलो', en: 'Open maps', mr: 'मॅप्स उघड' } },
  { key: 'call', tone: 'green', icon: <Phone size={21} />, say: { hi: 'कॉल करो', en: 'Make a call', mr: 'कॉल कर' } },
  { key: 'message', tone: 'amber', icon: <Message size={21} />, say: { hi: 'मैसेज भेजो', en: 'Send a message', mr: 'मेसेज पाठव' } },
  { key: 'cab', tone: 'slate', icon: <Cab size={22} />, say: { hi: 'कैब बुक करो', en: 'Book a cab', mr: 'कॅब बुक कर' } },
];

/** The icon tile on the yes / no card, one colour per kind of action. */
function KindTile({ icon }: { icon: UiIcon }) {
  if (icon === 'maps' || icon === 'search' || icon === 'traffic') {
    return <span className="g-thumb g-thumb-maps">{icon === 'search' ? <Search size={28} /> : <Pin size={30} />}</span>;
  }
  const tone = icon === 'call' ? 'green' : icon === 'ride' ? 'slate' : 'amber';
  const glyph = icon === 'call' ? <Phone size={28} /> : icon === 'ride' ? <Cab size={30} /> : icon === 'telegram' ? <Send size={26} /> : <Message size={28} />;
  return <span className={`g-thumb g-tile-${tone}`}>{glyph}</span>;
}

function orbMood(s: Snapshot): OrbMood {
  const unclear = !!s.ui && (s.ui.screen === 'unclear' || s.ui.screen === 'gave_up');
  if (!s.active && s.state === 'idle') return 'off';
  if (unclear && !s.partial) return 'unclear';
  if (s.state === 'speaking') return 'replying';
  if (s.state === 'processing' || s.state === 'executing' || s.state === 'activating') return 'thinking';
  return 'on';
}

/* ---------- full screens: incoming call (A12), SOS (A13), crash check (A14) ---------- */

export function IncomingCall({ card, known, lang, say }: { card: Card; known: boolean; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  return (
    <main className="scr g-enter" aria-live="assertive">
      <header className="g-head">
        <span className="g-logo">DriveSafe</span>
        <span className="g-status-pill"><Phone size={18} /> {c.incoming}</span>
      </header>
      <div className="scr-body scr-center">
        <div className={'g-caller' + (known ? '' : ' unknown')} aria-hidden="true">{known ? Array.from(card.title)[0]?.toUpperCase() : <Phone size={64} />}</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
          <span className="g-caller-name">{known ? card.title : c.unknownNote}</span>
          {card.subtitle && <span className="g-caller-sub">{card.subtitle}</span>}
        </div>
        <h1 className="g-big" style={{ fontSize: 'clamp(28px, 9vw, 34px)' }}>{c.pickUp}</h1>
      </div>
      <footer className="scr-foot">
        <div className="g-pair">
          <button type="button" className="g-btn g-btn-tall glass" onClick={() => say(card.no)}><PhoneDown size={26} /> {c.decline}</button>
          <button type="button" className="g-btn g-btn-tall g-btn-main" onClick={() => say(card.yes)}><Phone size={26} /> {c.answer}</button>
        </div>
        <p className="g-hint"><Mic size={18} /> {c.callHint}</p>
      </footer>
    </main>
  );
}

export function SosCountdown({ card, seconds, people, lang, say }: { card: Card; seconds: number; people: Contact[]; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  const left = useCountdown(seconds, card.question);
  return (
    <main className="scr scr-full scr-sos g-enter" aria-live="assertive">
      <header className="g-head" style={{ justifyContent: 'center' }}><span className="g-sos-head">SOS</span></header>
      <div className="scr-body scr-center">
        <CountdownRing left={left} total={seconds} tone="red" size={150} />
        <div>
          <h1 className="g-big">{c.sosCalling}</h1>
          <p className="g-line">{c.sosStop}</p>
        </div>
        <div className="g-sos-box glass">
          {people.length === 0 && <p>{c.sosNoOne}</p>}
          {people.map((p, n) => (
            <div key={p.phone} className="g-person-row glass-row">
              <Avatar name={p.name} size={40} i={n} />
              <span>{p.name}</span>
              <small>{n === 0 ? c.smsCall : c.smsThenCall}</small>
            </div>
          ))}
          {people.length > 0 && <p><Send size={18} /> {c.sosFoot}</p>}
        </div>
      </div>
      <footer className="scr-foot">
        <div className="g-pair">
          <button type="button" className="g-btn g-btn-mid glass" onClick={() => say(card.no)}><Cross size={24} /> {c.sosStopBtn}</button>
          <button type="button" className="g-btn g-btn-mid g-btn-red" onClick={() => say(card.yes)}>{c.sosSendBtn}</button>
        </div>
      </footer>
    </main>
  );
}

export function CrashCheck({ card, seconds, lang, say }: { card: Card; seconds: number; lang: UiLang; say: (t: string) => void }) {
  const c = copy(lang);
  const left = useCountdown(seconds, card.question);
  return (
    <main className="scr scr-full scr-crash g-enter" aria-live="assertive">
      <div className="g-banner" style={{ marginTop: 0 }}><Warning size={22} /> {c.crashBanner}</div>
      <div className="scr-body scr-center">
        <h1 className="g-big" style={{ fontSize: 'clamp(30px, 9vw, 36px)' }}>{c.crashTitle}</h1>
        <CountdownRing left={left} total={seconds} tone="amber" size={170} />
        <p className="g-line">{c.crashLine}</p>
      </div>
      <footer className="scr-foot">
        <button type="button" className="g-btn g-btn-mid g-btn-main" onClick={() => say(card.yes)}><Check size={26} stroke={2.8} /> {c.imOk}</button>
        <button type="button" className="g-btn g-btn-mid g-btn-red" onClick={() => say(card.no)}><Warning size={24} /> {c.needHelp}</button>
        <p className="g-hint"><Mic size={18} /> {c.crashSay}</p>
      </footer>
    </main>
  );
}

/* ---------- the safety sheet (new screen, same style): SOS people, national numbers, setup again ---------- */

export function SafetySheet({ lang, people, onRemove, onSetup, onClose }: {
  lang: UiLang; people: Contact[]; onRemove: (p: Contact) => void; onSetup: () => void; onClose: () => void;
}) {
  const c = copy(lang);
  return (
    <Sheet label={c.safety} onClose={onClose} closeLabel={c.close}>
        <div style={{ paddingRight: 56 }}>
          <h2>{c.safety}</h2>
          <p className="g-line" style={{ marginTop: 2, fontSize: 16 }}>{c.safetyLine}</p>
        </div>
        <div className="g-people" aria-label={c.sosPeople}>
          {people.length === 0 && <p className="g-note" style={{ margin: 0 }}>{c.addBySaying}</p>}
          {people.map((p, n) => (
            <div key={p.phone} className="g-person-row glass-row">
              <Avatar name={p.name} size={40} i={n} />
              <span>{p.name}</span>
              <button type="button" onClick={() => onRemove(p)} aria-label={`${c.remove} ${p.name}`}><Cross size={20} /></button>
            </div>
          ))}
        </div>
        <div>
          <p className="g-label" style={{ marginTop: 0 }}>{c.oneTap}</p>
          <div className="g-numbers">
            {EMERGENCY_NUMBERS.map((n) => (
              <button key={n.number} type="button" className="g-number" onClick={() => dialEmergency(n.number)} aria-label={`${n.number} ${n.en}`}>
                <b>{n.number}</b><span>{lang === 'en' ? n.en : n.label}</span>
              </button>
            ))}
          </div>
        </div>
        <button type="button" className="g-btn glass" onClick={onSetup}><Gear size={22} /> {c.setupAgain}</button>
    </Sheet>
  );
}

/**
 * The home screen (design A08 OFF, A09 listening, A10 yes / no, A12–A14 safety). Every word on the cards comes from
 * the backend's `ui` object of each turn; only the short labels are local (copy.ts).
 */
export default function AppHome({ settings, onChange, onSetup, onToggleTheme }: Props) {
  const emergency = settings.emergencyContacts ?? [];
  const setEmergency = (list: Contact[]) => onChange({ ...settings, emergencyContacts: list });
  const { ctrl, snap, server, serverChecked, applyProviders, headset, noisy } = useAppDrive(settings, setEmergency);
  useIsland(ctrl, snap, applyProviders);
  useMic(snap.active);

  const toggle = async () => {
    if (snap.active) {
      ctrl.stop();
      void DriveSafeNative.sosCancel().catch(() => undefined); // switching OFF by hand also stops an SOS countdown
      return;
    }
    // the mic permission is asked when the rider first switches ON, if setup was skipped
    if (!(await micGranted()) && !(await requestMic())) return;
    void ctrl.start();
  };
  return (
    <HomeView settings={settings} snap={snap} offline={serverChecked && !server} headset={headset} noisy={noisy}
      onToggle={() => void toggle()} onSay={(t) => void ctrl.answer(t)} onToggleTheme={onToggleTheme}
      onRemoveEmergency={(p) => setEmergency(emergency.filter((e) => e.phone !== p.phone))} onSetup={onSetup}
      onCrashTest={() => void DriveSafeNative.crashTest()} />
  );
}

type ViewProps = {
  settings: Settings; snap: Snapshot; offline: boolean; headset: HeadsetState | null; noisy: boolean;
  onToggle: () => void; onSay: (text: string) => void; onToggleTheme: (from?: { x: number; y: number }) => void;
  onRemoveEmergency: (p: Contact) => void; onSetup: () => void; onCrashTest?: () => void;
};

/** What the home screen shows for a conversation snapshot (no microphone or server in here: easy to test). */
export function HomeView({ settings, snap, offline, headset, noisy, onToggle, onSay, onToggleTheme, onRemoveEmergency, onSetup, onCrashTest }: ViewProps) {
  const c = copy(settings.lang);
  const emergency = settings.emergencyContacts ?? [];
  const [safety, setSafety] = useState(false);
  const themeBtn = useRef<HTMLButtonElement>(null);
  useBackButton(() => {
    if (safety) { setSafety(false); return true; }
    if (card) { say(card.no); return true; }          // back on a yes / no card = ना
    if (handoff && handoffKey !== closedHandoff) { setClosedHandoff(handoffKey); return true; }
    return false;
  });
  const say = onSay;

  const ui = snap.ui;
  const mood = orbMood(snap);
  const words = snap.partial || snap.heard;
  const card = snap.active && ui?.screen === 'confirm' && ui.card ? ui.card : null;
  const handoff = ui?.screen === 'handoff' && ui.handoff && snap.action ? ui.handoff : null;
  // a closed hand-off sheet stays closed until the next hand-off
  const handoffKey = handoff ? `${handoff.title}|${snap.action?.label ?? ''}|${snap.heard}` : '';
  const [closedHandoff, setClosedHandoff] = useState('');
  const unclear = snap.active && !!ui && (ui.screen === 'unclear' || ui.screen === 'gave_up');
  const flipTheme = () => {
    const r = themeBtn.current?.getBoundingClientRect();
    onToggleTheme(r ? { x: r.left + r.width / 2, y: r.top + r.height / 2 } : undefined);
  };

  // the safety questions take the whole screen: they must be impossible to miss
  if (card && snap.pending === 'incoming_call') return <IncomingCall card={card} known={!!ui?.highlight} lang={settings.lang} say={say} />;
  if (card && snap.pending === 'sos') {
    return <SosCountdown card={card} seconds={ui?.countdown ?? 8} people={emergency} lang={settings.lang} say={say} />;
  }
  if (card && snap.pending === 'crash_check') return <CrashCheck card={card} seconds={ui?.countdown ?? 20} lang={settings.lang} say={say} />;

  const status = snap.partial ? c.listening.replace('…', '') : mood === 'thinking' ? ui?.status ?? '…' : ui?.status ?? c.listening.replace('…', '');
  const noiseOn = snap.active && (snap.noise !== 'quiet' || noisy);

  return (
    <main className="scr">
      <header className="g-head">
        <span className="g-logo">DriveSafe</span>
        <button ref={themeBtn} type="button" className="g-icon-btn glass" onClick={flipTheme}
          aria-label={settings.theme === 'dark' ? c.light : c.dark}>
          <span className="ic-swap"><span className="ic-moon"><Moon /></span><span className="ic-sun"><Sun /></span></span>
        </button>
        {headset?.connected && (
          <span className={'g-icon-btn glass g-headset' + (headset.active ? ' on' : '')} role="img"
            aria-label={headset.active ? c.headsetMic : c.phoneMic}><Headset /></span>
        )}
        <button type="button" className="g-sos-pill" onClick={() => say('emergency')} aria-label="SOS: call my emergency contacts">SOS</button>
      </header>

      {noiseOn && <div className="g-banner" role="status"><Mic size={18} /> {headset?.active ? c.noisyHeadset : c.noisy}</div>}
      {offline && <div className="g-banner g-banner-red" role="status"><Warning size={18} /> {c.offline}</div>}

      <section className="home-stage" aria-live="polite">
        <GlassOrb size="min(60vw, 30dvh, 240px)" mood={mood} halo={snap.active} />
        {!snap.active ? (
          <p className="home-off-hint">{c.offHint}</p>
        ) : (
          <>
            <p className="home-status">{status}</p>
            {words && (
              <p className={'home-words' + (unclear ? ' unclear' : '')}>
                “{unclear ? words : <Highlighted text={words} word={snap.partial ? null : ui?.highlight ?? null} />}”
              </p>
            )}
          </>
        )}
        {snap.notice && <p className="home-notice">{snap.notice}</p>}
      </section>

      <button type="button" role="switch" aria-checked={snap.active} className="g-switch glass" onClick={onToggle}
        aria-label={snap.active ? 'DriveSafe बंद करें' : 'DriveSafe चालू करें'}>
        <span className="g-track"><span className="g-knob" /></span>
        <span className="g-switch-label">{snap.active ? c.isOn : c.turnOn}</span>
      </button>

      {unclear && (ui?.try_saying ?? []).length > 0 ? (
        <section className="g-try glass" aria-label={c.trySaying}>
          <b>{c.trySaying}</b>
          <div className="g-try-chips">
            {(ui?.try_saying ?? []).map((t) => <button key={t} type="button" className="glass-row" onClick={() => say(t)}>“{t}”</button>)}
          </div>
        </section>
      ) : (
        <nav className={'g-dock glass' + (snap.active ? '' : ' off')} aria-label="Shortcuts">
          {DOCK.map((d) => (
            <button key={d.key} type="button" disabled={!snap.active} onClick={() => say(d.say[settings.lang])}>
              <span className={`g-tile g-tile-${d.tone}`}>{d.icon}</span>
              {c[d.key]}
            </button>
          ))}
        </nav>
      )}

      {!snap.active && (
        <div className="g-links">
          <button type="button" className="g-link glass" onClick={() => setSafety(true)}>
            <Gear size={20} /> {c.safety}{emergency.length ? ` · ${emergency.length}` : ''}
          </button>
        </div>
      )}
      {DEBUG && snap.active && onCrashTest && (
        <div className="g-links"><button type="button" className="g-link glass" onClick={onCrashTest}>Crash check test</button></div>
      )}

      {card && (
        // closing the card (✕, swipe down, tap outside) = ना: nothing happens without the rider's हाँ
        <Sheet label={card.question} onClose={() => say(card.no)} closeLabel={card.no}>
          <div className="g-place glass-row">
            <KindTile icon={card.icon} />
            <span>
              <b>{card.title}</b>
              {card.subtitle && <small>{card.subtitle}</small>}
            </span>
          </div>
          <h1 className="g-question">{card.question}</h1>
          <p className="g-hint"><Mic size={18} /> {c.sayYesNo}</p>
          <div className="g-pair">
            <button type="button" className="g-btn g-btn-tall glass" onClick={() => say(card.no)}><Cross size={26} /> {card.no}</button>
            <button type="button" className="g-btn g-btn-tall g-btn-main" onClick={() => say(card.yes)}><Check size={28} stroke={3} /> {card.yes}</button>
          </div>
        </Sheet>
      )}

      {handoff && snap.action && handoffKey !== closedHandoff && (
        <Sheet label={handoff.title} onClose={() => setClosedHandoff(handoffKey)} closeLabel={c.close} role="status" className="g-sheet-center">
          <span className="g-done-tick"><Check size={46} stroke={3} /></span>
          <h1 className="g-question">{handoff.title}</h1>
          {handoff.subtitle && <p>{handoff.subtitle}</p>}
          <button type="button" className="g-btn g-btn-green" onClick={() => reopenAction(snap.action!)}>
            <KindGlyph icon={handoff.icon} /> {handoff.button || c.openAgain}
          </button>
          {handoff.hint && <p>{handoff.hint}</p>}
        </Sheet>
      )}

      {safety && (
        <SafetySheet lang={settings.lang} people={emergency} onClose={() => setSafety(false)}
          onRemove={onRemoveEmergency}
          onSetup={() => { setSafety(false); onSetup(); }} />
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
