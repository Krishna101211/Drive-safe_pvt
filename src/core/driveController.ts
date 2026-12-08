import { DriveMachine, type State } from './driveStateMachine';
import { t } from './i18n';
import type { Action, Lang, Noise, Pending, Profile, TurnContext, TurnRequest, TurnResponse, Ui, CallInfo } from './types';
import { isSosWords, isYesNo, stripWake } from './wake';
import { SpeechError, type SpeechProvider } from '../speech/SpeechProvider';

export type DriveConfig = {
  lang: Lang;
  profile: Profile;
  threshold: number;
  wakeRequired: boolean;
  /** the app: the language picked after ON stays fixed (the server hears and answers only in it) */
  lockLang?: boolean;
};

export type Deps = {
  /** The backend "brain": POST /api/v1/turn. Decides the reply, the action and what the screen shows. */
  brain: (req: TurnRequest) => Promise<TurnResponse>;
  speak: (text: string, lang: Lang) => Promise<void>;
  cancelSpeech: () => void;
  /** Opens an app link (Maps, tel:, t.me) in a new tab; returns false if the browser blocked it. */
  openUrl: (url: string) => boolean | void;
  /** Android app: "who called me?" reads the phone's call log (null = no recent call / no permission) */
  readCalls?: () => Promise<CallInfo | null>;
  /** Android app: gets the whole action (android_uri, auto call / SMS). When set, it is used instead of openUrl. */
  openAction?: (action: Action) => boolean | void;
  prime?: () => void;
  now?: () => number;
  sleep?: (ms: number) => Promise<void>;
};

export type Snapshot = {
  state: State;
  /** the ON/OFF switch */
  active: boolean;
  /** final words of the last sentence */
  heard: string;
  /** live words while the rider is still speaking */
  partial: string;
  reply: string;
  action: Action | null;
  /** what the screen shows (from the server): confirm card, hand-off, try saying... */
  ui: Ui | null;
  /** the browser blocked the new tab: show the "Open Maps" button */
  blocked: boolean;
  notice: string;
  providerName: string;
  /** which engine heard the last sentence: sarvam | groq | browser */
  engineUsed: string;
  understoodBy: string;
  awake: boolean;
  /** how noisy the last sentence was: the screen shows a "speak up" hint */
  noise: Noise;
  /** what the open question is about (incoming_call / sos / crash_check get their own full screen) */
  pending: Pending['intent'] | null;
};

const WAKE_WINDOW_MS = 8000;

/** reply_lang from the server (en-IN / hi-IN / mr-IN) -> the voice to use. The reply's own language wins: a
 * Marathi reply in a Hindi-set app must be read by the Marathi voice, and the other way round. */
export function voiceLang(replyLang: string | undefined, fallback: Lang): Lang {
  if (!replyLang) return fallback;
  if (replyLang.startsWith('en')) return 'en';
  if (replyLang.startsWith('mr')) return 'mr';
  if (replyLang.startsWith('kn')) return 'kn';
  return fallback === 'hinglish' ? 'hinglish' : 'hi';
}
const MAX_FAILS = 4;

/**
 * Drive mode manager (design: one ON/OFF switch).
 * ON: "बताइए, क्या करना है?" -> listens -> server understands -> yes/no card -> हाँ -> app opens -> keeps listening.
 * OFF: stops listening and speaking and releases the microphone.
 * A tap (हाँ/ना, a chip, a dock icon) joins the same conversation. Framework-agnostic: React subscribes to snapshots.
 */
export class DriveController {
  private machine = new DriveMachine();
  private active = false;
  private runId = 0;
  private abort: AbortController | null = null;
  private context: TurnContext | null = null;
  private busy: Promise<void> | null = null;
  private awakeUntil = 0;
  /** the first half of a sentence a pause cut off ("Orion, show me route to ..."): joined to the next clip */
  private held = '';
  /** a phone call is on: DriveSafe never listens (the call owns the mic and the headset) */
  private onCall: { done: Promise<void>; end: () => void } | null = null;
  /** bumped on every phone-call event: a server answer that was on its way is then dropped (never spoken into a
   * call, never answering the wrong question) */
  private callEpoch = 0;
  private pi = 0;
  private fails = 0;
  private listeners = new Set<() => void>();
  private snap: Snapshot;

  constructor(private cfg: () => DriveConfig, private providers: SpeechProvider[], private deps: Deps) {
    this.snap = {
      state: 'idle', active: false, heard: '', partial: '', reply: '', action: null, ui: null, blocked: false, notice: '',
      providerName: providers[0]?.name ?? 'none', engineUsed: '', understoodBy: '', awake: false, noise: 'quiet', pending: null,
    };
    this.machine.subscribe((state) => this.patch({ state }));
  }

  /* ---------- public API ---------- */

  subscribe(f: () => void): () => void {
    this.listeners.add(f);
    return () => this.listeners.delete(f);
  }
  getSnapshot = (): Snapshot => this.snap;

  setProviders(p: SpeechProvider[]): void {
    this.providers = p;
    this.pi = 0;
    this.patch({ providerName: p[0]?.name ?? 'none' });
  }

  /** Switch ON: DriveSafe asks first, then keeps listening until switched OFF. */
  async start(): Promise<void> {
    if (this.active) return;
    this.machine.forceIdle();
    this.machine.to('activating');
    this.active = true;
    const id = ++this.runId;
    this.context = null;
    this.fails = 0;
    this.pi = 0;
    this.patch({ active: true, heard: '', partial: '', reply: '', action: null, ui: null, pending: null, blocked: false, notice: '',
      understoodBy: '', providerName: this.providers[0]?.name ?? 'none' });
    this.deps.prime?.();

    if (!this.provider()?.isSupported()) {
      const i = this.providers.findIndex((p) => p.isSupported());
      if (i === -1) return this.fail(id, 'noSupport');
      this.pi = i;
      this.patch({ providerName: this.providers[i].name });
    }
    await this.ask(id, { event: 'start' });
    // no free window after the greeting: every command starts with "Orion" (team decision 8 Dec)
    if (this.alive(id)) await this.loop(id);
  }

  /** Switch OFF: stops listening and speaking, releases the microphone, forgets the conversation. */
  stop(): void {
    this.active = false;
    const c = this.onCall;
    this.onCall = null;
    c?.end();
    this.runId++;
    this.abort?.abort();
    this.deps.cancelSpeech();
    this.context = null;
    this.awakeUntil = 0;
    this.held = '';
    this.machine.forceIdle();
    this.patch({ active: false, awake: false, partial: '', noise: 'quiet', pending: null });
  }

  /**
   * The phone rings (Android, while ON): drop whatever DriveSafe was saying or hearing and ask
   * "Rahul का कॉल है, उठाऊँ?". The rider's हाँ / ना goes through the backend like any yes/no question.
   */
  async incomingCall(caller: { name: string; phone: string }): Promise<void> {
    if (!this.active || this.onCall) return;
    const id = this.runId;
    const job = (async () => {
      this.callEpoch++; // whatever was on its way to the server is now stale
      this.abort?.abort();
      this.deps.cancelSpeech();
      this.machine.to('processing');
      // soft: if the server fails while the phone rings, DriveSafe stays ON (the rider can still answer by hand)
      await this.ask(id, { event: 'incoming_call', caller: { name: caller.name, phone: caller.phone } }, true);
    })();
    this.busy = job;
    try {
      await job;
    } finally {
      if (this.busy === job) this.busy = null;
    }
  }

  /** Phone call state from Android. offhook = a call is on: stop listening. idle = over: listen again. */
  callState(state: 'ringing' | 'offhook' | 'idle'): void {
    if (state !== 'ringing') this.callEpoch++;
    if (state === 'offhook' && !this.onCall) {
      let end!: () => void;
      const done = new Promise<void>((r) => { end = r; });
      this.onCall = { done, end };
      this.abort?.abort();
      this.deps.cancelSpeech();
      this.forgetCallQuestion();
      this.patch({ partial: '', notice: '' });
    } else if (state === 'idle') {
      this.forgetCallQuestion(); // a missed / ended call: a later "हाँ" must never answer a call that is gone
      const c = this.onCall;
      this.onCall = null;
      c?.end();
    }
  }

  private forgetCallQuestion(): void {
    if (this.context?.pending?.intent === 'incoming_call') {
      this.context = null;
      this.patch({ ui: null, pending: null });
    }
  }

  /** Headset / helmet button: switches ON, or cuts DriveSafe's voice short and listens right away. */
  talkNow(): void {
    if (!this.active) { void this.start(); return; }
    this.deps.cancelSpeech();
    this.manualWake();
  }

  /** The speech engine changed (e.g. the Wispr Flow switch): stop the current listen; the loop listens again with
   * the new engine. Nothing else changes (an open yes / no question stays open). */
  restartListening(): void {
    if (this.active && this.snap.state === 'listening') this.abort?.abort();
  }

  /** The manual "Tap to talk" button: acts like saying the wake phrase. */
  manualWake(): void {
    this.awakeUntil = this.now() + WAKE_WINDOW_MS;
    this.patch({ awake: true });
  }

  /**
   * A tap on हाँ / ना, a "Try saying" chip or a dock icon. While ON it joins the live conversation (the current
   * listen is paused and resumes afterwards). While OFF it works as "test without a microphone".
   */
  async answer(text: string): Promise<void> {
    if (!this.active) return this.runText(text);
    const id = this.runId;
    const job = (async () => {
      this.abort?.abort();
      this.showHeard(text);
      await this.handleUtterance(id, text, 1, true);
    })();
    this.busy = job;
    try {
      await job;
    } finally {
      if (this.busy === job) this.busy = null;
    }
  }

  /**
   * Something the phone noticed by itself: a hard fall ("crash") or an SOS it sent because nobody answered
   * ("sos_fired"). Joins the live conversation like a tap: the backend decides what to say and ask.
   */
  async event(name: 'crash' | 'sos_fired'): Promise<void> {
    if (!this.active) return;
    const id = this.runId;
    const job = (async () => {
      this.abort?.abort();
      this.deps.cancelSpeech();
      this.patch({ partial: '' });
      this.machine.to('listening');
      this.machine.to('processing');
      // soft: a server error during a crash / SOS must never switch DriveSafe OFF (the phone's own countdown,
      // SMS and calls already work without the server)
      await this.ask(id, { event: name }, true);
    })();
    this.busy = job;
    try {
      await job;
    } finally {
      if (this.busy === job) this.busy = null;
    }
  }

  /** Typed/tapped text with the switch OFF. The conversation is kept between taps (a place, then "हाँ"). */
  async runText(text: string): Promise<void> {
    if (this.active) return this.answer(text);
    const id = ++this.runId;
    this.machine.forceIdle();
    this.machine.to('activating');
    this.machine.to('listening');
    this.patch({ partial: '', notice: '', noise: 'quiet' }); // typed words carry no noise
    this.showHeard(text);
    await this.handleUtterance(id, text, 1, true);
    if (this.runId === id) this.machine.forceIdle();
  }

  /* ---------- the loop ---------- */

  private alive(id: number): boolean {
    return this.active && this.runId === id;
  }

  private async loop(id: number): Promise<void> {
    while (this.alive(id)) {
      if (this.busy) {
        await this.busy; // a tap is being handled
        continue;
      }
      if (this.onCall) {
        await this.onCall.done; // during a phone call DriveSafe does not listen at all
        continue;
      }
      this.machine.to('listening');
      this.abort = new AbortController();
      let heard;
      try {
        heard = await this.provider()!.listen(this.cfg().lang, this.abort.signal, (words) => this.patch({ partial: words }));
        this.fails = 0;
      } catch (e) {
        if (!this.alive(id)) break;
        if (this.busy) continue; // the tap interrupted listening on purpose
        if (e instanceof SpeechError && (e.code === 'no-speech' || e.code === 'aborted')) {
          this.patch({ partial: '' });
          continue; // silence costs nothing: keep listening while ON
        }
        if ((await this.onListenError(id, e)) === 'stop') return;
        await this.sleep(300);
        continue;
      }
      if (!this.alive(id)) break;
      this.patch({ engineUsed: heard.provider ?? 'browser', partial: '', noise: heard.noise ?? 'quiet' });
      // words typed by Wispr Flow are meant for DriveSafe: they never need "Orion"
      await this.handleUtterance(id, heard.text, heard.confidence, false, heard.language ?? null, heard.provider === 'wispr-flow',
        !!heard.nameHeard);
    }
    if (this.runId === id) this.endSession();
  }

  private async onListenError(id: number, e: unknown): Promise<'retry' | 'stop'> {
    const code = e instanceof SpeechError ? e.code : 'unknown';
    if (code === 'not-allowed') { await this.fail(id, 'micDenied'); return 'stop'; }
    if (code === 'audio-capture') { await this.fail(id, 'noMic'); return 'stop'; }
    if (code === 'unsupported' || code === 'provider-failed' || code === 'network') {
      // cloud engine unavailable (key not set / budget used / offline): use the next one, e.g. the free browser engine
      for (let i = this.pi + 1; i < this.providers.length; i++) {
        if (this.providers[i].isSupported()) {
          this.pi = i;
          this.patch({ providerName: this.providers[i].name, notice: t(this.cfg().lang, 'noticeFallback') });
          return 'retry';
        }
      }
      await this.fail(id, code === 'network' ? 'network' : 'noSupport');
      return 'stop';
    }
    if (++this.fails >= MAX_FAILS) { await this.fail(id, 'network'); return 'stop'; }
    return 'retry';
  }

  /* ---------- one sentence ---------- */

  private async handleUtterance(id: number, raw: string, confidence: number, typed: boolean,
    spokenLang: 'en' | 'hi' | 'mr' | 'kn' | null = null, deliberate = false, nameHeard = false): Promise<void> {
    const cfg = this.cfg();
    let text = raw;

    if (cfg.wakeRequired && !typed && !deliberate) {
      const w = stripWake(raw, nameHeard); // nameHeard: the phone also heard "Orion" in the sound
      // "Orion" alone opens a short window (DriveSafe says "जी?"): the next sentence is for DriveSafe
      const awake = this.now() < this.awakeUntil;
      const pending = this.context?.pending;
      const asking = !!pending && pending.ask !== 'request';
      // Every command and every answer starts with "Orion" ("Orion हाँ", "Orion ना"). Only safety needs no name:
      // SOS words, and the answers to the SOS / crash countdowns (a rider in trouble must not have to remember it).
      // The phone ringing is time-critical too: "उठाओ" / "काटो" answer "Rahul का कॉल है, उठाऊँ?" without the name
      // (only while it rings: the question is forgotten as soon as the call is answered, missed or ended).
      const safety = !!pending && (pending.intent === 'sos' || pending.intent === 'crash_check' || pending.intent === 'incoming_call');
      // background chatter, laughter, the radio: ignored on the device, never sent anywhere
      if (!w.woke && !awake && !safety && !isSosWords(raw)) return;
      // the rest of a sentence a pause cut in two: "Orion, show me route to" ... "Pune station"
      if (!w.woke && awake && this.held) text = `${this.held} ${raw}`;
      this.held = '';
      if (w.woke) {
        // "Orion ok" / "Orion ji" while DriveSafe asks yes or no: that is the answer, not just the name
        text = !w.rest && asking && w.said ? w.said : w.rest;
        if (!text) {
          this.awakeUntil = this.now() + WAKE_WINDOW_MS;
          this.patch({ awake: true });
          this.machine.to('processing');
          await this.say(id, t(cfg.lang, 'ack'));
          return;
        }
      }
      this.awakeUntil = 0;
      this.patch({ awake: false });
    }

    if (confidence > 0 && confidence < cfg.threshold && !typed) {
      // Never act on an uncertain transcript (and no server call). A short unsure result is usually road noise:
      // stay quiet instead of saying "say again?" every few seconds. Only a pending yes/no question is asked again;
      // in traffic DriveSafe says what will help ("speak up, closer to the phone").
      const waitingForYesNo = this.context?.pending?.ask === 'confirm';
      if (!waitingForYesNo && text.trim().split(/\s+/).length <= 2) return;
      this.showHeard(raw);
      this.machine.to('processing');
      await this.say(id, t(cfg.lang, this.snap.noise && this.snap.noise !== 'quiet' ? 'unclearNoisy' : 'unclear'));
      return;
    }
    this.showHeard(raw);
    this.machine.to('processing');
    await this.ask(id, { text, spoken_lang: spokenLang });
  }

  /** Sends one turn to the backend brain and carries out the answer. */
  private async ask(id: number, part: Pick<TurnRequest, 'event' | 'text' | 'spoken_lang' | 'caller' | 'call_info'>, soft = false): Promise<void> {
    const cfg = this.cfg();
    const epoch = this.callEpoch;
    let res: TurnResponse;
    try {
      res = await this.deps.brain({ ...part, lang: cfg.lang, context: this.context, profile: cfg.profile,
        noise: part.event ? 'quiet' : this.snap.noise, ...(cfg.lockLang ? { lock_lang: true } : {}) });
    } catch {
      if (soft || this.onCall) return;
      await this.fail(id, 'serverDown');
      return;
    }
    if (!this.alive(id) && !this.isTypedRun(id)) return;
    if (this.onCall || epoch !== this.callEpoch) return; // a call started / rang / ended meanwhile: drop this answer
    // "end" = this request is finished. The switch stays ON and DriveSafe keeps listening for the next one.
    // a finished turn forgets the question, but not the route Maps is guiding (a new place = change of route)
    this.context = res.session === 'end'
      ? (res.context?.navigating ? { pending: null, last_reply: null, misses: 0, navigating: res.context.navigating } : null)
      : res.context;
    this.patch({ pending: this.context?.pending?.intent ?? null, understoodBy: res.understood_by, ui: res.ui ?? null, action: res.action ?? this.snap.action, blocked: false });
    // DriveSafe did not understand, or asked an open question ("कहाँ जाना है?", "किसको?"): the rider's next words
    // are for DriveSafe, so for a few seconds they need no "Orion" (a pause had cut the sentence, or the rider is
    // answering). A not-understood half is kept and joined to the next clip. Yes / no still needs "Orion हाँ".
    const open = this.context?.pending?.ask;
    if (!res.action && part.text && (res.intent?.intent === 'unknown' || (open && open !== 'confirm' && open !== 'request'))) {
      this.awakeUntil = this.now() + WAKE_WINDOW_MS;
      this.held = res.intent?.intent === 'unknown' ? part.text : '';
      this.patch({ awake: true });
    }
    if (res.action?.type === 'read_calls') {
      // "who called me?": the phone reads its own call log, then the server says who it was (or "unknown number")
      const info = this.deps.readCalls ? await this.deps.readCalls().catch(() => null) : null;
      await this.ask(id, { event: 'call_info', call_info: info }, true);
      return;
    }
    if (res.action) {
      this.machine.to('executing');
      const opened = (this.deps.openAction ? this.deps.openAction(res.action) : this.deps.openUrl(res.action.web_url)) !== false;
      if (!opened) this.patch({ blocked: true }); // keep listening; the hand-off card shows "Open Maps"
      // answering a call: say nothing (the caller would hear DriveSafe); the call itself is the confirmation
      if (res.action.type === 'answer_call') return;
    }
    // the reply comes in the language the rider spoke (English question -> English answer and English voice)
    await this.say(id, res.reply, voiceLang(res.reply_lang, cfg.lang));
    // "Orion, band ho jao" / "drive mode band karo": say goodbye, then really switch OFF (like the switch)
    if (res.intent?.intent === 'end' && this.alive(id)) this.stop();
  }

  /* ---------- speaking ---------- */

  private async say(id: number, text: string, lang: Lang = this.cfg().lang): Promise<void> {
    if (!this.alive(id) && !this.isTypedRun(id)) return;
    if (this.onCall) return; // never speak into a phone call
    this.patch({ reply: text });
    this.machine.to('speaking');
    await this.deps.speak(text, lang);
  }

  private async fail(id: number, key: string): Promise<void> {
    if (this.runId !== id) return;
    this.machine.to('error');
    const text = t(this.cfg().lang, key);
    this.patch({ reply: text, notice: text });
    this.machine.to('speaking');
    await this.deps.speak(text, this.cfg().lang);
    if (this.runId === id) this.endSession();
  }

  private endSession(): void {
    this.active = false;
    this.abort?.abort();
    this.context = null;
    this.machine.forceIdle();
    this.patch({ active: false, awake: false, partial: '', noise: 'quiet', pending: null });
  }

  /* ---------- helpers ---------- */

  /** A bare "हाँ"/"ना" answering a card keeps the request ("Take me to Shivajinagar") as the transcript. */
  private showHeard(text: string): void {
    if (this.context?.pending?.ask === 'confirm' && isYesNo(text)) this.patch({ partial: '' });
    else this.patch({ heard: text, partial: '' });
  }

  private isTypedRun(id: number): boolean {
    return !this.active && this.runId === id && this.machine.state !== 'idle';
  }
  private provider(): SpeechProvider | undefined {
    return this.providers[this.pi];
  }
  private now(): number {
    return (this.deps.now ?? Date.now)();
  }
  private sleep(ms: number): Promise<void> {
    return (this.deps.sleep ?? ((m: number) => new Promise<void>((r) => setTimeout(r, m))))(ms);
  }
  private patch(p: Partial<Snapshot>): void {
    this.snap = { ...this.snap, ...p };
    this.listeners.forEach((f) => f());
  }
}
