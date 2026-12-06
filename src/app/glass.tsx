/**
 * Building blocks of the glass design (design canvas page "Android · glass, all screens"): the animated sky orb,
 * the step dots, avatars and the countdown ring. Styles: app.css.
 */
import { useEffect, useRef, useState, type CSSProperties, type ReactNode, type TouchEvent } from 'react';
import { Check, Cross, Mic, Question, Speaker } from '../ui/lineIcons';

/** off = grey and still; on = listening; thinking = faster swirl; replying = speaker; unclear = mango + "?"; done = tick */
export type OrbMood = 'off' | 'on' | 'thinking' | 'replying' | 'unclear' | 'done';

/**
 * The orb (design "orb A · Monsoon sky"): indigo to teal with drifting white clouds, a slow inner swirl, a shine on top
 * and the mic in the exact centre. `size` is a CSS length so it can follow the phone's size (e.g. min(58vw, 30dvh)).
 */
export function GlassOrb({ size, mood = 'on', halo = false, icon }: { size: string; mood?: OrbMood; halo?: boolean; icon?: ReactNode }) {
  const glyph = icon ?? (mood === 'unclear' ? <Question size={28} stroke={2.6} />
    : mood === 'replying' ? <Speaker size={28} stroke={2.4} />
      : mood === 'done' ? <Check size={30} stroke={3} /> : <Mic size={28} stroke={2.4} />);
  return (
    <div className={`g-orb g-orb-${mood}${halo ? ' g-orb-halo' : ''}`} style={{ '--orb': size } as CSSProperties} aria-hidden="true">
      <div className="g-orb-swirl" />
      <div className="g-orb-cloud-a" />
      <div className="g-orb-cloud-b" />
      <div className="g-orb-glint" />
      <div className="g-orb-mic">{glyph}</div>
    </div>
  );
}

/** "Step 3 of 7": a long indigo dash for this step, light dots before it, grey dots after. */
export function StepDots({ at, of }: { at: number; of: number }) {
  return (
    <div className="g-dots" role="img" aria-label={`Step ${at + 1} of ${of}`}>
      {Array.from({ length: of }, (_, n) => <span key={n} className={n === at ? 'now' : n < at ? 'done' : ''} />)}
    </div>
  );
}

const AVATAR = ['pink', 'teal', 'indigo', 'orange', 'green'];

/** A round initial for a person (no photos: same look for everyone, works offline). */
export function Avatar({ name, size = 60, i = 0 }: { name: string; size?: number; i?: number }) {
  const first = Array.from(name.trim())[0] ?? '?';
  return (
    <span className={`g-avatar g-avatar-${AVATAR[i % AVATAR.length]}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.4) }}
      aria-hidden="true">
      {first.toUpperCase()}
    </span>
  );
}

/** Seconds left, counted down on screen. Only a display: the phone owns the real SOS / crash countdown. */
export function useCountdown(seconds: number, key: string): number {
  const [left, setLeft] = useState(seconds);
  useEffect(() => {
    setLeft(seconds);
    const t = setInterval(() => setLeft((n) => Math.max(0, n - 1)), 1000);
    return () => clearInterval(t);
  }, [seconds, key]);
  return left;
}

/** The countdown in a glass circle with a ring that empties as time runs out (SOS: red, crash check: amber). */
export function CountdownRing({ left, total, tone, size = 160 }: { left: number; total: number; tone: 'red' | 'amber'; size?: number }) {
  const r = 46;
  const c = 2 * Math.PI * r;
  const frac = total > 0 ? left / total : 0;
  return (
    <div className={`g-ring g-ring-${tone}`} style={{ width: size, height: size }} role="timer" aria-live="off" aria-label={`${left}`}>
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r={r} className="g-ring-track" />
        <circle cx="50" cy="50" r={r} className="g-ring-bar" strokeDasharray={c} strokeDashoffset={c * (1 - frac)} />
      </svg>
      <span className="g-ring-num">{left}</span>
    </div>
  );
}

/**
 * A bottom sheet over the dimmed screen. It always closes three ways: the ✕ button, a tap on the dimmed area, and a
 * swipe down on the sheet (drag more than ~90 px, or a quick flick).
 */
export function Sheet({ label, onClose, closeLabel, role = 'dialog', className = '', children }: {
  label: string; onClose: () => void; closeLabel: string; role?: 'dialog' | 'status'; className?: string; children: ReactNode;
}) {
  const [dy, setDy] = useState(0);
  const start = useRef<{ y: number; t: number } | null>(null);
  const onStart = (e: TouchEvent) => {
    // only from the top of the sheet's content: a list inside the sheet must still scroll
    const el = e.currentTarget as HTMLElement;
    if (el.scrollTop > 0) return;
    start.current = { y: e.touches[0].clientY, t: Date.now() };
  };
  const onMove = (e: TouchEvent) => {
    if (!start.current) return;
    setDy(Math.max(0, e.touches[0].clientY - start.current.y));
  };
  const onEnd = () => {
    if (!start.current) return;
    const fast = dy > 40 && Date.now() - start.current.t < 250;
    start.current = null;
    if (dy > 90 || fast) onClose();
    setDy(0);
  };
  return (
    <>
      <div className="g-scrim" onClick={onClose} aria-hidden="true" />
      <section className={`g-sheet ${className}`} role={role} aria-label={label}
        style={dy ? { transform: `translateY(${dy}px)`, transition: 'none' } : undefined}
        onTouchStart={onStart} onTouchMove={onMove} onTouchEnd={onEnd} onTouchCancel={onEnd}>
        <span className="g-grab" />
        <button type="button" className="g-sheet-x" onClick={onClose} aria-label={closeLabel}><Cross size={24} /></button>
        {children}
      </section>
    </>
  );
}
