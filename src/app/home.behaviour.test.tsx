// @vitest-environment jsdom
/**
 * The home screen behaves like the final design (docs/orion-ui/ORION_UI_HANDOFF.md §5, §8): switching ON / OFF changes
 * only the sphere, the knob and the lines under it (nothing reloads), the ☰ menu stays on screen while it shrinks back
 * into ☰, SOS in the dock works even while OFF, and OFF → tap opens "before you start".
 */
import { act } from 'react';
import { createRoot, type Root } from 'react-dom/client';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import type { Snapshot } from '../core/driveController';
import type { Ui } from '../core/types';
import { DEFAULTS, type Settings } from '../data/settings';
import { HomeView } from './AppHome';

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

const off: Snapshot = {
  state: 'idle', active: false, heard: '', partial: '', reply: '', action: null, ui: null, blocked: false, notice: '',
  providerName: '', engineUsed: '', understoodBy: '', awake: false, noise: 'quiet', pending: null,
};
const ui: Ui = { screen: 'listening', highlight: null, status: 'सुन रहा हूँ', card: null, handoff: null, try_saying: [], tries: null };
const on: Snapshot = { ...off, active: true, state: 'listening', ui };
const settings: Settings = { ...DEFAULTS, lang: 'hi', emergencyContacts: [{ name: 'Aai', phone: '+919800041230' }] };

let host: HTMLDivElement;
let root: Root;
const say = vi.fn();
const start = vi.fn();
const stop = vi.fn();
const noop = () => undefined;

function view(snap: Snapshot) {
  return (
    <HomeView settings={settings} snap={snap} offline={false} headset={null} noisy={false} onStart={start} onStop={stop}
      onSay={say} onToggleTheme={noop} onChange={noop} onExit={noop} onBluetooth={noop} onRemoveEmergency={noop} onSetup={noop} />
  );
}
const $ = (sel: string) => host.querySelector(sel) as HTMLElement | null;
const click = (el: Element | null) => act(() => { (el as HTMLElement).click(); });

beforeEach(() => {
  vi.useFakeTimers();
  say.mockClear(); start.mockClear(); stop.mockClear();
  host = document.createElement('div');
  document.body.appendChild(host);
  root = createRoot(host);
});
afterEach(() => {
  act(() => root.unmount());
  host.remove();
  vi.useRealTimers();
});

describe('home screen (design 04)', () => {
  it('ON and OFF are one screen: the same sphere, switch and dock stay; only their look and the lines change', () => {
    act(() => root.render(view(off)));
    const sphere = $('.or-sphere'), sw = $('.o-switch'), dock = $('.o-dock'), main = $('main');
    expect(sphere?.className).toContain('or-off');
    expect(sw?.getAttribute('aria-checked')).toBe('false');
    expect($('.o-rest')?.textContent).toContain('आराम');

    act(() => root.render(view(on)));
    expect($('.or-sphere')).toBe(sphere); // not remounted: the CSS transition runs on the same element
    expect($('.o-switch')).toBe(sw);
    expect($('.o-dock')).toBe(dock);
    expect($('main')).toBe(main);
    expect(sphere?.className).toContain('or-on');
    expect(sw?.getAttribute('aria-checked')).toBe('true');
    expect($('.o-rest')).toBeNull();
    expect($('.o-lines')?.textContent).toContain('बोलिए, फिर काम बताइए');

    act(() => root.render(view(off)));
    expect($('.or-sphere')).toBe(sphere);
    expect(sphere?.className).toContain('or-off');
  });

  it('the sphere has three moving ripples and no fixed ring', () => {
    act(() => root.render(view(on)));
    expect(host.querySelectorAll('.or-ripples > i')).toHaveLength(3);
    expect($('.or-halo')).toBeNull();
  });

  it('dock: रास्ता · कॉल · मैसेज · SOS; SOS works while OFF, the others first open "before you start"', () => {
    act(() => root.render(view(off)));
    const items = [...host.querySelectorAll('.o-dock button')].map((b) => b.textContent?.trim());
    expect(items).toEqual(['रास्ता', 'कॉल', 'मैसेज', 'SOS']);
    click($('.o-dock-sos'));
    expect(say).toHaveBeenCalledWith('emergency');
    click(host.querySelectorAll('.o-dock button')[0]);
    expect($('.o-sheet')?.textContent).toContain('शुरू करने से पहले');
  });

  it('OFF → the switch opens "before you start"; चालू करें starts; ON → the switch stops in place', () => {
    act(() => root.render(view(off)));
    click($('.o-switch'));
    expect($('.o-sheet')).not.toBeNull();
    expect(host.querySelectorAll('.o-sheet .o-mc')).toHaveLength(6); // 4 languages + bike / car, morph capsules
    click([...host.querySelectorAll('.o-sheet button')].find((b) => b.textContent?.includes('चालू करें')) ?? null);
    expect(start).toHaveBeenCalledTimes(1);
    expect($('.o-sheet')).toBeNull();

    act(() => root.render(view(on)));
    click($('.o-switch'));
    expect(stop).toHaveBeenCalledTimes(1);
    expect($('.o-sheet')).toBeNull(); // no sheet when switching OFF
  });

  it('☰ menu grows out of ☰ and stays on screen while it shrinks back (650 ms), then it is gone', () => {
    act(() => root.render(view(off)));
    click($('.o-menu-btn'));
    const menu = $('nav.o-menu');
    expect(menu?.className).toContain('o-m2');
    expect(menu?.className).not.toContain('closing');
    click(menu!.querySelector('.o-menu-head .o-round'));
    expect($('nav.o-menu')?.className).toContain('closing');
    act(() => { vi.advanceTimersByTime(640); });
    expect($('nav.o-menu')).not.toBeNull();
    act(() => { vi.advanceTimersByTime(20); });
    expect($('nav.o-menu')).toBeNull();
  });

  it('a second close while the menu is closing does nothing twice; it opens again afterwards', () => {
    act(() => root.render(view(off)));
    click($('.o-menu-btn'));
    const x = $('.o-menu-head .o-round');
    click(x); click(x);
    act(() => { vi.advanceTimersByTime(700); });
    expect($('nav.o-menu')).toBeNull();
    click($('.o-menu-btn'));
    expect($('nav.o-menu')?.className).not.toContain('closing');
  });
});
