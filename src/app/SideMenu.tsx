/**
 * The ☰ menu (design AN-06 night / AB-06 bright, "B capsules"): the Orion sphere and name, SOS, then one-line
 * capsules joined by a faint dotted line like a constellation (emergency people, headset, Wispr Flow, night theme,
 * setup again), the language and bike / car chips, and Exit at the bottom.
 * It slides in from the left and closes four ways: ✕, a swipe to the left, Android back, and any choice that leaves it.
 */
import { useEffect, useRef, useState, type MouseEvent, type ReactNode, type TouchEvent } from 'react';
import type { Settings } from '../data/settings';
import { DriveSafeNative, isNative, type HeadsetState } from '../native/DriveSafeNative';
import { Bike, Car, Chevron, Cross, Headset, Keyboard, Logout, Mic, Moon, People, Phone, Pin, Refresh } from '../ui/lineIcons';
import { commandsFor } from './HelpScreen';
import { copy, LANG_NAME, LANGS } from './copy';
import { Brand, Glow, OrionSphere, Sky, type GlowTone } from './orion';
import type { WisprMode } from './useAppDrive';

type Props = {
  settings: Settings;
  headset: HeadsetState | null;
  wisprMode: WisprMode;
  emergencyCount: number;
  onChange: (s: Settings) => void;
  onToggleTheme: (from?: { x: number; y: number }) => void;
  onSos: () => void;
  onContacts: () => void;
  onBluetooth: () => void;
  /** "बोलकर क्या-क्या": every command, in the rider's language */
  onHelp: () => void;
  onSetup: () => void;
  onExit: () => void;
  onClose: () => void;
};

/** A capsule: glowing icon, the title on one line, and a chevron / switch / status on the right. */
function Row({ icon, tone, title, right, onClick, role, checked, label }: {
  icon: ReactNode; tone: GlowTone; title: string; right?: ReactNode; onClick?: (e: MouseEvent<HTMLButtonElement>) => void;
  role?: 'switch'; checked?: boolean; label?: string;
}) {
  const body = <><Glow tone={tone}>{icon}</Glow><b>{title}</b>{right}</>;
  return onClick
    ? <button type="button" className="o-mrow o-glass" onClick={onClick} role={role} aria-checked={role ? checked : undefined} aria-label={label}>{body}</button>
    : <div className="o-mrow o-glass">{body}</div>;
}

const Mini = ({ on }: { on: boolean }) => <span className={'o-mini' + (on ? ' on' : '')} aria-hidden="true"><span /></span>;
const Chev = () => <span className="o-mrow-chev"><Chevron size={20} /></span>;

export function SideMenu(p: Props) {
  const { settings: s } = p;
  const c = copy(s.lang);
  const [dx, setDx] = useState(0);
  const start = useRef<{ x: number; y: number; t: number } | null>(null);
  const set = (patch: Partial<Settings>) => p.onChange({ ...s, ...patch });

  // swipe left to close (only a mostly sideways drag: the menu itself still scrolls up and down)
  const onStart = (e: TouchEvent) => { start.current = { x: e.touches[0].clientX, y: e.touches[0].clientY, t: Date.now() }; };
  const onMove = (e: TouchEvent) => {
    if (!start.current) return;
    const mx = e.touches[0].clientX - start.current.x;
    const my = e.touches[0].clientY - start.current.y;
    if (Math.abs(my) > Math.abs(mx) && dx === 0) return;
    setDx(Math.min(0, mx));
  };
  const onEnd = () => {
    if (!start.current) return;
    const fast = dx < -40 && Date.now() - start.current.t < 250;
    start.current = null;
    if (dx < -90 || fast) p.onClose();
    setDx(0);
  };

  // "change route by voice": the Android helper that presses Maps' own "Yes" on "Exit navigation?" (checked again
  // whenever the rider comes back from Settings)
  const [mapsAuto, setMapsAuto] = useState(false);
  useEffect(() => {
    if (!isNative()) return;
    const check = () => void DriveSafeNative.mapsHelperState().then((r) => setMapsAuto(r.enabled)).catch(() => undefined);
    check();
    document.addEventListener('visibilitychange', check);
    return () => document.removeEventListener('visibilitychange', check);
  }, []);
  const connected = !!p.headset?.connected;
  const people = p.emergencyCount ? `${c.contacts} · ${p.emergencyCount}` : c.contacts;

  return (
    <nav className="o-menu" aria-label={c.menu} style={dx ? { transform: `translateX(${dx}px)`, opacity: 1 + dx / 600, transition: 'none' } : undefined}
      onTouchStart={onStart} onTouchMove={onMove} onTouchEnd={onEnd} onTouchCancel={onEnd}>
      <Sky />
      <header className="o-menu-head">
        <OrionSphere size="44px" mood="idle" />
        <Brand size="s" />
        <button type="button" className="o-round o-glass" onClick={p.onClose} aria-label={c.close}><Cross size={24} /></button>
      </header>

      <button type="button" className="o-btn o-btn-red o-menu-sos" onClick={p.onSos}><Phone size={22} /> {c.sosNow}</button>

      <div className="o-mlist">
        <Row icon={<Mic size={24} stroke={2.1} />} tone="violet" title={commandsFor(s.lang).open} right={<Chev />} onClick={p.onHelp} />
        <Row icon={<People size={24} stroke={2.1} />} tone="pink" title={people} right={<Chev />} onClick={p.onContacts} />
        <Row icon={<Headset size={24} stroke={2.1} />} tone="sky" title={c.headset} onClick={p.onBluetooth}
          label={`${c.headset} · ${connected ? c.headsetOn : c.headsetOff}`}
          right={<span className={'o-mrow-status' + (connected ? ' on' : '')}>{connected ? c.headsetOn : c.headsetOff}</span>} />
        <Row icon={<Keyboard size={24} stroke={2.1} />} tone="violet" title="Wispr Flow" role="switch" checked={s.wispr} label="Wispr Flow"
          right={<Mini on={s.wispr} />} onClick={() => set({ wispr: !s.wispr })} />
        <Row icon={<Pin size={24} stroke={2.1} />} tone="amber" title={c.mapsAuto} role="switch" checked={mapsAuto} label={c.mapsAuto}
          right={<Mini on={mapsAuto} />} onClick={() => void DriveSafeNative.openMapsHelperSettings().catch(() => undefined)} />
        <Row icon={<Moon size={24} stroke={2.1} />} tone="indigo" title={c.dark} role="switch" checked={s.theme === 'dark'} label={c.dark}
          right={<Mini on={s.theme === 'dark'} />} onClick={(e) => {
            // the new theme grows as a circle out of the switch
            const r = (e.currentTarget.querySelector('.o-mini') ?? e.currentTarget).getBoundingClientRect();
            p.onToggleTheme({ x: r.left + r.width / 2, y: r.top + r.height / 2 });
          }} />
        <Row icon={<Refresh size={24} stroke={2.1} />} tone="green" title={c.setupAgain} right={<Chev />} onClick={p.onSetup} />
      </div>

      <section className="o-mgroup o-soft" aria-label={`${c.language} · ${c.vehicle}`}>
        <div className="o-group">
          <b className="o-group-label">{c.language}</b>
          <div className="o-chips" role="radiogroup" aria-label={c.language}>
            {LANGS.map((l) => (
              <button key={l} type="button" role="radio" aria-checked={s.lang === l} onClick={() => set({ lang: l })} lang={l}>{LANG_NAME[l]}</button>
            ))}
          </div>
        </div>
        <div className="o-group">
          <b className="o-group-label">{c.vehicle}</b>
          <div className="o-chips" role="radiogroup" aria-label={c.vehicle}>
            <button type="button" role="radio" aria-checked={s.vehicle === 'bike'} onClick={() => set({ vehicle: 'bike' })}><Bike size={18} /> {c.bike}</button>
            <button type="button" role="radio" aria-checked={s.vehicle === 'car'} onClick={() => set({ vehicle: 'car' })}><Car size={18} /> {c.car}</button>
          </div>
        </div>
      </section>

      <span className="o-menu-gap" />
      <button type="button" className="o-menu-exit o-soft" onClick={p.onExit}><Logout size={20} /> {c.exit}</button>
    </nav>
  );
}
