/**
 * The Orion design (design canvas page "Android · Orion final (playable)", AN-* night / AB-* bright): the sky with its
 * stars, the Orion sphere, the "DriveSafe ORION" mark and the glowing icons. Styles and animations: app.css (`or-*`).
 */
import type { CSSProperties, ReactNode } from 'react';
import { BRIGHT_ORION, BRIGHT_STARS, NIGHT_ORION, NIGHT_STARS, ORION_VIEWBOX } from './orionSky';

/** off = resting (grey, still); idle = awake, stars twinkle; on = listening (ripples, the belt pulses);
 * thinking / replying / unclear while a turn runs; done = setup finished. */
export type OrionMood = 'off' | 'idle' | 'on' | 'thinking' | 'replying' | 'unclear' | 'done';

/**
 * The sphere: ground shadow, colour bloom, three moving ripples (listening only; no fixed ring, rim line or ring
 * shadow), then the glass ball with its nebula, tiny stars, centre glow, the three belt stars of Orion, a shine and
 * its soft inner edge. Everything is measured in em, so `size` (any CSS
 * length, e.g. min(56vw, 30dvh, 220px)) scales the whole sphere the way the design does at 44, 60, 160 or 220 px.
 * Moods change by CSS transitions (no jumps): switching ON brightens the ball, the ripples fade in, the float grows.
 */
export function OrionSphere({ size, mood = 'idle', className = '', children }: {
  size: string; mood?: OrionMood; className?: string; children?: ReactNode;
}) {
  return (
    <div className={`or-sphere or-${mood} ${className}`} style={{ '--size': size } as CSSProperties} aria-hidden="true">
      <div className="or-ground" />
      <div className="or-float">
        <div className="or-bloom"><i /></div>
        <div className="or-ripples"><i /><i /><i /></div>
        <div className="or-ball">
          <div className="or-nebula" />
          <div className="or-dust" />
          <div className="or-core" />
          <span className="or-belt" /><span className="or-belt" /><span className="or-belt" />
          <div className="or-shine" />
          <div className="or-rim" />
        </div>
      </div>
      {children}
    </div>
  );
}

/** The sky behind every screen: night or dawn gradient, the star field, and on some screens the Orion constellation.
 * `tone`: the SOS screen is tinted red, the crash check amber. Both themes are drawn; CSS shows the current one. */
export function Sky({ tone = 'plain', constellation }: { tone?: 'plain' | 'sos' | 'crash'; constellation?: 'home' | 'welcome' }) {
  return (
    <div className={`or-sky or-sky-${tone}`} aria-hidden="true">
      <svg className="or-stars or-night" viewBox="0 0 412 915" preserveAspectRatio="xMidYMid slice" dangerouslySetInnerHTML={{ __html: NIGHT_STARS }} />
      <svg className="or-stars or-day" viewBox="0 0 412 915" preserveAspectRatio="xMidYMid slice" dangerouslySetInnerHTML={{ __html: BRIGHT_STARS }} />
      {constellation && (
        <div className={`or-constellation or-constellation-${constellation}`}>
          <svg className="or-night" viewBox={ORION_VIEWBOX} dangerouslySetInnerHTML={{ __html: NIGHT_ORION }} />
          <svg className="or-day" viewBox={ORION_VIEWBOX} dangerouslySetInnerHTML={{ __html: BRIGHT_ORION }} />
        </div>
      )}
    </div>
  );
}

/** "DriveSafe" + the small amber "ORION" (Rajdhani). */
export function Brand({ size = 'm' }: { size?: 's' | 'm' | 'l' }) {
  return <span className={`or-brand or-brand-${size}`}><b>DriveSafe</b><i>ORION</i></span>;
}

/** The ☰ button: three lines, long to short, level with the title (no box behind it). */
export function MenuGlyph() {
  return (
    <svg width="24" height="20" viewBox="0 0 24 20" fill="none" stroke="currentColor" strokeWidth="2.6" strokeLinecap="round" aria-hidden="true">
      <path d="M2 3h20" /><path d="M2 10h15" /><path d="M2 17h9" />
    </svg>
  );
}

/** A plain icon that glows in its own colour (no tile behind it): sky, violet, indigo, amber, pink, green, red. */
export type GlowTone = 'sky' | 'violet' | 'indigo' | 'amber' | 'pink' | 'green' | 'red';
export function Glow({ tone, children }: { tone: GlowTone; children: ReactNode }) {
  return <span className={`or-glow or-glow-${tone}`}>{children}</span>;
}

/** “Orion” with the name in amber (the only amber on the screen). Splits a copy line at the word "Orion". */
export function WithOrion({ text }: { text: string }) {
  const at = text.indexOf('Orion');
  if (at < 0) return <>{text}</>;
  return <>{text.slice(0, at)}<span className="or-amber">Orion</span>{text.slice(at + 5)}</>;
}
