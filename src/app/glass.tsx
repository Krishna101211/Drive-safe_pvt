/**
 * Building blocks shared by the screens (design canvas page "Android · Orion final"): the step dots, avatars, the
 * countdown ring and the bottom sheet. The sphere, sky and brand live in orion.tsx. Styles: app.css.
 */
import { useEffect, useRef, useState, type ReactNode, type TouchEvent } from 'react';
import { Cross } from '../ui/lineIcons';

/** "Step 3 of 7": a long glowing dash for this step, coloured dots before it, faint dots after. */
export function StepDots({ at, of }: { at: number; of: number }) {
  return (
    <div className="o-dots" role="img" aria-label={`Step ${at + 1} of ${of}`}>
      {Array.from({ length: of }, (_, n) => <span key={n} className={n === at ? 'now' : n < at ? 'done' : ''} />)}
    </div>
  );
}

const AVATAR = ['pink', 'teal', 'violet', 'orange', 'green'];

/** A round initial for a person (no photos: same look for everyone, works offline). */
export function Avatar({ name, size = 60, i = 0 }: { name: string; size?: number; i?: number }) {
  const first = Array.from(name.trim())[0] ?? '?';
  return (
    <span className={`o-avatar o-avatar-${AVATAR[i % AVATAR.length]}`} style={{ width: size, height: size, fontSize: Math.round(size * 0.44) }}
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

/** The countdown in a glass circle with a glowing ring that empties as time runs out (SOS: red, crash check: amber). */
export function CountdownRing({ left, total, tone, size = 160 }: { left: number; total: number; tone: 'red' | 'amber'; size?: number }) {
  const r = 44;
  const c = 2 * Math.PI * r;
  const frac = total > 0 ? left / total : 0;
  return (
    <div className={`o-ring o-glass o-ring-${tone}`} style={{ width: size, height: size, borderRadius: '50%' }} role="timer" aria-live="off" aria-label={`${left}`}>
      <svg viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r={r} className="o-ring-track" />
        <circle cx="50" cy="50" r={r} className="o-ring-bar" strokeDasharray={c} strokeDashoffset={c * (1 - frac)} />
      </svg>
      <span className="o-ring-num" style={{ fontSize: Math.round(size * 0.42) }}>{left}</span>
    </div>
  );
}

/**
 * "Option C · morph capsules" (design §8): an unchosen item is a circle with its glyph or icon; the chosen one grows
 * into a gradient capsule that shows its name. Used for language and bike / car (start sheet, ☰ menu).
 */
export function MorphChips<T extends string>({ label, value, items, onPick }: {
  label: string; value: T; onPick: (v: T) => void;
  items: { value: T; glyph: ReactNode; name: string; lang?: string }[];
}) {
  return (
    <div className="o-morph" role="radiogroup" aria-label={label}>
      {items.map((it) => (
        <button key={it.value} type="button" role="radio" aria-checked={it.value === value} aria-label={it.name} lang={it.lang}
          className="o-mc" onClick={() => onPick(it.value)}>
          <span className="o-mc-disc" aria-hidden="true">{it.glyph}</span>
          <span className="o-mc-name">{it.name}</span>
        </button>
      ))}
    </div>
  );
}

/**
 * A bottom sheet over the dimmed screen. It closes three ways: the ✕ button (when shown), a tap on the dimmed area,
 * and a swipe down on the sheet (drag more than ~90 px, or a quick flick).
 */
export function Sheet({ label, onClose, closeLabel, role = 'dialog', className = '', grab = true, close = true, fade = false, children }: {
  label: string; onClose: () => void; closeLabel: string; role?: 'dialog' | 'status'; className?: string;
  /** the little handle on top (swipe down) */ grab?: boolean;
  /** a ✕ in the top-right corner */ close?: boolean;
  /** dim only the lower part of the screen (yes / no card), not all of it */ fade?: boolean;
  children: ReactNode;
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
      <div className={'o-scrim' + (fade ? ' fade' : '')} onClick={onClose} aria-hidden="true" />
      <section className={`o-sheet ${className}`} role={role} aria-label={label}
        style={dy ? { transform: `translateY(${dy}px)`, transition: 'none' } : undefined}
        onTouchStart={onStart} onTouchMove={onMove} onTouchEnd={onEnd} onTouchCancel={onEnd}>
        {grab && <span className="o-grab" />}
        {close && (
          <button type="button" className="o-round o-glass o-sheet-x" onClick={onClose} aria-label={closeLabel}
            style={{ position: 'absolute', top: 14, right: 14, zIndex: 1 }}><Cross size={24} /></button>
        )}
        {children}
      </section>
    </>
  );
}
