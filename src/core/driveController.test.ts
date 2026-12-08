import { describe, expect, it, vi } from 'vitest';
import { DriveController, voiceLang, type DriveConfig, type Deps } from './driveController';
import { SpeechError, type SpeechProvider } from '../speech/SpeechProvider';
import type { Heard, TurnRequest, TurnResponse, Ui } from './types';

/** A scripted fake recogniser: each listen() returns the next item, or throws if it is an Error. */
class FakeProvider implements SpeechProvider {
  constructor(public name: string, private script: (string | Heard | SpeechError)[], private onEmpty: () => void = () => undefined,
    private supported = true, private partials: string[] = []) {}
  isSupported() { return this.supported; }
  async listen(_l: string, signal: AbortSignal, onPartial?: (w: string) => void): Promise<Heard> {
    const next = this.script.shift();
    if (next === undefined) {
      this.onEmpty();
      return new Promise((_, rej) => signal.addEventListener('abort', () => rej(new SpeechError('aborted'))));
    }
    if (next instanceof SpeechError) throw next;
    this.partials.forEach((p) => onPartial?.(p));
    return typeof next === 'string' ? { text: next, confidence: 0.9, provider: 'sarvam' } : next;
  }
}

const ROUTE = { type: 'directions' as const, label: 'Shivajinagar', web_url: 'https://www.google.com/maps/dir/?api=1&destination=Shivajinagar', android_uri: 'google.navigation:q=Shivajinagar&mode=l' };
const ui = (screen: Ui['screen'], extra: Partial<Ui> = {}): Ui =>
  ({ screen, highlight: null, status: 's', card: null, handoff: null, try_saying: [], tries: null, ...extra });

/** A stand-in for the backend: start -> question; a place -> yes/no card; "हाँ" on a card -> route; else unclear. */
function fakeBrain(calls: TurnRequest[]) {
  return async (req: TurnRequest): Promise<TurnResponse> => {
    calls.push(req);
    const base = { intent: { intent: 'x' }, reply_lang: 'hi-IN', action: null, expect: null, understood_by: 'llm' as const };
    const ctx = (ask: 'request' | 'confirm' | null) => ({ pending: ask ? { ask } : null, last_reply: 'r', misses: 0 });
    if (req.event === 'start') return { ...base, reply: 'बताइए, क्या करना है?', context: ctx('request'), session: 'continue', expect: 'request', ui: ui('listening') };
    const text = (req.text ?? '').toLowerCase();
    if (req.context?.pending?.ask === 'confirm' && text === 'हाँ')
      return { ...base, reply: 'शिवाजीनगर का रास्ता शुरू कर रहा हूँ।', action: ROUTE, context: ctx(null), session: 'end', ui: ui('handoff') };
    if (text.includes('shivajinagar'))
      return { ...base, reply: 'Shivajinagar चलें?', context: ctx('confirm'), session: 'continue', expect: 'confirm', ui: ui('confirm', { highlight: 'Shivajinagar' }) };
    if (text.includes('cancel')) return { ...base, reply: 'ठीक है, रद्द कर दिया।', context: ctx(null), session: 'end', ui: ui('listening') };
    return { ...base, reply: 'समझ नहीं आया', context: ctx('request'), session: 'continue', understood_by: 'none', expect: 'request', ui: ui('unclear') };
  };
}

function setup(script: (string | Heard | SpeechError)[], over: Partial<DriveConfig> = {}, opts: {
  providers?: SpeechProvider[]; brain?: Deps['brain']; newTab?: boolean; partials?: string[]; now?: () => number;
} = {}) {
  const spoken: string[] = [];
  const opened: string[] = [];
  const calls: TurnRequest[] = [];
  let ctrl!: DriveController;
  const cfg: DriveConfig = { lang: 'hi', threshold: 0.5, wakeRequired: false, profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] }, ...over };
  const deps: Deps = {
    brain: opts.brain ?? fakeBrain(calls),
    speak: async (t) => { spoken.push(t); },
    cancelSpeech: () => undefined,
    openUrl: (u) => { if (opts.newTab !== false) opened.push(u); return opts.newTab !== false; },
    sleep: async () => undefined,
    ...(opts.now ? { now: opts.now } : {}),
  };
  const prov = opts.providers ?? [new FakeProvider('fake', script, () => queueMicrotask(() => ctrl.stop()), true, opts.partials)];
  ctrl = new DriveController(() => cfg, prov, deps);
  return { ctrl, spoken, opened, calls };
}

describe('DriveController: switch ON, talk, keep listening', () => {
  it('asks first, shows the card, opens Maps on हाँ, and KEEPS listening while ON', async () => {
    const { ctrl, spoken, opened, calls } = setup(['Shivajinagar chalo', 'हाँ', 'cancel']);
    await ctrl.start();
    expect(spoken).toEqual(['बताइए, क्या करना है?', 'Shivajinagar चलें?', 'शिवाजीनगर का रास्ता शुरू कर रहा हूँ।', 'ठीक है, रद्द कर दिया।']);
    expect(opened).toEqual([ROUTE.web_url]);
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'Shivajinagar chalo', 'हाँ', 'cancel']); // still listening after Maps
    expect(calls[2].context?.pending?.ask).toBe('confirm'); // conversation memory travels with the request
    expect(calls[3].context).toBeNull(); // a finished request starts fresh
  });

  it('the screen gets the server ui (card, highlight) and live words', async () => {
    const seen: string[] = [];
    const s = setup(['Shivajinagar chalo'], {}, { partials: ['Shiva', 'Shivajinagar'] });
    s.ctrl.subscribe(() => { const p = s.ctrl.getSnapshot().partial; if (p && seen.at(-1) !== p) seen.push(p); });
    await s.ctrl.start();
    expect(seen).toEqual(['Shiva', 'Shivajinagar']);
    expect(s.ctrl.getSnapshot().ui?.screen).toBe('confirm');
    expect(s.ctrl.getSnapshot().ui?.highlight).toBe('Shivajinagar');
  });

  it('a tap on हाँ joins the live conversation', async () => {
    let release!: () => void;
    const held = new Promise<void>((r) => { release = r; });
    const s = setup(['Shivajinagar chalo'], {}, { providers: [new FakeProvider('fake', ['Shivajinagar chalo'], () => { void held; })] });
    const run = s.ctrl.start();
    await vi.waitFor(() => expect(s.ctrl.getSnapshot().ui?.screen).toBe('confirm'));
    await s.ctrl.answer('हाँ'); // the button
    expect(s.opened).toEqual([ROUTE.web_url]);
    expect(s.ctrl.getSnapshot().active).toBe(true);
    s.ctrl.stop();
    release();
    await run;
  });

  it('browser blocks the new tab: stays ON and shows the Open Maps button (no page change)', async () => {
    const s = setup(['Shivajinagar chalo', 'हाँ'], {}, { newTab: false });
    await s.ctrl.start();
    expect(s.opened).toEqual([]);
    expect(s.ctrl.getSnapshot().blocked).toBe(true);
    expect(s.ctrl.getSnapshot().action?.web_url).toBe(ROUTE.web_url);
  });

  it('silence keeps listening (costs nothing) until switched OFF', async () => {
    const s = setup([new SpeechError('no-speech'), new SpeechError('no-speech'), new SpeechError('no-speech'), 'Shivajinagar']);
    await s.ctrl.start();
    expect(s.calls.map((c) => c.event ?? c.text)).toEqual(['start', 'Shivajinagar']);
  });

  it('a short unsure result (usually road noise) is ignored silently: never sent, never answered', async () => {
    const { ctrl, spoken, calls } = setup([{ text: 'Shivajinagar', confidence: 0.2 }, { text: 'hmm ok', confidence: 0.3 }]);
    await ctrl.start();
    expect(calls).toHaveLength(1); // only the start
    expect(spoken).toEqual(['बताइए, क्या करना है?']); // no "say again?" for noise
  });

  it('a longer unsure sentence is asked again, and never sent to the brain', async () => {
    const { ctrl, spoken, calls } = setup([{ text: 'mujhe shivajinagar jaana hai', confidence: 0.2 }]);
    await ctrl.start();
    expect(calls).toHaveLength(1);
    expect(spoken[1]).toBe('माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।');
  });

  it('an unsure "हाँ" to a yes/no question is asked again (the rider is waiting), not acted on', async () => {
    const { ctrl, spoken, calls } = setup(['Shivajinagar', { text: 'हाँ', confidence: 0.2 }]);
    await ctrl.start();
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'Shivajinagar']);
    expect(spoken.at(-1)).toBe('माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।');
  });

  it('Marathi device sentences are in Marathi', async () => {
    const { ctrl, spoken } = setup([{ text: 'mala shivajinagar la jaycha aahe', confidence: 0.2 }], { lang: 'mr' });
    await ctrl.start();
    expect(spoken[1]).toBe('माफ करा, समजलं नाही. पुन्हा सांगा.');
  });

  it('headset button: talkNow() switches ON, and cuts DriveSafe short while ON', async () => {
    let cancelled = 0;
    const s = setup([]);
    const c = new DriveController(() => ({ lang: 'hi', threshold: 0.5, wakeRequired: false,
      profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] } }),
    [new FakeProvider('fake', [], () => undefined)], { brain: fakeBrain([]), speak: async () => undefined,
      cancelSpeech: () => { cancelled++; }, openUrl: () => true, sleep: async () => undefined });
    c.talkNow();
    await Promise.resolve();
    expect(c.getSnapshot().active).toBe(true);
    c.talkNow();
    expect(cancelled).toBe(1);
    c.stop();
    s.ctrl.stop();
  });

  it('"Orion" required: chatter, Orion Mall and a bare "हाँ" are ignored; the name and SOS words go through', async () => {
    let clock = 0;
    const { ctrl, calls } = setup(
      ['random chatter', 'Orion Mall chalo', 'Orion, shivajinagar chalo', 'हाँ', 'bachao', 'O Ryan cancel karo'],
      { wakeRequired: true }, { now: () => (clock += 10_000) }); // every check is long after the last one
    await ctrl.start();
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'shivajinagar chalo', 'bachao', 'cancel karo']);
  });

  it('"Orion" + yes / no: "Orion ok", "Orion ji", "Orion हाँ" answer the question; a bare "na" is ignored', async () => {
    let clock = 0;
    const { ctrl, calls } = setup(['Orion, shivajinagar chalo', 'Orion ok', 'Orion, shivajinagar chalo', 'Orion ji',
      'Orion, shivajinagar chalo', 'ओरियन हाँ', 'Orion, shivajinagar chalo', 'na'], { wakeRequired: true },
    { now: () => (clock += 10_000) });
    await ctrl.start();
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'shivajinagar chalo', 'ok', 'shivajinagar chalo', 'ji',
      'shivajinagar chalo', 'हाँ', 'shivajinagar chalo']);
  });

  it('"Orion" required: right after switching ON a command without the name is ignored too', async () => {
    const { ctrl, calls } = setup(['shivajinagar chalo'], { wakeRequired: true }, { now: () => 1000 });
    await ctrl.start();
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start']);
  });

  it('"Orion" alone: DriveSafe answers and listens for the request', async () => {
    let clock = 0;
    const { ctrl, calls, spoken } = setup(['ಓರಿಯನ್', 'shivajinagar chalo'], { wakeRequired: true },
      { now: () => (clock += 1000) });
    await ctrl.start();
    expect(spoken).toContain('जी?');
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'shivajinagar chalo']);
  });

  it('a pause cut the sentence: the second half needs no "Orion" and is joined to the first', async () => {
    let clock = 0;
    const calls: TurnRequest[] = [];
    const inner = fakeBrain(calls);
    const brain: Deps['brain'] = async (req) => {
      const r = await inner(req);
      return req.text === 'show me route to' ? { ...r, intent: { intent: 'unknown' } } : r; // half a sentence
    };
    const { ctrl } = setup(['Orion, show me route to', 'Shivajinagar', 'Rahul ko bolo'], { wakeRequired: true },
      { brain, now: () => (clock += 1000) });
    await ctrl.start();
    // the second half went with the first; the clip after that (no name, window closed) was chatter
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'show me route to', 'show me route to Shivajinagar']);
  });

  it('server down: says so and switches OFF', async () => {
    const { ctrl, spoken } = setup(['x'], {}, { brain: async () => { throw new Error('offline'); } });
    await ctrl.start();
    expect(spoken).toEqual(['ड्राइवसेफ़ सर्वर से जुड़ नहीं पा रहा।']);
    expect(ctrl.getSnapshot().active).toBe(false);
  });

  it('mic permission denied: speaks the error and switches OFF', async () => {
    const { ctrl, spoken } = setup([new SpeechError('not-allowed')]);
    await ctrl.start();
    expect(spoken.at(-1)).toBe('माइक्रोफ़ोन की अनुमति नहीं मिली।');
    expect(ctrl.getSnapshot().active).toBe(false);
  });

  it('cloud engine unavailable (key not set / budget): falls back to the free engine', async () => {
    let c!: DriveController;
    const cloud = new FakeProvider('Sarvam / Groq', [new SpeechError('provider-failed', '503')]);
    const free = new FakeProvider('Browser (free)', [{ text: 'Shivajinagar', confidence: 0.9, provider: 'browser' }], () => queueMicrotask(() => c.stop()));
    const s = setup([], {}, { providers: [cloud, free] });
    c = s.ctrl;
    await c.start();
    expect(s.calls.map((x) => x.text ?? x.event)).toEqual(['start', 'Shivajinagar']);
    expect(c.getSnapshot().providerName).toBe('Browser (free)');
  });

  it('no supported engine: explains and ends without calling the server', async () => {
    const s = setup([], {}, { providers: [new FakeProvider('x', [], () => undefined, false)] });
    await s.ctrl.start();
    expect(s.spoken).toEqual(['यहाँ आवाज़ पहचान उपलब्ध नहीं है।']);
    expect(s.calls).toHaveLength(0);
  });

  it('switch OFF during listening releases everything', async () => {
    const s = setup([]);
    const run = s.ctrl.start();
    await new Promise((r) => setTimeout(r, 0));
    s.ctrl.stop();
    await run;
    expect(s.ctrl.getSnapshot().state).toBe('idle');
    expect(s.ctrl.getSnapshot().active).toBe(false);
  });

  it('the language the engine heard goes to the server; an English reply uses the English voice', async () => {
    const voices: string[] = [];
    const calls: TurnRequest[] = [];
    let c!: DriveController;
    const prov = new FakeProvider('fake', [{ text: 'Take me to Shivajinagar', confidence: 0.9, provider: 'sarvam', language: 'en' }],
      () => queueMicrotask(() => c.stop()));
    c = new DriveController(() => ({ lang: 'hi', threshold: 0.5, wakeRequired: false, profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] } }),
      [prov], {
        brain: async (req) => {
          calls.push(req);
          const english = req.spoken_lang === 'en';
          return { intent: { intent: 'x' }, reply: english ? 'Go to Shivajinagar?' : 'बताइए, क्या करना है?', reply_lang: english ? 'en-IN' : 'hi-IN',
            action: null, context: { pending: null, last_reply: null, misses: 0 }, session: 'continue', expect: null, understood_by: 'llm', ui: ui('listening') };
        },
        speak: async (_t, l) => { voices.push(l); }, cancelSpeech: () => undefined, openUrl: () => true, sleep: async () => undefined,
      });
    await c.start();
    expect(calls[1].spoken_lang).toBe('en');
    expect(voices).toEqual(['hi', 'en']); // Hindi greeting, English answer to an English question
  });

  it('switch OFF: taps work as a test without a microphone and keep the conversation', async () => {
    const s = setup([]);
    await s.ctrl.answer('Shivajinagar chalo');
    await s.ctrl.answer('हाँ');
    expect(s.opened).toEqual([ROUTE.web_url]);
    expect(s.ctrl.getSnapshot().state).toBe('idle');
  });
});

describe('voiceLang: the reply is read by the voice of its own language', () => {
  it.each([
    ['mr-IN', 'hi', 'mr'], ['hi-IN', 'mr', 'hi'], ['en-IN', 'mr', 'en'], ['hi-IN', 'hinglish', 'hinglish'],
    ['hi-IN', 'en', 'hi'], [undefined, 'mr', 'mr'],
  ] as const)('%s in a %s app -> %s voice', (reply, app, want) => {
    expect(voiceLang(reply, app)).toBe(want);
  });
});

/* ---------- incoming calls by voice ---------- */

/** A microphone that waits like a real one: listen() resolves when the test "says" something, or rejects on abort. */
class LiveMic implements SpeechProvider {
  readonly name = 'live';
  listens = 0;
  private waiting: ((h: Heard) => void) | null = null;
  isSupported() { return true; }
  listen(_l: string, signal: AbortSignal): Promise<Heard> {
    this.listens++;
    return new Promise((res, rej) => {
      this.waiting = res;
      signal.addEventListener('abort', () => { this.waiting = null; rej(new SpeechError('aborted')); });
    });
  }
  say(text: string) { const w = this.waiting; this.waiting = null; w?.({ text, confidence: 0, provider: 'sarvam' }); }
  get listening() { return this.waiting !== null; }
}

const tick = () => new Promise((r) => setTimeout(r, 0));

function callSetup() {
  const mic = new LiveMic();
  const spoken: string[] = [];
  const acted: string[] = [];
  const calls: TurnRequest[] = [];
  const base = { intent: { intent: 'x' }, reply_lang: 'hi-IN', understood_by: 'rules' as const, ui: ui('listening') };
  const brain = async (req: TurnRequest): Promise<TurnResponse> => {
    calls.push(req);
    if (req.event === 'start') return { ...base, reply: 'बताइए', action: null, context: { pending: { ask: 'request' }, last_reply: 'b', misses: 0 }, session: 'continue', expect: 'request' };
    if (req.event === 'incoming_call')
      return { ...base, reply: `${req.caller?.name} का कॉल है, उठाऊँ?`, action: null, session: 'continue', expect: 'confirm',
        context: { pending: { ask: 'confirm', intent: 'incoming_call' }, last_reply: 'q', misses: 0 } };
    if (req.context?.pending?.intent === 'incoming_call' && req.text === 'हाँ')
      return { ...base, reply: 'कॉल उठा रहा हूँ।', action: { type: 'answer_call', label: 'Rahul', web_url: '', android_uri: '', auto: true },
        context: { pending: null, last_reply: 'a', misses: 0 }, session: 'end', expect: null };
    if (req.context?.pending?.intent === 'incoming_call' && req.text === 'नहीं')
      return { ...base, reply: 'ठीक है, कॉल काट दिया।', action: { type: 'reject_call', label: 'Rahul', web_url: '', android_uri: '', auto: true },
        context: { pending: null, last_reply: 'r', misses: 0 }, session: 'end', expect: null };
    return { ...base, reply: 'समझ नहीं आया', action: null, context: { pending: { ask: 'request' }, last_reply: 'u', misses: 0 }, session: 'continue', expect: 'request' };
  };
  const c = new DriveController(() => ({ lang: 'hi', threshold: 0.5, wakeRequired: false, profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] } }),
    [mic], { brain, speak: async (t) => { spoken.push(t); }, cancelSpeech: () => undefined, openUrl: () => true,
      openAction: (a) => { acted.push(a.type); return true; }, sleep: async () => undefined });
  return { c, mic, spoken, acted, calls };
}

describe('incoming calls by voice', () => {
  it('rings while listening -> asks; हाँ answers WITHOUT speaking into the call', async () => {
    const s = callSetup();
    void s.c.start();
    await tick(); await tick();
    expect(s.mic.listening).toBe(true);
    await s.c.incomingCall({ name: 'Rahul Sharma', phone: '+919999900001' });
    expect(s.calls.at(-1)).toMatchObject({ event: 'incoming_call', caller: { name: 'Rahul Sharma', phone: '+919999900001' } });
    expect(s.spoken.at(-1)).toBe('Rahul Sharma का कॉल है, उठाऊँ?');
    await tick(); await tick();
    s.mic.say('हाँ');
    await tick(); await tick(); await tick();
    expect(s.acted).toEqual(['answer_call']);
    expect(s.spoken).not.toContain('कॉल उठा रहा हूँ।'); // the caller must not hear DriveSafe
    s.c.stop();
  });

  it('ना declines (and the reply is spoken: the call is gone)', async () => {
    const s = callSetup();
    void s.c.start();
    await tick(); await tick();
    await s.c.incomingCall({ name: 'Rahul Sharma', phone: '+919999900001' });
    await tick(); await tick();
    s.mic.say('नहीं');
    await tick(); await tick(); await tick();
    expect(s.acted).toEqual(['reject_call']);
    expect(s.spoken.at(-1)).toBe('ठीक है, कॉल काट दिया।');
    s.c.stop();
  });

  it('during a call DriveSafe does not listen at all; after it, listening resumes', async () => {
    const s = callSetup();
    void s.c.start();
    await tick(); await tick();
    s.c.callState('offhook');
    await tick(); await tick();
    const during = s.mic.listens;
    await tick(); await tick(); await tick();
    expect(s.mic.listening).toBe(false);
    expect(s.mic.listens).toBe(during); // no new listen while the call is on
    s.c.callState('idle');
    await tick(); await tick();
    expect(s.mic.listening).toBe(true);
    s.c.stop();
  });

  it('a missed call forgets its question: a later हाँ never answers a call that is gone', async () => {
    const s = callSetup();
    void s.c.start();
    await tick(); await tick();
    await s.c.incomingCall({ name: 'Rahul Sharma', phone: '+919999900001' });
    s.c.callState('idle'); // caller hung up before the rider answered
    await tick(); await tick();
    s.mic.say('हाँ');
    await tick(); await tick(); await tick();
    expect(s.acted).toEqual([]);
    expect(s.calls.at(-1)?.context?.pending?.intent).not.toBe('incoming_call');
    s.c.stop();
  });

  it('when OFF, a ringing phone is left alone', async () => {
    const s = callSetup();
    await s.c.incomingCall({ name: 'Rahul Sharma', phone: '+919999900001' });
    expect(s.calls).toHaveLength(0);
  });
});

describe('incoming calls: review fixes', () => {
  it('a slow server answer that lands after the rider answered on screen is never spoken into the call', async () => {
    const mic = new LiveMic();
    const spoken: string[] = [];
    let release!: () => void;
    const slow = new Promise<void>((r) => { release = r; });
    const base = { intent: { intent: 'x' }, reply_lang: 'hi-IN', understood_by: 'rules' as const, ui: ui('listening'), action: null };
    const c = new DriveController(() => ({ lang: 'hi', threshold: 0.5, wakeRequired: false, profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] } }),
      [mic], { brain: async (req) => {
        if (req.event === 'start') return { ...base, reply: 'बताइए', context: { pending: { ask: 'request' }, last_reply: 'b', misses: 0 }, session: 'continue', expect: 'request' };
        await slow; // the incoming-call question is still on its way...
        return { ...base, reply: 'Rahul का कॉल है, उठाऊँ?', context: { pending: { ask: 'confirm', intent: 'incoming_call' }, last_reply: 'q', misses: 0 }, session: 'continue', expect: 'confirm' };
      }, speak: async (t) => { spoken.push(t); }, cancelSpeech: () => undefined, openUrl: () => true, sleep: async () => undefined });
    void c.start();
    await tick(); await tick();
    const ring = c.incomingCall({ name: 'Rahul', phone: '+919999900001' });
    c.callState('offhook'); // ...but the rider already answered on the phone screen
    release();
    await ring;
    expect(spoken).toEqual(['बताइए']); // the question is not spoken into the live call
    c.stop();
  });

  it('a server error while the phone rings keeps DriveSafe ON', async () => {
    const mic = new LiveMic();
    const base = { intent: { intent: 'x' }, reply_lang: 'hi-IN', understood_by: 'rules' as const, ui: ui('listening'), action: null };
    const c = new DriveController(() => ({ lang: 'hi', threshold: 0.5, wakeRequired: false, profile: { city: 'Pune', vehicle: 'bike', home: null, places: [] } }),
      [mic], { brain: async (req) => {
        if (req.event === 'start') return { ...base, reply: 'बताइए', context: { pending: { ask: 'request' }, last_reply: 'b', misses: 0 }, session: 'continue', expect: 'request' };
        throw new Error('server down');
      }, speak: async () => undefined, cancelSpeech: () => undefined, openUrl: () => true, sleep: async () => undefined });
    void c.start();
    await tick(); await tick();
    await c.incomingCall({ name: 'Rahul', phone: '+919999900001' });
    expect(c.getSnapshot().active).toBe(true);
    c.stop();
  });
});

describe('switching OFF by voice', () => {
  it('"Orion, band ho jao": DriveSafe says goodbye and really switches OFF', async () => {
    let clock = 0;
    const calls: TurnRequest[] = [];
    const inner = fakeBrain(calls);
    const brain: Deps['brain'] = async (req) => {
      const r = await inner(req);
      return req.text === 'band ho jao' ? { ...r, intent: { intent: 'end' }, reply: 'ड्राइव मोड बंद कर रहा हूँ।', session: 'end' } : r;
    };
    const { ctrl, spoken } = setup(['Orion, band ho jao', 'Orion, shivajinagar chalo'], { wakeRequired: true },
      { brain, now: () => (clock += 1000) });
    await ctrl.start();
    expect(spoken).toContain('ड्राइव मोड बंद कर रहा हूँ।');
    expect(ctrl.getSnapshot().active).toBe(false);
    expect(calls.map((c) => c.event ?? c.text)).toEqual(['start', 'band ho jao']); // nothing heard after OFF
  });
});
