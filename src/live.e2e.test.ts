/**
 * LIVE end-to-end: the app's real DriveController + real API client against a running backend (real Sarvam / Groq).
 * Skipped normally. Run with the backend on :3000:
 *   DS_LIVE_API=1 VITE_API_BASE=http://127.0.0.1:3000 npx vitest run src/live.e2e.test.ts
 * Only the microphone is scripted (FakeMic); everything after it is the code the Android app runs.
 */
import { describe, expect, it } from 'vitest';
import { DriveController, type DriveConfig } from './core/driveController';
import { postSpeak, postTranscribe, postTurn } from './api/client';
import { SpeechError, type SpeechProvider } from './speech/SpeechProvider';
import type { Action, Heard, Lang } from './core/types';

const LIVE = !!process.env.DS_LIVE_API;
const CONTACTS = [{ name: 'Rahul Sharma', phone: '+919999900001' }, { name: 'Aai', phone: '+919999900003', aliases: ['आई'] }];

class FakeMic implements SpeechProvider {
  readonly name = 'mic';
  constructor(private script: Heard[], private done: () => void) {}
  isSupported() { return true; }
  async listen(_l: string, signal: AbortSignal): Promise<Heard> {
    const next = this.script.shift();
    if (!next) {
      this.done();
      return new Promise((_, rej) => signal.addEventListener('abort', () => rej(new SpeechError('aborted'))));
    }
    return next;
  }
}

async function ride(lang: Lang, said: (string | Heard)[]) {
  const spoken: string[] = [];
  const actions: Action[] = [];
  const cfg: DriveConfig = { lang, threshold: 0.5, wakeRequired: false,
    profile: { city: 'Pune', vehicle: 'bike', home: 'Flat 4, Baner Road', places: [], contacts: CONTACTS } as never };
  let ctrl!: DriveController;
  const mic = new FakeMic(said.map((s) => (typeof s === 'string' ? { text: s, confidence: 0, provider: 'sarvam' } : s)),
    () => queueMicrotask(() => ctrl.stop()));
  ctrl = new DriveController(() => cfg, [mic], {
    brain: (req) => postTurn({ ...req, platform: 'android' }),
    speak: async (t) => { spoken.push(t); },
    cancelSpeech: () => undefined,
    openUrl: () => true,
    openAction: (a) => { actions.push(a); return true; },
    sleep: async () => undefined,
  });
  await ctrl.start();
  return { spoken, actions, snap: ctrl.getSnapshot() };
}

describe.skipIf(!LIVE)('LIVE app <-> backend', () => {
  it('Hindi: route by bike, then हाँ opens Maps (two-wheeler)', async () => {
    const r = await ride('hi', ['मुझे बाइक से हिंजवडी जाना है', 'हाँ']);
    expect(r.spoken[0]).toBe('बताइए, क्या करना है?');
    expect(r.spoken[1]).toContain('चलें?');
    expect(r.actions[0]?.type).toBe('directions');
    expect(r.actions[0]?.android_uri).toContain('mode=l');
  }, 60000);

  it('Marathi: call Rahul, हो places the call (auto, after the yes)', async () => {
    const r = await ride('mr', ['राहुलला फोन लाव', 'हो']);
    expect(r.spoken[0]).toBe('सांगा, काय करायचं?');
    expect(r.spoken[1]).toBe('Rahul Sharma ला कॉल करू?');
    expect(r.actions[0]?.type).toBe('call');
  }, 60000);

  it('Marathi: नको cancels, nothing is called', async () => {
    const r = await ride('mr', ['राहुलला फोन लाव', 'नको']);
    expect(r.actions).toHaveLength(0);
    expect(r.spoken.at(-1)).toBe('ठीक आहे, रद्द केलं.');
  }, 60000);

  it('English speaker in a Hindi app gets English', async () => {
    const r = await ride('hi', [{ text: 'Take me to Koregaon Park', confidence: 0, provider: 'sarvam', language: 'en' }]);
    expect(r.spoken[1]).toMatch(/^Go to .*Koregaon Park\?$/);
  }, 60000);

  it('noise-like unsure word is ignored silently; the conversation still works after it', async () => {
    const r = await ride('hi', [{ text: 'हम्म', confidence: 0.2, provider: 'groq' }, 'स्वारगेट चलो', 'हाँ']);
    expect(r.spoken).toHaveLength(3); // greeting, question, "starting the route" - nothing for the noise
    expect(r.actions[0]?.type).toBe('directions');
  }, 60000);

  it('unsure हाँ to a yes/no question: asked again, then a clear हाँ acts', async () => {
    const r = await ride('hi', ['राहुल को कॉल करो', { text: 'हाँ', confidence: 0.2, provider: 'groq' }, 'हाँ']);
    expect(r.spoken[2]).toBe('माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।');
    expect(r.actions).toHaveLength(1);
    expect(r.actions[0]?.type).toBe('call');
  }, 60000);

  it('the app transcribe client: real Sarvam voice in, text out; silence -> 422 (listen again)', async () => {
    const wav = await postSpeak('मला बाणेरला जायचं आहे', 'mr');
    const r = await postTranscribe(wav, 'mr', [], new AbortController().signal, 'Pune');
    expect(r.text).toMatch(/Baner|बाणेर/);
    expect(r.language).toBe('mr');
    const silence = new Uint8Array(44 + 32000 * 2);
    const v = new DataView(silence.buffer);
    'RIFF'.split('').forEach((ch, i) => v.setUint8(i, ch.charCodeAt(0)));
    v.setUint32(4, 36 + 64000, true);
    'WAVEfmt '.split('').forEach((ch, i) => v.setUint8(8 + i, ch.charCodeAt(0)));
    v.setUint32(16, 16, true); v.setUint16(20, 1, true); v.setUint16(22, 1, true); v.setUint32(24, 16000, true);
    v.setUint32(28, 32000, true); v.setUint16(32, 2, true); v.setUint16(34, 16, true);
    'data'.split('').forEach((ch, i) => v.setUint8(36 + i, ch.charCodeAt(0)));
    v.setUint32(40, 64000, true);
    await expect(postTranscribe(new Blob([silence], { type: 'audio/wav' }), 'hi', [], new AbortController().signal))
      .rejects.toMatchObject({ status: 422 });
  }, 60000);

  it('incoming call (Hindi): ask, हाँ -> answer_call; (Marathi) नको -> reject_call with the callback SMS', async () => {
    const base = { lang: 'hi' as Lang, profile: { city: 'Pune', vehicle: 'bike' as const, home: null, places: [] }, platform: 'android' as const };
    const q = await postTurn({ ...base, event: 'incoming_call', caller: { name: 'Rahul Sharma', phone: '+919999900001' } });
    expect(q.reply).toBe('Rahul Sharma का कॉल है, उठाऊँ?');
    const yes = await postTurn({ ...base, text: 'हाँ', context: q.context });
    expect(yes.action?.type).toBe('answer_call');
    const mq = await postTurn({ ...base, lang: 'mr', event: 'incoming_call', caller: { name: '', phone: '+918888800000' } });
    expect(mq.reply).toBe('अनोळखी नंबरवरून कॉल आहे, उचलू का?');
    const no = await postTurn({ ...base, lang: 'mr', text: 'नको', context: mq.context });
    expect(no.action?.type).toBe('reject_call');
    expect(no.action?.message).toBe('गाडी चालवतोय, नंतर कॉल करतो. (Riding, will call back)');
  }, 60000);
});
