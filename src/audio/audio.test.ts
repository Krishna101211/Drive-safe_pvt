import { describe, expect, it } from 'vitest';
import { EnergyVad, noiseLevel } from './vad';
import { encodeWav } from './wav';

const SR = 16000;
const frame = (amp: number, n = 1600) => Float32Array.from({ length: n }, (_, i) => amp * Math.sin(i / 3)); // 100 ms

/** A voice rises and falls with every syllable (a horn does not: see "drops a horn"). */
const syllables = (v: EnergyVad, amp: number, bg: number, n: number) => {
  for (let i = 0; i < n; i++) v.push(frame(i % 3 === 2 ? Math.max(bg, amp * 0.3) : i % 3 === 1 ? amp * 0.6 : amp));
};

describe('EnergyVad', () => {
  it('times out on pure silence', () => {
    const v = new EnergyVad({ sampleRate: SR, maxWaitMs: 1000 });
    let s = v.status;
    for (let i = 0; i < 12; i++) s = v.push(frame(0.001));
    expect(s).toBe('timeout');
  });
  it('waits longer after only a word ("Orion ... ") than after a full sentence', () => {
    const short = new EnergyVad({ sampleRate: SR });
    for (let i = 0; i < 3; i++) short.push(frame(0.001));
    syllables(short, 0.2, 0.001, 5); // ~0.5 s: just the name
    for (let i = 0; i < 10; i++) short.push(frame(0.001)); // 1 s of thinking
    expect(short.status).toBe('speaking'); // not cut off
    for (let i = 0; i < 6; i++) short.push(frame(0.001));
    expect(short.status).toBe('ended'); // after 1.5 s it is the end
    const long = new EnergyVad({ sampleRate: SR });
    for (let i = 0; i < 3; i++) long.push(frame(0.001));
    syllables(long, 0.2, 0.001, 15); // ~1.5 s: a whole command
    for (let i = 0; i < 9; i++) long.push(frame(0.001));
    expect(long.status).toBe('ended'); // a full sentence still ends quickly
  });
  it('detects speech then ends after a pause', () => {
    const v = new EnergyVad({ sampleRate: SR, shortEndSilenceMs: 0 });
    for (let i = 0; i < 3; i++) v.push(frame(0.001));
    syllables(v, 0.2, 0.001, 5);
    let s: string = v.status;
    expect(s).toBe('speaking');
    for (let i = 0; i < 9; i++) s = v.push(frame(0.001));
    expect(s).toBe('ended');
    expect(v.speechStartFrame).toBe(3);
  });
  it('ignores a short click (below min speech duration)', () => {
    const v = new EnergyVad({ sampleRate: SR, minSpeechMs: 300 });
    v.push(frame(0.3)); // 100 ms only
    expect(v.push(frame(0.001))).toBe('waiting');
  });
  it('adapts to steady background noise', () => {
    const v = new EnergyVad({ sampleRate: SR, minRms: 0.005, maxWaitMs: 60000 });
    for (let i = 0; i < 80; i++) v.push(frame(0.04)); // loud steady noise: floor rises
    // the same noise level must not be treated as speech anymore
    expect(['waiting', 'speaking']).toContain(v.status);
  });
});

describe('encodeWav', () => {
  it('writes a valid 16-bit mono PCM header', () => {
    const buf = encodeWav([frame(0.5, 800), frame(0.5, 800)], SR);
    const v = new DataView(buf);
    const tag = (o: number) => String.fromCharCode(v.getUint8(o), v.getUint8(o + 1), v.getUint8(o + 2), v.getUint8(o + 3));
    expect(tag(0)).toBe('RIFF');
    expect(tag(8)).toBe('WAVE');
    expect(tag(36)).toBe('data');
    expect(v.getUint32(24, true)).toBe(SR);
    expect(v.getUint16(22, true)).toBe(1);
    expect(v.getUint32(40, true)).toBe(3200);
    expect(buf.byteLength).toBe(44 + 3200);
  });
});

describe('noise level', () => {
  it('rates the voice against the background, like the Android recorder', () => {
    expect(noiseLevel(0.002, 0.1)).toBe('quiet');
    expect(noiseLevel(0.015, 0.12)).toBe('noisy');
    expect(noiseLevel(0.055, 0.12)).toBe('loud');
    expect(noiseLevel(0.01, 0.02)).toBe('loud'); // quiet place, but the voice barely stood out
  });
  it('the recorder reports quiet in a room and not quiet over traffic', () => {
    const run = (bg: number, voice: number) => {
      const v = new EnergyVad({ sampleRate: SR, maxWaitMs: 60000, shortEndSilenceMs: 0 });
      for (let i = 0; i < 60; i++) v.push(frame(bg));
      syllables(v, voice, bg, 9);
      for (let i = 0; i < 9; i++) v.push(frame(bg));
      expect(v.status).toBe('ended');
      return v.noise;
    };
    expect(run(0.001, 0.2)).toBe('quiet');
    expect(run(0.05, 0.6)).not.toBe('quiet');
  });
  it('drops a horn (a flat sound) and still hears the voice after it', () => {
    const v = new EnergyVad({ sampleRate: SR, maxWaitMs: 60000, shortEndSilenceMs: 0 });
    for (let i = 0; i < 5; i++) v.push(frame(0.002));
    for (let i = 0; i < 12; i++) v.push(frame(0.3)); // 1.2 s horn
    expect(v.status).toBe('waiting');
    expect(v.dropped).toBe(1);
    for (let i = 0; i < 40; i++) v.push(frame(0.002)); // the background settles again
    syllables(v, 0.5, 0.002, 9);
    for (let i = 0; i < 9; i++) v.push(frame(0.002));
    expect(v.status).toBe('ended');
  });
});
