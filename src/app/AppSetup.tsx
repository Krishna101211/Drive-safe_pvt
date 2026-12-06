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
import { contactsAllowed } from './contacts';
import { cityLabel, copy, LANG_NAME } from './copy';
import { dialEmergency, EMERGENCY_NUMBERS } from './emergencyNumbers';
import { Avatar, GlassOrb, StepDots } from './glass';
import { syncEmergencyContacts } from './safety';
import { useBackButton } from './useBack';
import { createAppSpeaker } from './voice';

type Props = { settings: Settings; onChange: (s: Settings) => void; onDone: () => void };
type StepId = 'welcome' | 'permissions' | 'language' | 'vehicle' | 'city' | 'emergency' | 'done' | 'mic' | 'overlay';
type Step = Omit<SetupStep, 'id' | 'input'> & { id: StepId; input: SetupStep['input'] | 'emergency' };

const asLang = (v: string): UiLang => (v === 'en' || v === 'mr' ? v : 'hi');

/** Screen 1 (design A01): DriveSafe says hello. Local: shown before the server is even asked. */
const WELCOME: Step = { id: 'welcome', input: 'none', question: '', question_en: '', chips: [] };
/** Screen 2 (A02, team decision 28 Nov): every permission at once, so nothing interrupts the ride later. */
const PERMISSIONS: Step = { id: 'permissions', input: 'permission', question: '', question_en: '', chips: [] };
const PERM_SAY: Record<UiLang, string> = {
  hi: 'रास्ता, कॉल और मैसेज के लिए मुझे माइक, कॉन्टैक्ट्स, कॉल, SMS, लोकेशन और ऊपर दिखने की अनुमति चाहिए। सब अनुमति दें दबाइए।',
  mr: 'रस्ता, कॉल आणि मेसेजसाठी मला माइक, कॉन्टॅक्ट्स, कॉल, SMS, लोकेशन आणि वर दिसण्याची परवानगी हवी. सगळ्या परवानग्या द्या दाबा.',
  en: 'For routes, calls and messages I need the mic, contacts, calls, SMS, location and to show over Maps. Tap Allow all.',
};
/** Screen 6 (A06): emergency contacts, just before "All set". Up to three, kept on the phone only. */
const MAX_EMERGENCY = 3;
const EMERGENCY_SAY: Record<UiLang, string> = {
  hi: 'मुसीबत में किसे बुलाऊँ? तीन तक लोग चुनिए। SOS में इन्हें आपकी लोकेशन और कॉल जाएगी।',
  mr: 'अडचणीत कोणाला बोलवू? तीन जणांपर्यंत निवडा. SOS मध्ये त्यांना तुमचं लोकेशन आणि कॉल जाईल.',
  en: 'Who should I call in an emergency? Choose up to three. In an SOS they get your location and a call.',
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
    <header className="g-head">
      {onBack ? <button type="button" className="g-icon-btn round glass" onClick={onBack} aria-label={back}><Back /></button>
        : <span className="g-logo">DriveSafe</span>}
      <StepDots at={at} of={of} />
      {onBack ? <span className="g-spacer" /> : null}
    </header>
  );
}

/** The small listening orb at the bottom of a question screen: "सुन रहा हूँ… बोलिए “बाइक”". */
function ListenRow({ on, text }: { on: boolean; text: string }) {
  return (
    <div className={'g-listen' + (on ? '' : ' idle')} aria-live="polite">
      <GlassOrb size="64px" mood={on ? 'on' : 'off'} />
      <p>{text}</p>
    </div>
  );
}

/** A06: three slots, search by typing or by voice, and the national numbers that are always one tap away. */
function EmergencyPicker({ lang, chosen, onChange }: { lang: UiLang; chosen: Contact[]; onChange: (list: Contact[]) => void }) {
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
      <div className="g-slots glass" aria-label={c.sosPeople}>
        {Array.from({ length: MAX_EMERGENCY }, (_, n) => {
          const p = chosen[n];
          return p ? (
            <button key={p.phone} type="button" className="g-slot" onClick={() => toggle(p)} aria-label={`${c.remove} ${p.name}`}>
              <Avatar name={p.name} i={n} />
              <span className="g-slot-name">{p.name}</span>
            </button>
          ) : (
            <div key={`empty-${n}`} className="g-slot">
              <span className="g-slot-empty"><Plus size={22} /></span>
              <span className="g-slot-name" style={{ color: 'var(--muted)', fontWeight: 600, fontSize: 15 }}>{c.empty}</span>
            </div>
          );
        })}
      </div>
      <div className="g-search">
        <label className="glass-row">
          <Search size={22} />
          <input type="search" value={query} onChange={(e) => setQuery(e.target.value)} placeholder={c.searchName} aria-label={c.searchName} />
        </label>
        <button type="button" className="g-btn g-btn-main g-mic-btn" onClick={() => void sayName()} disabled={hearing} aria-label={c.sayName}>
          <Mic size={24} />
        </button>
      </div>
      {hearing && <p className="g-note" role="status">{c.listening}</p>}
      {all === null && <p className="g-note">{c.loading}</p>}
      {all !== null && all.length === 0 && !query.trim() && <p className="g-note">{c.noContacts}</p>}
      {query.trim() && found !== null && found.length === 0 && <p className="g-note">“{query}” · {c.notFound}</p>}
      <ul className="g-results">
        {shown.map((p) => (
          <li key={p.phone}>
            <button type="button" className={'g-person glass-row' + (picked(p) ? ' on' : '')} onClick={() => toggle(p)}
              disabled={!picked(p) && chosen.length >= MAX_EMERGENCY} aria-pressed={picked(p)}>
              <span><b>{p.name}</b><small>{p.phone}</small></span>
              <span className="g-add">{picked(p) ? <Check size={22} stroke={2.8} /> : <Plus size={22} />}</span>
            </button>
          </li>
        ))}
      </ul>
      <p className="g-label">{c.oneTap}</p>
      <div className="g-numbers">
        {EMERGENCY_NUMBERS.map((n) => (
          <button key={n.number} type="button" className="g-number" onClick={() => dialEmergency(n.number)} aria-label={`${n.number} ${n.en}`}>
            <b>{n.number}</b><span>{lang === 'en' ? n.en : n.label}</span>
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
        <SetupHead at={0} of={of} back={c.back} />
        <div className="scr-body scr-center">
          <GlassOrb size="min(46vw, 26dvh, 180px)" mood={offline ? 'unclear' : 'on'} />
          {offline ? <><h1 className="g-big">{c.offline}</h1><p className="g-line">{c.offlineLine}</p></> : <p className="g-line">{c.loading}</p>}
        </div>
        {offline && (
          <footer className="scr-foot">
            <button type="button" className="g-btn g-btn-main" onClick={() => void load(settings.lang)}>{c.retry}</button>
            <button type="button" className="g-btn glass" onClick={onDone}>{c.skip}</button>
          </footer>
        )}
      </main>
    );
  }

  /* A01 · Welcome */
  if (step.id === 'welcome') {
    return (
      <main className="scr">
        {head}
        <div className="scr-body scr-center g-enter" key={step.id}>
          <GlassOrb size="min(56vw, 30dvh, 220px)" halo />
          <div>
            <h1 className="g-big">{c.welcomeTitle}</h1>
            <p className="g-line">{c.welcomeLine}</p>
          </div>
          {speaking && <span className="g-speaking glass"><Speaker size={20} /> {c.speaking}</span>}
        </div>
        <footer className="scr-foot">
          <button type="button" className="g-btn g-btn-main" onClick={next}>{c.start}</button>
        </footer>
      </main>
    );
  }

  /* A02 · Permissions */
  if (step.id === 'permissions') {
    const rows: { tone: string; icon: ReactNode; label: string; ok: boolean }[] = [
      { tone: 'indigo', icon: <Mic size={22} />, label: c.permMic, ok: micOk },
      { tone: 'green', icon: <People size={22} />, label: c.permCalls, ok: allowed },
      { tone: 'amber', icon: <Message size={22} />, label: c.permSms, ok: allowed },
      { tone: 'red', icon: <Pin size={22} />, label: c.permLocation, ok: allowed },
      { tone: 'teal', icon: <Layers size={22} />, label: c.permOverlay, ok: overlayOk },
    ];
    return (
      <main className="scr">
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <h1 className="g-title">{c.permTitle}</h1>
          <p className="g-line">{c.permLine}</p>
          <ul className="g-perm-list">
            {rows.map((r) => (
              <li key={r.label} className="g-perm glass-row">
                <span className={`g-tile g-tile-${r.tone}`}>{r.icon}</span>
                <span>{r.label}</span>
                {r.ok && <span className="g-ok" aria-label={c.allowed}><Check size={18} stroke={3} /></span>}
              </li>
            ))}
          </ul>
        </div>
        <footer className="scr-foot">
          <p className="g-hint g-hint-green"><Shield size={20} /> {c.permPromise}</p>
          <button type="button" className="g-btn g-btn-main" onClick={() => void allowAll()} disabled={chosen === 'allowed'}>
            <Check size={24} stroke={2.6} /> {chosen === 'allowed' ? c.allowed : c.allowAll}
          </button>
        </footer>
      </main>
    );
  }

  /* A03 · Language */
  if (step.id === 'language') {
    return (
      <main className="scr">
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <h1 className="g-title">{c.langTitle}</h1>
          <p className="g-line">{c.langLine}</p>
          <div className="g-choice-list">
            {(step.chips.length ? step.chips : [{ value: 'hi', label: 'हिन्दी' }, { value: 'mr', label: 'मराठी' }, { value: 'en', label: 'English' }]).map((ch) => {
              const on = settings.lang === ch.value;
              return (
                <button key={ch.value} type="button" className={'g-choice' + (on ? ' on' : ' glass')} aria-pressed={on}
                  onClick={() => chooseLang(asLang(ch.value))}>
                  <span className="g-letter">{ch.value === 'en' ? 'A' : ch.value === 'mr' ? 'म' : 'अ'}</span>
                  <span>{LANG_NAME[asLang(ch.value)]}</span>
                  {on && <span className="g-tick"><Check size={18} stroke={3} /></span>}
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

  /* A04 · Bike or car */
  if (step.id === 'vehicle') {
    const opts = [{ value: 'bike', label: c.bike, icon: <Bike size={46} stroke={2} /> }, { value: 'car', label: c.car, icon: <Car size={46} stroke={2} /> }];
    return (
      <main className="scr">
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <h1 className="g-title">{c.vehicleTitle}</h1>
          <p className="g-line">{c.vehicleLine}</p>
          <div className="g-cards">
            {opts.map((o) => {
              const on = (chosen ?? settings.vehicle) === o.value;
              return (
                <button key={o.value} type="button" className={'g-card' + (on ? ' on' : ' glass')} aria-pressed={on}
                  onClick={() => void answer('vehicle', o.value)}>
                  <span className="g-card-icon">{o.icon}</span>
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

  /* A05 · City */
  if (step.id === 'city') {
    return (
      <main className="scr">
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <h1 className="g-title">{c.cityTitle}</h1>
          <p className="g-line">{again ? c.citySayName : c.cityLine}</p>
          <div className="g-city-grid">
            {step.chips.map((ch) => {
              const other = ch.value === 'other';
              const on = !other && (chosen ?? settings.city) === ch.value;
              return (
                <button key={ch.value} type="button" className={'g-city' + (on ? ' on' : ' glass')} aria-pressed={on}
                  onClick={() => { if (other) { setChosen(null); setAgain((n) => n + 1); return; } void answer('city', ch.value); }}>
                  {on && <Pin size={20} />}
                  {other && <Plus size={20} />}
                  {other ? c.other : cityLabel(ch.value, settings.lang)}
                </button>
              );
            })}
          </div>
          {chosen && !step.chips.some((ch) => ch.value === chosen) && (
            <p className="g-chosen" style={{ marginTop: 16 }}><Check size={18} stroke={3} /> {cityLabel(chosen, settings.lang)}</p>
          )}
        </div>
        <footer className="scr-foot">
          <ListenRow on={listening} text={c.listening} />
          {again > 0 && !listening && <button type="button" className="g-btn glass" onClick={next}>{c.later}</button>}
        </footer>
      </main>
    );
  }

  /* A06 · Emergency contacts */
  if (step.id === 'emergency') {
    const list = settings.emergencyContacts ?? [];
    return (
      <main className="scr">
        {head}
        <div className="scr-body g-enter" key={step.id}>
          <h1 className="g-title" style={{ marginTop: 8 }}>{c.sosTitle}</h1>
          <p className="g-line">{c.sosLine}</p>
          <EmergencyPicker lang={settings.lang} chosen={list}
            onChange={(l) => onChange({ ...settingsRef.current, emergencyContacts: l })} />
        </div>
        <footer className="scr-foot">
          <div className="g-pair g-pair-wide">
            <button type="button" className="g-btn glass" onClick={next}>{c.later}</button>
            <button type="button" className="g-btn g-btn-main" onClick={next} disabled={list.length === 0}>{c.next}</button>
          </div>
        </footer>
      </main>
    );
  }

  /* A07 · All set */
  const sos = (settings.emergencyContacts ?? []).length;
  return (
    <main className="scr">
      <header className="g-head" style={{ justifyContent: 'center' }}><StepDots at={i} of={of} /></header>
      <div className="scr-body scr-center g-enter" key={step.id}>
        <GlassOrb size="min(50vw, 26dvh, 200px)" mood="done" />
        <div>
          <h1 className="g-big">{c.readyTitle}</h1>
          <p className="g-line">{c.readyLine}</p>
        </div>
        <div className="g-summary">
          <span className="g-chip glass-row">{LANG_NAME[settings.lang]}</span>
          <span className="g-chip glass-row">{settings.vehicle === 'car' ? <Car size={20} /> : <Bike size={20} />} {settings.vehicle === 'car' ? c.car : c.bike}</span>
          {settings.city && <span className="g-chip glass-row"><Pin size={20} /> {cityLabel(settings.city, settings.lang)}</span>}
          <span className="g-chip glass-row"><People size={20} /> SOS · {sos} {c.people}</span>
          {headset?.connected && <span className="g-chip glass-row"><Headset size={20} /> {c.headset}</span>}
        </div>
      </div>
      <footer className="scr-foot">
        <button type="button" className="g-btn g-btn-main" onClick={onDone}>{c.start}</button>
      </footer>
    </main>
  );
}

