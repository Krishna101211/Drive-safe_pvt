import { useCallback, useEffect, useState } from 'react';
import { flushSync } from 'react-dom';
import { loadSettings, saveSettings, type Settings } from '../data/settings';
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

/** The Android app (design canvas "Android · glass, all screens"): the setup once, then the home screen. */
export default function AppRoot() {
  const [settings, setSettings] = useState<Settings>(loadSettings);
  const [onboarded, setOnboarded] = useState(wasOnboarded);
  useEffect(() => saveSettings(settings), [settings]);

  // the page behind the app (overscroll, the keyboard) and the Android status bar area follow the theme
  useEffect(() => {
    const dark = settings.theme === 'dark';
    document.body.style.background = dark ? '#0B1026' : '#F7F3EC';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#0B1026' : '#F7F3EC');
  }, [settings.theme]);

  const toggleTheme = useCallback((from?: { x: number; y: number }) => {
    switchTheme(() => setSettings((s) => ({ ...s, theme: s.theme === 'dark' ? 'light' : 'dark' })), from);
  }, []);

  return (
    <div className="ds-app" data-theme={settings.theme} lang={settings.lang}>
      {!onboarded
        ? <AppSetup settings={settings} onChange={setSettings} onDone={() => { markOnboarded(true); setOnboarded(true); }} />
        : <AppHome settings={settings} onChange={setSettings} onToggleTheme={toggleTheme}
            onSetup={() => { markOnboarded(false); setOnboarded(false); }} />}
    </div>
  );
}
