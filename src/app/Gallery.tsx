/**
 * A look at every Android screen without a phone or a server: open the website with ?gallery=<screen>[&theme=dark]
 * (e.g. ?gallery=sos). Sample data only; nothing here is part of the app's flow.
 */
import type { Snapshot } from '../core/driveController';
import type { Ui } from '../core/types';
import { DEFAULTS, type Settings, type UiLang } from '../data/settings';
import { CrashCheck, HomeView, IncomingCall, SosCountdown, SosPeople } from './AppHome';
import './app.css';

const base: Snapshot = {
  state: 'idle', active: false, heard: '', partial: '', reply: '', action: null, ui: null, blocked: false, notice: '',
  providerName: '', engineUsed: '', understoodBy: '', awake: false, noise: 'quiet', pending: null,
};
const ui = (u: Partial<Ui>): Ui => ({ screen: 'listening', highlight: null, status: 'सुन रहा हूँ', card: null, handoff: null, try_saying: [], tries: null, ...u });
const card = { icon: 'maps' as const, title: 'शिवाजीनगर', subtitle: 'पुणे · बाइक · 12 मिनट', question: 'शिवाजीनगर चलें?', hint: 'हाँ या ना बोलिए', yes: 'हाँ', no: 'ना' };

const SNAPS: Record<string, Snapshot> = {
  off: base,
  listening: { ...base, active: true, state: 'listening', heard: 'मुझे शिवाजीनगर जाना है', ui: ui({ highlight: 'शिवाजीनगर' }), noise: 'loud' },
  confirm: { ...base, active: true, state: 'listening', heard: 'मुझे शिवाजीनगर जाना है', pending: 'directions', ui: ui({ screen: 'confirm', card }) },
  handoff: {
    ...base, active: true, state: 'speaking', heard: 'हाँ',
    action: { type: 'directions', label: 'Shivajinagar', web_url: '', android_uri: '' },
    ui: ui({ screen: 'handoff', handoff: { icon: 'maps', title: 'रास्ता शुरू कर रहा हूँ', subtitle: 'Google Maps खुल रहा है', button: 'Maps खोलें', hint: 'Maps नहीं खुला तो दबाइए' } }),
  },
  unclear: { ...base, active: true, state: 'listening', heard: 'वो वाला खोलो', ui: ui({ screen: 'unclear', status: 'फिर से बोलिए', try_saying: ['शिवाजीनगर जाना है', 'Rahul को कॉल करो', 'पास में पेट्रोल पंप'] }) },
};

// English sample data for ?gallery=<screen>&lang=en (same screens, English words)
const uiEn = (u: Partial<Ui>): Ui => ui({ status: 'Listening', ...u });
const cardEn = { icon: 'maps' as const, title: 'Shivajinagar', subtitle: 'Bengaluru · bike · 12 min', question: 'Go to Shivajinagar?', hint: 'Say yes or no', yes: 'Yes', no: 'No' };
const SNAPS_EN: Record<string, Snapshot> = {
  off: base,
  listening: { ...base, active: true, state: 'listening', heard: 'Take me to Shivajinagar', ui: uiEn({ highlight: 'Shivajinagar' }), noise: 'loud' },
  confirm: { ...base, active: true, state: 'listening', heard: 'Take me to Shivajinagar', pending: 'directions', ui: uiEn({ screen: 'confirm', card: cardEn }) },
  handoff: {
    ...base, active: true, state: 'speaking', heard: 'Yes',
    action: { type: 'directions', label: 'Shivajinagar', web_url: '', android_uri: '' },
    ui: uiEn({ screen: 'handoff', handoff: { icon: 'maps', title: 'Starting the route', subtitle: 'Opening Google Maps', button: 'Open Maps', hint: "Tap if Maps didn't open" } }),
  },
  unclear: { ...base, active: true, state: 'listening', heard: 'open that one', ui: uiEn({ screen: 'unclear', status: 'Say that again', try_saying: ['Take me to Shivajinagar', 'Call Rahul', 'Petrol pump near me'] }) },
};

export default function Gallery({ name, theme, width, lang = 'hi' }: { name: string; theme: 'light' | 'dark'; width?: number; lang?: UiLang }) {
  const settings: Settings = { ...DEFAULTS, lang, theme,
    emergencyContacts: [{ name: 'Aai', phone: '+919800041230' }, { name: 'Vishal', phone: '+919800055501' }] };
  const noop = () => undefined;
  const say = noop;
  const home = { settings, offline: false, noisy: false, onStart: noop, onStop: noop, onSay: noop, onToggleTheme: noop,
    onChange: noop, onExit: noop, onBluetooth: noop, onRemoveEmergency: noop, onSetup: noop } as const;
  const en = lang === 'en', C = en ? cardEn : card, SN = en ? SNAPS_EN : SNAPS;
  let screen;
  if (name === 'incoming' || name === 'unknown') {
    screen = name === 'incoming'
      ? <IncomingCall card={{ ...C, icon: 'call', title: 'Rahul Sharma', subtitle: '98xxx 12345' }} known lang={lang} say={say} />
      : <IncomingCall card={{ ...C, icon: 'call', title: '98xxx 77881', subtitle: '98xxx 77881' }} known={false} lang={lang} say={say} />;
  } else if (name === 'sos') {
    screen = <SosCountdown card={{ ...C, icon: 'call', title: 'Emergency SOS', yes: en ? 'Yes' : 'हाँ', no: en ? 'No' : 'ना' }} seconds={8} people={settings.emergencyContacts} lang={lang} say={say} />;
  } else if (name === 'crash') {
    screen = <CrashCheck card={{ ...C, icon: 'call', yes: en ? "I'm okay" : 'ठीक हूँ', no: en ? 'Help' : 'मदद' }} seconds={20} lang={lang} say={say} />;
  } else if (name === 'safety') {
    screen = (
      <>
        <HomeView {...home} snap={base} headset={null} />
        <SosPeople settings={settings} onChange={noop} onBack={noop} onSetup={noop} />
      </>
    );
  } else if (name === 'menu' || name === 'start') {
    // ?gallery=menu: the ☰ side menu; ?gallery=start: "before you start" after ON
    screen = <HomeView {...home} snap={base} openPanel={name}
      headset={{ connected: true, hasMic: true, active: false, route: 'bluetooth', name: 'Helmet' }} />;
  } else if (name === 'on') {
    // ON, nothing said yet: "“Orion” बोलिए, फिर काम बताइए"
    screen = <HomeView {...home} snap={{ ...base, active: true, state: 'listening', ui: ui({}) }} headset={null} />;
  } else {
    screen = (
      <HomeView {...home} snap={SN[name] ?? base}
        headset={name === 'off' ? null : { connected: true, hasMic: true, active: true, route: 'bluetooth', name: 'Helmet' }} />
    );
  }
  // width: draw the phone at e.g. 412 px inside a wider window (fixed sheets stay inside it: transform)
  const frame = width ? { width, height: '100dvh', overflow: 'hidden', transform: 'translateZ(0)' } : undefined;
  return <div className="ds-app" data-theme={theme} lang={lang} style={frame}>{screen}</div>;
}
