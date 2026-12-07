import { useCallback, useEffect, useState } from 'react';
import { flushSync } from 'react-dom';
import { loadSettings, saveSettings, type Settings } from '../data/settings';
import { isNative } from '../native/DriveSafeNative';
import AppHome from './AppHome';
import AppSetup from './AppSetup';
import './app.css';

const ONBOARDED = 'drivesafe.app.onboarded';

function wasOnboarded(): boolean {
  try { return localStorage.getItem(ONBOARDED) === '1'; } catch { return false; }
}
function markOnboarded(v: boolean): void {
  try { if (v) localStorage.setItem(ONBOARDED, '1'); else localStorage.removeItem(ONBOARDED); } catch { /* ignore */ }
}

type ViewTransition = { ready: Promise<void> };
type WithTransitions = Document & { startViewTransition?: (update: () => void) => ViewTransition };

/**
 * Light <-> dark: the new theme grows as a circle out of the sun / moon button and flows across the screen
 * (View Transitions API in the phone's WebView; older WebViews and "reduce motion" switch at once).
 */
export function switchTheme(apply: () => void, from?: { x: number; y: number }): void {
  const doc = document as WithTransitions;
  const still = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  if (!doc.startViewTransition || still || !from) { apply(); return; }
  const r = Math.hypot(Math.max(from.x, innerWidth - from.x), Math.max(from.y, innerHeight - from.y));
  const t = doc.startViewTransition(() => flushSync(apply));
  void t.ready.then(() => {
    document.documentElement.animate(
      { clipPath: [`circle(0px at ${from.x}px ${from.y}px)`, `circle(${r}px at ${from.x}px ${from.y}px)`] },
      { duration: 900, easing: 'cubic-bezier(.65, 0, .35, 1)', pseudoElement: '::view-transition-new(root)' },
    );
  }).catch(() => undefined);
}

/** Browser only (?app&theme=dark): open the app's screens in the night theme to check the design on a laptop. */
function withPreviewTheme(s: Settings): Settings {
  if (isNative() || typeof location === 'undefined') return s;
  const t = new URLSearchParams(location.search).get('theme');
  return t === 'dark' || t === 'light' ? { ...s, theme: t } : s;
}

/** The Android app (design canvas "Android · Orion final"): the setup once, then the home screen. */
export default function AppRoot() {
  const [settings, setSettings] = useState<Settings>(() => withPreviewTheme(loadSettings()));
  const [onboarded, setOnboarded] = useState(wasOnboarded);
  useEffect(() => saveSettings(settings), [settings]);

  // the page behind the app (overscroll, the keyboard) and the Android status bar area follow the theme
  useEffect(() => {
    const dark = settings.theme === 'dark';
    document.body.style.background = dark ? '#060A1C' : '#F3F2FF';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#060A1C' : '#F3F2FF');
  }, [settings.theme]);

  const toggleTheme = useCallback((from?: { x: number; y: number }) => {
    switchTheme(() => setSettings((s) => ({ ...s, theme: s.theme === 'dark' ? 'light' : 'dark' })), from);
  }, []);

  // browser only (?app&w=412): draw the phone at a fixed width inside a wider window (sheets stay inside it)
  const w = !isNative() && typeof location !== 'undefined' ? Number(new URLSearchParams(location.search).get('w')) || 0 : 0;
  const frame = w ? { width: w, height: '100dvh', overflow: 'hidden', transform: 'translateZ(0)' } : undefined;
  return (
    <div className="ds-app" data-theme={settings.theme} lang={settings.lang} style={frame}>
      {!onboarded
        ? <AppSetup settings={settings} onChange={setSettings} onDone={() => { markOnboarded(true); setOnboarded(true); }} />
        : <AppHome settings={settings} onChange={setSettings} onToggleTheme={toggleTheme}
            onSetup={() => { markOnboarded(false); setOnboarded(false); }} />}
    </div>
  );
}
