import { beforeEach, describe, expect, it, vi } from 'vitest';

// The phone's recorder and our server are faked: only the end-of-speech timing sent to the recorder is checked.
const record = vi.fn();
vi.mock('../native/DriveSafeNative', () => ({
  isNative: () => true,
  DriveSafeNative: { recordUtterance: (o: unknown) => record(o), stopRecording: () => Promise.resolve() },
}));
vi.mock('../api/client', () => ({
  ApiError: class extends Error { status = 0; },
  postTranscribe: () => Promise.resolve({ text: 'हाँ', confidence: 1, provider: 'sarvam', language: 'hi' }),
}));

const { NativeCloudSpeechProvider } = await import('./NativeCloudSpeechProvider');
const { answeringYesNo } = await import('../app/useAppDrive');

const clip = { wav: btoa('RIFF'), route: 'bluetooth', noisy: false, noise: 'quiet', snr: 20, why: 'speech', orion: false };

describe('a yes / no answer is acted on sooner', () => {
  beforeEach(() => { record.mockReset(); record.mockResolvedValue(clip); });

  it('while a yes / no question is open, 0.7 s of quiet ends the answer', async () => {
    const p = new NativeCloudSpeechProvider(() => [], () => null, () => undefined, () => ({ lock: true }), () => true);
    await p.listen('hi', new AbortController().signal);
    expect(record).toHaveBeenCalledWith({ endSilenceMs: 700, shortEndSilenceMs: 700 });
  });

  it('otherwise the pause after "Orion" still gets 1.5 s (the command is not cut off)', async () => {
    const p = new NativeCloudSpeechProvider(() => [], () => null, () => undefined, () => ({ lock: true }), () => false);
    await p.listen('hi', new AbortController().signal);
    expect(record).toHaveBeenCalledWith({ endSilenceMs: 850, shortEndSilenceMs: 1500 });
  });

  it('only a yes / no card counts as a question: listening, hand-off and OFF do not', () => {
    const card = { screen: 'confirm', card: { question: 'शिवाजीनगर चलें?' } };
    expect(answeringYesNo({ active: true, ui: card })).toBe(true);
    expect(answeringYesNo({ active: false, ui: card })).toBe(false);
    expect(answeringYesNo({ active: true, ui: { screen: 'listening', card: null } })).toBe(false);
    expect(answeringYesNo({ active: true, ui: { screen: 'handoff', card: null } })).toBe(false);
    expect(answeringYesNo({ active: true, ui: null })).toBe(false);
  });
});
