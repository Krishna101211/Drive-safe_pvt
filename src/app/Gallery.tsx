/**
 * A look at every Android screen without a phone or a server: open the website with ?gallery=<screen>[&theme=dark]
 * (e.g. ?gallery=sos). Sample data only; nothing here is part of the app's flow.
 */
import type { Snapshot } from '../core/driveController';
import type { Ui } from '../core/types';
import { DEFAULTS, type Settings } from '../data/settings';
import { CrashCheck, HomeView, IncomingCall, SafetySheet, SosCountdown } from './AppHome';
import './app.css';

const base: Snapshot = {
  state: 'idle', active: false, heard: '', partial: '', reply: '', action: null, ui: null, blocked: false, notice: '',
  providerName: '', engineUsed: '', understoodBy: '', awake: false, noise: 'quiet', pending: null,
};
const ui = (u: Partial<Ui>): Ui => ({ screen: 'listening', highlight: null, status: 'सुन रहा हूँ', card: null, handoff: null, try_saying: [], tries: null, ...u });
const card = { icon: 'maps' as const, title: 'शिवाजीनगर', subtitle: 'पुणे · बाइक · 12 मिनट', question: 'शिवाजीनगर चलें?', hint: 'हाँ या ना बोलिए', yes: 'हाँ', no: 'ना' };

const SNAPS: Record<string, Snapshot> = {
  off: base,
  listening: { ...base, active: true, state: 'listening', heard: 'मुझे शिवाजीनगर जाना है', ui: ui({ highlight: 'शिवाजीनगर' }), noise: 'noisy' },
  confirm: { ...base, active: true, state: 'listening', heard: 'मुझे शिवाजीनगर जाना है', pending: 'directions', ui: ui({ screen: 'confirm', card }) },
  handoff: {
    ...base, active: true, state: 'speaking', heard: 'हाँ',
    action: { type: 'directions', label: 'Shivajinagar', web_url: '', android_uri: '' },
    ui: ui({ screen: 'handoff', handoff: { icon: 'maps', title: 'रास्ता शुरू कर रहा हूँ', subtitle: 'Google Maps खुल रहा है', button: 'Maps खोलें', hint: 'Maps नहीं खुला तो दबाइए' } }),
  },
  unclear: { ...base, active: true, state: 'listening', heard: 'वो वाला खोलो', ui: ui({ screen: 'unclear', status: 'फिर से बोलिए', try_saying: ['शिवाजीनगर जाना है', 'Rahul को कॉल करो', 'पास में पेट्रोल पंप'] }) },
};

export default function Gallery({ name, theme, width }: { name: string; theme: 'light' | 'dark'; width?: number }) {
  const settings: Settings = { ...DEFAULTS, theme, emergencyContacts: [{ name: 'Aai', phone: '+919800041230' }, { name: 'Vishal', phone: '+919800055501' }] };
  const noop = () => undefined;
  const say = noop;
  let screen;
  if (name === 'incoming' || name === 'unknown') {
    screen = name === 'incoming'
      ? <IncomingCall card={{ ...card, icon: 'call', title: 'Rahul Sharma', subtitle: '98xxx 12345' }} known lang="hi" say={say} />
      : <IncomingCall card={{ ...card, icon: 'call', title: '98xxx 77881', subtitle: '98xxx 77881' }} known={false} lang="hi" say={say} />;
  } else if (name === 'sos') {
    screen = <SosCountdown card={{ ...card, icon: 'call', title: 'Emergency SOS', yes: 'हाँ', no: 'ना' }} seconds={8} people={settings.emergencyContacts} lang="hi" say={say} />;
  } else if (name === 'crash') {
    screen = <CrashCheck card={{ ...card, icon: 'call', yes: 'ठीक हूँ', no: 'मदद' }} seconds={20} lang="hi" say={say} />;
  } else if (name === 'safety') {
    screen = (
      <>
        <HomeView settings={settings} snap={base} offline={false} headset={null} noisy={false} onToggle={noop} onSay={noop}
          onToggleTheme={noop} onRemoveEmergency={noop} onSetup={noop} />
        <SafetySheet lang="hi" people={settings.emergencyContacts} onRemove={noop} onSetup={noop} onClose={noop} />
      </>
    );
  } else {
    screen = (
      <HomeView settings={settings} snap={SNAPS[name] ?? base} offline={false} noisy={false}
        headset={name === 'off' ? null : { connected: true, hasMic: true, active: true, route: 'bluetooth', name: 'Helmet' }}
        onToggle={noop} onSay={noop} onToggleTheme={noop} onRemoveEmergency={noop} onSetup={noop} />
    );
  }
  // width: draw the phone at e.g. 412 px inside a wider window (fixed sheets stay inside it: transform)
  const frame = width ? { width, height: '100dvh', overflow: 'hidden', transform: 'translateZ(0)' } : undefined;
  return <div className="ds-app" data-theme={theme} lang="hi" style={frame}>{screen}</div>;
}
