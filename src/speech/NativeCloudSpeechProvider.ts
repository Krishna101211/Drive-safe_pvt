import { ApiError, postTranscribe } from '../api/client';
import type { Heard, Lang } from '../core/types';
import { DriveSafeNative, isNative } from '../native/DriveSafeNative';
import { SpeechError, type SpeechErrorCode, type SpeechProvider } from './SpeechProvider';
import { trace } from '../app/debug';

const CODES: SpeechErrorCode[] = ['no-speech', 'aborted', 'not-allowed', 'audio-capture'];

function wavBlob(base64: string): Blob {
  const bin = atob(base64);
  const bytes = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
  return new Blob([bytes], { type: 'audio/wav' });
}

/**
 * Android: records ONE sentence natively (guide 4.1: AudioRecord + voice detection, inside DriveSafe's foreground
 * service, so it keeps working while Maps is on screen), then our server turns it into text with Sarvam / Groq.
 * The web recorder stops once the app is in the background; this one does not.
 */
export class NativeCloudSpeechProvider implements SpeechProvider {
  readonly name: string;

  constructor(
    private keyterms: () => string[] = () => [],
    /** the rider's city: only used to fix mis-heard place names */
    private city: () => string | null = () => null,
    /** loud background, or which mic was used: the app shows a hint */
    private onAudio: (info: { noisy: boolean; route: 'bluetooth' | 'phone' }) => void = () => undefined,
    /** lock = the language picked after ON; engine "wispr" = the rider's Wispr Flow switch (server has the key) */
    private opts: () => { lock?: boolean; engine?: 'wispr' } = () => ({}),
  ) {
    this.name = opts().engine === 'wispr' ? 'Wispr Flow' : 'Sarvam / Groq';
  }

  isSupported(): boolean {
    return isNative();
  }

  async listen(lang: Lang, signal: AbortSignal): Promise<Heard> {
    if (signal.aborted) throw new SpeechError('aborted');
    const onAbort = () => void DriveSafeNative.stopRecording().catch(() => undefined);
    signal.addEventListener('abort', onAbort);
    let wav: string;
    let noisy = false;
    let route: 'bluetooth' | 'phone' = 'phone';
    let noise: Heard['noise'];
    let nameHeard = false;
    try {
      // Adaptive end of sentence: after a full phrase 0.85 s of quiet ends it; while the rider has said only a word
      // or two ("Orion ..." and then thinking) it waits 1.5 s, so a pause after the name does not cut the command off
      const rec = await DriveSafeNative.recordUtterance({ endSilenceMs: 850, shortEndSilenceMs: 1500 });
      wav = rec.wav;
      noisy = rec.noisy;
      route = rec.route;
      noise = rec.noise;
      nameHeard = !!rec.orion;
      trace('recorded', { route: rec.route, noisy: rec.noisy, noise: rec.noise, snr: rec.snr, why: rec.why, orion: rec.orion });
      this.onAudio({ noisy: rec.noisy, route: rec.route });
    } catch (e) {
      if (signal.aborted) throw new SpeechError('aborted');
      const code = String((e as Error)?.message ?? 'unknown') as SpeechErrorCode;
      throw new SpeechError(CODES.includes(code) ? code : 'audio-capture', code);
    } finally {
      signal.removeEventListener('abort', onAbort);
    }
    if (signal.aborted) throw new SpeechError('aborted');
    try {
      const r = await postTranscribe(wavBlob(wav), lang, this.keyterms(), signal, this.city(), this.opts());
      const text = r.text.trim();
      trace('heard', { text, provider: r.provider, fixes: r.corrections });
      if (r.noisy && !noisy) this.onAudio({ noisy: true, route });
      if (!text) throw new SpeechError('no-speech');
      return { text, confidence: r.confidence, provider: r.provider, language: r.language, noise, nameHeard };
    } catch (e) {
      if (e instanceof SpeechError) throw e;
      if (signal.aborted) throw new SpeechError('aborted');
      if (e instanceof ApiError && e.status === 422) throw new SpeechError('no-speech');
      // 501 key not set / 503 budget used / 429 / offline: the phone's own recogniser takes over
      throw new SpeechError('provider-failed', e instanceof ApiError ? String(e.status) : 'network');
    }
  }
}
