import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { getSetup, pickApiBase, postSetupAnswer, type SetupStep } from '../api/client';
import type { Contact, Lang } from '../core/types';
import type { Settings, UiLang } from '../data/settings';
import { DriveSafeNative, isNative, type HeadsetState } from '../native/DriveSafeNative';
import { canDrawOverlays, micGranted, requestOverlay } from '../platform/android';
import { NativeCloudSpeechProvider } from '../speech/NativeCloudSpeechProvider';
import { NativeSpeechProvider } from '../speech/NativeSpeechProvider';
import { SpeechError } from '../speech/SpeechProvider';
import { Back, Bike, Car, Check, Headset, Layers, Message, Mic, People, Pin, Plus, Search, Shield, Speaker } from '../ui/lineIcons';
import { Brand, Glow, OrionSphere, Sky, WithOrion, type GlowTone } from './orion';
import { contactsAllowed } from './contacts';
import { cityLabel, copy, LANG_NAME } from './copy';
import { dialEmergency, EMERGENCY_NUMBERS, numberLabel } from './emergencyNumbers';
import { Avatar, StepDots } from './glass';
import { syncEmergencyContacts } from './safety';
import { useBackButton } from './useBack';
import { KeyPhrases } from './HelpScreen';
import { createAppSpeaker } from './voice';

type Props = { settings: Settings; onChange: (s: Settings) => void; onDone: () => void };
type StepId = 'welcome' | 'permissions' | 'language' | 'vehicle' | 'city' | 'emergency' | 'done' | 'mic' | 'overlay';
type Step = Omit<SetupStep, 'id' | 'input'> & { id: StepId; input: SetupStep['input'] | 'emergency' };

const asLang = (v: string): UiLang => (v === 'en' || v === 'mr' || v === 'kn' ? v : 'hi');

/** Screen 1 (design A01): DriveSafe says hello. Local: shown before the server is even asked. */
const WELCOME: Step = { id: 'welcome', input: 'none', question: '', question_en: '', chips: [] };
/** Screen 2 (A02, team decision 28 Nov): every permission at once, so nothing interrupts the ride later. */
const PERMISSIONS: Step = { id: 'permissions', input: 'permission', question: '', question_en: '', chips: [] };
const PERM_SAY: Record<UiLang, string> = {
  hi: 'रास्ता, कॉल और मैसेज के लिए मुझे माइक, कॉन्टैक्ट्स, कॉल, SMS, लोकेशन और ऊपर दिखने की अनुमति चाहिए। सब अनुमति दें दबाइए।',
  mr: 'रस्ता, कॉल आणि मेसेजसाठी मला माइक, कॉन्टॅक्ट्स, कॉल, SMS, लोकेशन आणि वर दिसण्याची परवानगी हवी. सगळ्या परवानग्या द्या दाबा.',
  en: 'For routes, calls and messages I need the mic, contacts, calls, SMS, location and to show over Maps. Tap Allow all.',
  kn: 'ದಾರಿ, ಕಾಲ್ ಮತ್ತು ಮೆಸೇಜ್‌ಗೆ ನನಗೆ ಮೈಕ್, ಕಾಂಟ್ಯಾಕ್ಟ್ಸ್, ಕಾಲ್, SMS, ಲೊಕೇಶನ್ ಮತ್ತು ಮ್ಯಾಪ್ ಮೇಲೆ ಕಾಣಿಸುವ ಅನುಮತಿ ಬೇಕು. ಎಲ್ಲಾ ಅನುಮತಿ ಕೊಡಿ ಒತ್ತಿ.',
};
/** Screen 6 (A06): emergency contacts, just before "All set". Up to three, kept on the phone only. */
const MAX_EMERGENCY = 3;
const EMERGENCY_SAY: Record<UiLang, string> = {
  hi: 'मुसीबत में किसे बुलाऊँ? तीन तक लोग चुनिए। SOS में इन्हें आपकी लोकेशन और कॉल जाएगी।',
  mr: 'अडचणीत कोणाला बोलवू? तीन जणांपर्यंत निवडा. SOS मध्ये त्यांना तुमचं लोकेशन आणि कॉल जाईल.',
  en: 'Who should I call in an emergency? Choose up to three. In an SOS they get your location and a call.',
  kn: 'ತೊಂದರೆಯಲ್ಲಿ ಯಾರನ್ನು ಕರೆಯಲಿ? ಮೂರು ಜನರವರೆಗೆ ಆಯ್ಕೆ ಮಾಡಿ. SOS ಆದಾಗ ಅವರಿಗೆ ನಿಮ್ಮ ಲೊಕೇಶನ್ ಮತ್ತು ಕಾಲ್ ಹೋಗುತ್ತೆ.',
};
const EMERGENCY: Step = { id: 'emergency', input: 'emergency', question: '', question_en: '', chips: [] };

/** Speech -> text for setup: Sarvam through our server (best for Hindi), the phone's recogniser if that fails. */
async function hear(lang: Lang, signal: AbortSignal): Promise<string> {
  try {
    return (await new NativeCloudSpeechProvider().listen(lang, signal)).text;
  } catch (e) {
    if (e instanceof SpeechError && e.code === 'provider-failed') return (await new NativeSpeechProvider().listen(lang, signal)).text;
    throw e;
  }
}

/** Header of the setup screens: back (in a glass circle), the step dots, and room on the right. */
function SetupHead({ at, of, onBack, back }: { at: number; of: number; onBack?: () => void; back: string }) {
  return (
    <header className={'o-head ' + (onBack ? 'o-head-split' : 'o-head-center')}>
      {onBack ? <button type="button" className="o-round o-glass" onClick={onBack} aria-label={back}><Back /></button> : null}
      <StepDots at={at} of={of} />
      {onBack ? <span className="o-spacer" /> : null}
    </header>
  );
}

/** The small listening orb at the bottom of a question screen: "सुन रहा हूँ… बोलिए “बाइक”". */
function ListenRow({ on, text }: { on: boolean; text: string }) {
  return (
    <div className="o-listen" aria-live="polite">
      <OrionSphere size="60px" mood={on ? 'on' : 'idle'} />
      <p>{text}</p>
    </div>
  );
}

/** A06: three slots, search by typing or by voice, and the national numbers that are always one tap away. */
export function EmergencyPicker({ lang, chosen, onChange }: { lang: UiLang; chosen: Contact[]; onChange: (list: Contact[]) => void }) {
  const c = copy(lang);
  const [all, setAll] = useState<Contact[] | null>(null);       // first 200 (favourites first): the list before searching
  const [found, setFound] = useState<Contact[] | null>(null);   // search results from ALL contacts on the phone
  const [query, setQuery] = useState('');
  const [hearing, setHearing] = useState(false);
  useEffect(() => {
    void DriveSafeNative.loadContacts()
      .then((r) => { contactsAllowed(r.granted); setAll(r.granted ? r.contacts : []); })
      .catch(() => setAll([]));
  }, []);
  // search the phone's whole address book; a spoken name may come with a Hindi / Marathi ending ("विशालला"),
  // so it is searched without it too
  useEffect(() => {
    const q = query.trim();
    if (!q) { setFound(null); return; }
    let live = true;
    const t = setTimeout(() => {
      const variants = Array.from(new Set([q, q.replace(/(ला|ना|को|कडे|ji|जी|sir|सर)$/iu, '').trim()])).filter(Boolean);
      void Promise.all(variants.map((v) => DriveSafeNative.searchContacts({ query: v }).then((r) => r.contacts).catch(() => [])))
        .then((lists) => {
          if (!live) return;
          const seen = new Set<string>();
          setFound(lists.flat().filter((x) => !seen.has(x.phone) && seen.add(x.phone)));
        });
    }, 250);
    return () => { live = false; clearTimeout(t); };
  }, [query]);
  const picked = (p: Contact) => chosen.some((x) => x.phone === p.phone);
  const toggle = (p: Contact) => {
    const list = picked(p) ? chosen.filter((x) => x.phone !== p.phone)
      : chosen.length >= MAX_EMERGENCY ? chosen : [...chosen, { name: p.name, phone: p.phone }];
    onChange(list);
    syncEmergencyContacts(list); // the phone's own copy: an SOS must work even with no server
  };
  const sayName = async () => {
    const ctrl = new AbortController();
    setHearing(true);
    try { setQuery((await hear(lang, ctrl.signal)).replace(/[।.?!,]/g, '').trim()); } catch { /* nothing heard */ }
    setHearing(false);
  };
  const shown = (query.trim() ? found ?? [] : all ?? []).slice(0, 40);
  return (
    <>
      <div className="o-slots o-glass" aria-label={c.sosPeople}>
        {Array.from({ length: MAX_EMERGENCY }, (_, n) => {
          const p = chosen[n];
          return p ? (
            <button key={p.phone} type="button" className="o-slot" onClick={() => toggle(p)} aria-label={`${c.remove} ${p.name}`}>
              <Avatar name={p.name} i={n} />
              <span className="o-slot-name">{p.name}</span>
            </button>
          ) : (
            <div key={`empty-${n}`} className="o-slot">
              <span className="o-slot-empty"><Plus size={24} /></span>
              <span className="o-slot-name" style={{ color: 'var(--muted)' }}>{c.empty}</span>
            </div>
          );
        })}
      </div>
      <div className="o-search">
        <label className="o-soft">
          <Search size={20} />
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder={c.searchName} aria-label={c.searchName} />
        </label>
        <button type="button" className="o-mic" onClick={() => void sayName()} disabled={hearing} aria-label={c.sayName}>
          <Mic size={24} />
        </button>
      </div>
      {hearing && <p className="o-note" role="status">{c.listening}</p>}
      {all === null && <p className="o-note">{c.loading}</p>}
      {all !== null && all.length === 0 && !query.trim() && <p className="o-note">{c.noContacts}</p>}
      {query.trim() && found !== null && found.length === 0 && <p className="o-note">“{query}” · {c.notFound}</p>}
      <ul className="o-results">
        {shown.map((p) => (
          <li key={p.phone}>
            <button type="button" className={'o-result o-soft' + (picked(p) ? ' on' : '')} onClick={() => toggle(p)}
              disabled={!picked(p) && chosen.length >= MAX_EMERGENCY} aria-pressed={picked(p)}>
              <span><b>{p.name}</b><small>{p.phone}</small></span>
              <span className="o-add">{picked(p) ? <Check size={22} stroke={2.8} /> : <Plus size={22} />}</span>
            </button>
          </li>
        ))}
      </ul>
      <p className="o-label">{c.oneTap}</p>
      <div className="o-numbers">
        {EMERGENCY_NUMBERS.map((n) => (
          <button key={n.number} type="button" className="o-number" onClick={() => dialEmergency(n.number)} aria-label={`${n.number} ${n.en}`}>
            <b>{n.number}</b><span>{numberLabel(n, lang)}</span>
          </button>
        ))}
      </div>
    </>
  );
}

/**
 * First-time setup (design A01–A07): one question per screen, asked out loud in Sarvam's voice; the rider answers by
 * voice or by tapping. The backend understands the answers (GET /api/v1/setup, POST /api/v1/setup/answer).
 */
export default function AppSetup({ settings, onChange, onDone }: Props) {
  const [steps, setSteps] = useState<Step[] | null>(null);
  const [offline, setOffline] = useState(false);
  // ?app&step=N (browser only): open setup at screen N to check the design
  const [i, setI] = useState(() => (isNative() ? 0 : Number(new URLSearchParams(location.search).get('step')) || 0));
  const [chosen, setChosen] = useState<string | null>(null); // the answer just given: shown, then the next screen
  const [listening, setListening] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [again, setAgain] = useState(0); // "दूसरा" city: ask for the name again
  const [overlayOk, setOverlayOk] = useState(false);
  const [micOk, setMicOk] = useState(false);
  const [allowed, setAllowed] = useState(false);
  const micRef = useRef(false);
  micRef.current = micOk;
  const settingsRef = useRef(settings);
  settingsRef.current = settings;
  const voice = useMemo(() => createAppSpeaker(() => true), []);
  const c = copy(settings.lang);

  const load = useCallback(async (lang: UiLang) => {
    await pickApiBase();
    const s = await getSetup(lang, 'android');
    setOffline(!s);
    if (!s) return;
    // the server's own mic / "stay on top" steps are covered by the permissions screen
    const rest = (s as Step[]).filter((x) => x.id !== 'mic' && x.id !== 'overlay');
    const done = rest.findIndex((x) => x.id === 'done');
    if (done >= 0) rest.splice(done, 0, EMERGENCY);
    setSteps([WELCOME, PERMISSIONS, ...rest]);
  }, []);
  useEffect(() => {
    void load(settings.lang);
    void micGranted().then(setMicOk);
    void canDrawOverlays().then(setOverlayOk);
  }, [load]); // eslint-disable-line react-hooks/exhaustive-deps

  const step = steps?.[i];
  const stepCount = useRef(0);
  stepCount.current = steps?.length ?? 0;
  const next = useCallback(() => { setChosen(null); setI((n) => Math.min(n + 1, Math.max(stepCount.current - 1, 0))); }, []);
  const prev = useCallback(() => { setChosen(null); setI((n) => Math.max(0, n - 1)); }, []);
  useBackButton(() => { if (i === 0) return false; prev(); return true; });

  const chooseLang = useCallback((lang: UiLang) => {
    onChange({ ...settingsRef.current, lang });
    setChosen(lang);
    void load(lang).then(() => setTimeout(next, 650));
  }, [load, next, onChange]);

  /** One tap: microphone, contacts, calls, SMS, location (Android's dialogs one after another), then "display over other apps". */
  const allowAll = useCallback(async () => {
    try {
      const r = await DriveSafeNative.requestAll();
      setMicOk(r.microphone);
      contactsAllowed(r.contacts);
    } catch { /* keep going: each feature asks again when it is used */ }
    const ok = (await canDrawOverlays()) || (await requestOverlay());
    setOverlayOk(ok);
    setAllowed(true);
    setChosen('allowed');
    setTimeout(next, 800);
  }, [next]);

  /** The server understands the answer (voice or tap); the choice lights up, then the next screen. */
  const answer = useCallback(async (id: 'language' | 'vehicle' | 'city', text: string): Promise<boolean> => {
    try {
      const r = await postSetupAnswer(id, text, settingsRef.current.lang);
      if (!r.ok || !r.value) return false;
      const s = settingsRef.current;
      if (id === 'language') { chooseLang(asLang(r.value)); return true; }
      if (id === 'vehicle') onChange({ ...s, vehicle: r.value === 'car' ? 'car' : 'bike' });
      if (id === 'city') onChange({ ...s, city: r.value });
      setChosen(r.value);
      setTimeout(next, 800);
      return true;
    } catch {
      return false;
    }
  }, [chooseLang, next, onChange]);

  // the conversation: say the question, then listen for the answer (two tries). Taps work at any moment.
  useEffect(() => {
    if (!step || chosen) return;
    const ctrl = new AbortController();
    const lang = settingsRef.current.lang;
    const say = step.id === 'welcome' ? copy(lang).welcomeSay : step.id === 'permissions' ? PERM_SAY[lang]
      : step.id === 'emergency' ? EMERGENCY_SAY[lang] : again && step.id === 'city' ? copy(lang).citySayName : step.question;
    const canListen = step.input === 'voice' || (step.id === 'language' && micRef.current);
    void (async () => {
      setSpeaking(true);
      await voice.speak(say, lang);
      setSpeaking(false);
      if (!canListen || ctrl.signal.aborted) return;
      for (let tries = 0; tries < 2 && !ctrl.signal.aborted; tries++) {
        setListening(true);
        try {
          const text = await hear(settingsRef.current.lang, ctrl.signal);
          setListening(false);
          if (await answer(step.id as 'language' | 'vehicle' | 'city', text)) return;
        } catch {
          if (ctrl.signal.aborted) return;
        } finally {
          setListening(false);
        }
      }
    })();
    return () => { ctrl.abort(); voice.cancel(); setListening(false); setSpeaking(false); };
  }, [step?.id, steps, chosen, again]); // eslint-disable-line react-hooks/exhaustive-deps

  // A Bluetooth headset / helmet: setup already hears through its mic (and speaks into it), like the ride.
  const [headset, setHeadset] = useState<HeadsetState | null>(null);
  useEffect(() => {
    if (!isNative()) return;
    void DriveSafeNative.headsetMicStart().then(setHeadset).catch(() => undefined);
    const sub = DriveSafeNative.addListener('headset', (h) => setHeadset(h));
    return () => {
      void sub.then((h) => h.remove());
      void DriveSafeNative.headsetMicStop().catch(() => undefined);
    };
  }, []);

  const of = steps?.length ?? 7;
  const head = <SetupHead at={i} of={of} back={c.back} onBack={i > 0 ? prev : undefined} />;

  if (offline || !step) {
    return (
      <main className="scr">
        <Sky />
        <SetupHead at={0} of={of} back={c.back} />
        <div className="scr-body scr-center">
          <OrionSphere size="min(46vw, 24dvh, 180px)" mood={offline ? 'unclear' : 'on'} />
          {offline ? <><h1 className="o-big">{c.offline}</h1><p className="o-line">{c.offlineLine}</p></> : <p className="o-line">{c.loading}</p>}
        </div>
        {offline && (
          <footer className="scr-foot">
            <button type="button" className="o-btn o-btn-main" onClick={() => void load(settings.lang)}>{c.retry}</button>
            <button type="button" className="o-btn o-glass" onClick={onDone}>{c.skip}</button>
          </footer>
        )}
      </main>
    );
  }

  const titles = (title: string, line: string) => (
    <div className="o-titles"><h1>{title}</h1><p>{line}</p></div>
  );

  /* 1 · Welcome (design AN-01) */
  if (step.id === 'welcome') {
    return (
      <main className="scr">
        <Sky constellation="welcome" />
        <header className="o-head o-head-center"><Brand size="l" /></header>
        <div className="scr-body scr-center g-enter" key={step.id} style={{ gap: 26 }}>
          <OrionSphere size="min(52vw, 26dvh, 210px)" mood="idle" />
          <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
            <h1 className="o-welcome-title"><WithOrion text={c.welcomeTitle} /></h1>
            <p className="o-welcome-line">{c.welcomeLine}</p>
          </div>
          {speaking && <span className="o-speaking o-glass"><Speaker size={20} /> {c.speaking}</span>}
        </div>
        <footer className="scr-foot">
          <button type="button" className="o-btn o-btn-main" onClick={next}>{c.start}</button>
        </footer>
      </main>
    );
  }

  /* 2 · Permissions (AN-S2) */
  if (step.id === 'permissions') {
    const rows: { tone: GlowTone; icon: ReactNode; label: string; ok: boolean }[] = [
      { tone: 'sky', icon: <Mic size={24} />, label: c.permMic, ok: micOk },
      { tone: 'green', icon: <People size={24} />, label: c.permCalls, ok: allowed },
      { tone: 'amber', icon: <Message size={24} />, label: c.permSms, ok: allowed },
      { tone: 'red', icon: <Pin size={24} />, label: c.permLocation, ok: allowed },
      { tone: 'violet', icon: <Layers size={24} />, label: c.permOverlay, ok: overlayOk },
      { tone: 'indigo', icon: <Headset size={24} />, label: c.headset, ok: !!headset?.connected },
    ];
    return (
      <main className="scr">
        <Sky />
        {head}
        <div className="scr-body g-enter" key={step.id}>
          {titles(c.permTitle, c.permLine)}
          <ul className="o-perm-list o-stagger">
            {rows.map((r) => (
              <li key={r.label} className="o-perm o-glass">
                <Glow tone={r.tone}>{r.icon}</Glow>
                <b>{r.label}</b>
                {r.ok && <span aria-label={c.allowed} style={{ display: 'flex' }}><Glow tone="green"><Check size={22} stroke={2.8} /></Glow></span>}
              </li>
            ))}
          </ul>
        </div>
        <footer className="scr-foot">
          <p className="o-hint o-hint-green"><Shield size={20} /> {c.permPromise}</p>
          <button type="button" className="o-btn o-btn-main" onClick={() => void allowAll()} disabled={chosen === 'allowed'}>
            <Check size={24} stroke={2.6} /> {chosen === 'allowed' ? c.allowed : c.allowAll}
          </button>
        </footer>
      </main>
    );
  }

  /* 3 · Language (AN-S3) */
  if (step.id === 'language') {
    return (
      <main className="scr">
        <Sky />
        {head}
        <div className="scr-body g-enter" key={step.id}>
          {titles(c.langTitle, c.langLine)}
          <div className="o-choice-list o-stagger">
            {(step.chips.length ? step.chips : [{ value: 'hi', label: 'हिन्दी' }, { value: 'mr', label: 'मराठी' }, { value: 'kn', label: 'ಕನ್ನಡ' },
              { value: 'en', label: 'English' }]).map((ch) => {
              const on = settings.lang === ch.value;
              return (
                <button key={ch.value} type="button" className={'o-choice' + (on ? ' on' : ' o-glass')} aria-pressed={on}
                  onClick={() => chooseLang(asLang(ch.value))} lang={ch.value}>
                  <span className="o-letter">{ch.value === 'en' ? 'A' : ch.value === 'mr' ? 'म' : ch.value === 'kn' ? 'ಕ' : 'अ'}</span>
                  <span>{LANG_NAME[asLang(ch.value)]}</span>
                  {on && <span className="o-tick"><Check size={18} stroke={3} /></span>}
                </button>
              );
            })}
          </div>
        </div>
        <footer className="scr-foot">
          <ListenRow on={listening} text={listening ? c.listening : c.langSay} />
        </footer>
      </main>
    );
  }

  /* 4 · Bike or car (AN-S4) */
  if (step.id === 'vehicle') {
    const opts: { value: string; label: string; tone: GlowTone; icon: ReactNode }[] = [
      { value: 'bike', label: c.bike, tone: 'sky', icon: <Bike size={72} stroke={2} /> },
      { value: 'car', label: c.car, tone: 'amber', icon: <Car size={72} stroke={2} /> },
    ];
    return (
      <main className="scr">
        <Sky />
        {head}
        <div className="scr-body g-enter" key={step.id}>
          {titles(c.vehicleTitle, c.vehicleLine)}
          <div className="o-cards o-stagger">
            {opts.map((o) => {
              const on = (chosen ?? settings.vehicle) === o.value;
              return (
                <button key={o.value} type="button" className={'o-card' + (on ? ' on' : ' o-glass')} aria-pressed={on}
                  onClick={() => void answer('vehicle', o.value)}>
                  <Glow tone={o.tone}>{o.icon}</Glow>
                  {o.label}
                </button>
              );
            })}
          </div>
        </div>
        <footer className="scr-foot">
          <ListenRow on={listening} text={c.vehicleSay} />
        </footer>
      </main>
    );
  }

  /* 5 · City (AN-S5) */
  if (step.id === 'city') {
    return (
      <main className="scr">
        <Sky />
        {head}
        <div className="scr-body g-enter" key={step.id}>
          {titles(c.cityTitle, again ? c.citySayName : c.cityLine)}
          <div className="o-city-grid o-stagger">
            {step.chips.map((ch) => {
              const other = ch.value === 'other';
              const on = !other && (chosen ?? settings.city) === ch.value;
              return (
                <button key={ch.value} type="button" className={'o-city' + (on ? ' on' : ' o-glass')} aria-pressed={on}
                  onClick={() => { if (other) { setChosen(null); setAgain((n) => n + 1); return; } void answer('city', ch.value); }}>
                  {on && <Pin size={20} />}
                  {other && <Plus size={20} stroke={2.4} />}
                  {other ? c.other : cityLabel(ch.value, settings.lang)}
                </button>
              );
            })}
          </div>
          {chosen && !step.chips.some((ch) => ch.value === chosen) && (
            <p className="o-chosen o-glass"><Check size={18} stroke={3} /> {cityLabel(chosen, settings.lang)}</p>
          )}
        </div>
        <footer className="scr-foot">
          <ListenRow on={listening} text={c.listening} />
          {again > 0 && !listening && <button type="button" className="o-btn o-glass" onClick={next}>{c.later}</button>}
        </footer>
      </main>
    );
  }

  /* 6 · SOS contacts (AN-S6) */
  if (step.id === 'emergency') {
    const list = settings.emergencyContacts ?? [];
    return (
      <main className="scr">
        <Sky />
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <div className="o-titles"><h1 style={{ fontSize: 28 }}>{c.sosTitle}</h1><p>{c.sosLine}</p></div>
          <EmergencyPicker lang={settings.lang} chosen={list}
            onChange={(l) => onChange({ ...settingsRef.current, emergencyContacts: l })} />
        </div>
        <footer className="scr-foot">
          <div className="o-pair o-pair-wide">
            <button type="button" className="o-btn o-glass" onClick={next}>{c.later}</button>
            <button type="button" className="o-btn o-btn-main" onClick={next} disabled={list.length === 0}>{c.next}</button>
          </div>
        </footer>
      </main>
    );
  }

  /* 7 · All set (AN-S7) */
  const sos = (settings.emergencyContacts ?? []).length;
  return (
    <main className="scr">
      <Sky />
      <header className="o-head o-head-center"><StepDots at={i} of={of} /></header>
      <div className="scr-body scr-center g-enter" key={step.id} style={{ gap: 22 }}>
        <div style={{ position: 'relative' }}>
          <OrionSphere size="min(50vw, 25dvh, 200px)" mood="done">
            <span className="o-badge"><Check size={28} stroke={3} /></span>
          </OrionSphere>
        </div>
        <div>
          <h1 className="o-big" style={{ fontSize: 'clamp(32px, 9.4vw, 38px)' }}>{c.readyTitle}</h1>
          <p className="o-line" style={{ fontSize: 19, marginTop: 4 }}><WithOrion text={c.readyLine} /></p>
        </div>
        <div className="o-summary">
          <span className="o-chip o-glass">{LANG_NAME[settings.lang]}</span>
          <span className="o-chip o-glass">
            <Glow tone="sky">{settings.vehicle === 'car' ? <Car size={18} /> : <Bike size={18} />}</Glow> {settings.vehicle === 'car' ? c.car : c.bike}
          </span>
          {settings.city && <span className="o-chip o-glass"><Glow tone="red"><Pin size={18} /></Glow> {cityLabel(settings.city, settings.lang)}</span>}
          <span className="o-chip o-glass"><Glow tone="pink"><People size={18} /></Glow> SOS · {sos} {c.people}</span>
          {headset?.connected && <span className="o-chip o-glass"><Glow tone="indigo"><Headset size={18} /></Glow> {c.headset}</span>}
        </div>
        {/* the three things riders asked how to do: close Maps, answer a call, call for help */}
        <KeyPhrases lang={settings.lang} />
        <MapsHelperButton lang={settings.lang} />
      </div>
      <footer className="scr-foot">
        <button type="button" className="o-btn o-btn-main" onClick={onDone}>{c.start}</button>
      </footer>
    </main>
  );
}

/** One tap to the Android setting that lets "Orion, मैप बंद करो" really stop Google's navigation (the Maps helper).
 * Shows ✓ once it is on (checked again when the rider comes back from Settings). Android app only. */
function MapsHelperButton({ lang }: { lang: UiLang }) {
  const c = copy(lang);
  const [on, setOn] = useState<boolean | null>(null);
  useEffect(() => {
    if (!isNative()) return;
    const check = () => void DriveSafeNative.mapsHelperState().then((r) => setOn(r.enabled)).catch(() => setOn(null));
    check();
    document.addEventListener('visibilitychange', check);
    return () => document.removeEventListener('visibilitychange', check);
  }, []);
  if (!isNative() || on === null) return null;
  return on
    ? <span className="o-chip o-glass"><Glow tone="green"><Check size={18} /></Glow> {c.mapsHelperOn}</span>
    : <button type="button" className="o-btn o-glass" style={{ flex: 'none' }}
        onClick={() => void DriveSafeNative.openMapsHelperSettings().catch(() => undefined)}>
        <Glow tone="amber"><Pin size={20} /></Glow> {c.mapsHelperBtn}
      </button>;
}
