import type { Noise } from '../core/types';

export type VadStatus = 'waiting' | 'speaking' | 'ended' | 'timeout';

export type VadOptions = {
  sampleRate: number;
  /** minimum RMS that counts as speech (0..1). The adaptive noise floor raises it in loud places. */
  minRms?: number;
  /** speech must exceed noise floor by this factor */
  noiseFactor?: number;
  minSpeechMs?: number;
  endSilenceMs?: number;
  /** while the rider has said very little (just "Orion"), wait this long instead: a pause after the name is not the end */
  shortEndSilenceMs?: number;
  maxWaitMs?: number;
  maxSpeechMs?: number;
};

/** Same rule as the Android recorder (NoiseGate.java). Levels are 0..1. */
export function noiseLevel(noise: number, speech: number): Noise {
  const snr = 20 * Math.log10(Math.max(1e-6, speech) / Math.max(1e-6, noise));
  if (snr < 8 || noise > 0.045) return 'loud';
  if (snr < 15 || noise > 0.012) return 'noisy';
  return 'quiet';
}

export const rms = (f: Float32Array): number => {
  let s = 0;
  for (let i = 0; i < f.length; i++) s += f[i] * f[i];
  return Math.sqrt(s / Math.max(1, f.length));
};

/**
 * Small energy-based voice activity detector with an adaptive noise floor.
 * It only decides WHEN to stop recording and avoids sending silence to the cloud.
 * (Swap in Silero VAD later behind the same push() interface.)
 */
export class EnergyVad {
  private o: Required<VadOptions>;
  private floor = 0.005;
  private elapsedMs = 0;
  private speechMs = 0;
  private silenceMs = 0;
  private startedAtFrame = -1;
  private frames = 0;
  private noiseAtStart = 0.005;
  private voicedSum = 0;
  private voicedFrames = 0;
  private voicedMs = 0;
  private levels: number[] = [];
  status: VadStatus = 'waiting';

  constructor(o: VadOptions) {
    this.o = { minRms: 0.015, noiseFactor: 3, minSpeechMs: 150, endSilenceMs: 850, shortEndSilenceMs: 1500, maxWaitMs: 6000, maxSpeechMs: 10000, ...o };
  }

  /** Index of the first frame that contained speech (-1 if none yet). */
  get speechStartFrame(): number {
    return this.startedAtFrame;
  }

  /** How far the voice stood above the background: DriveSafe asks the rider to speak up when it was not much. */
  get noise(): Noise {
    return noiseLevel(this.noiseAtStart, this.voicedFrames ? this.voicedSum / this.voicedFrames : 0);
  }

  /** Flat sounds (horn, engine) thrown away so far. */
  dropped = 0;

  private voiced(level: number, ms: number): void {
    this.voicedSum += level;
    this.voicedFrames++;
    this.voicedMs += ms;
    this.levels.push(level);
  }

  /** A horn stays at full level almost all the time; a voice is there only at the top of each syllable. */
  private flat(): boolean {
    if (this.voicedMs < 400) return false;
    const peak = Math.max(...this.levels);
    return this.levels.filter((l) => l * 1.4 >= peak).length >= this.levels.length * 0.8;
  }

  push(frame: Float32Array): VadStatus {
    if (this.status === 'ended' || this.status === 'timeout') return this.status;
    const ms = (frame.length / this.o.sampleRate) * 1000;
    const level = rms(frame);
    const threshold = Math.max(this.o.minRms, this.floor * this.o.noiseFactor);
    const loud = level > threshold;
    this.elapsedMs += ms;

    if (this.status === 'waiting') {
      if (loud) {
        this.speechMs += ms;
        if (this.startedAtFrame < 0) {
          this.startedAtFrame = this.frames;
          this.noiseAtStart = this.floor;
          this.voicedSum = 0;
          this.voicedFrames = 0;
          this.voicedMs = 0;
          this.levels = [];
        }
        this.voiced(level, ms);
        if (this.speechMs >= this.o.minSpeechMs) this.status = 'speaking';
      } else {
        this.speechMs = 0;
        this.startedAtFrame = -1;
        this.floor = this.floor * 0.95 + level * 0.05; // learn the background noise level
        if (this.elapsedMs >= this.o.maxWaitMs) this.status = 'timeout';
      }
    } else if (this.status === 'speaking') {
      this.speechMs += ms;
      this.silenceMs = loud ? 0 : this.silenceMs + ms;
      if (loud) this.voiced(level, ms);
      const voicedMs = this.speechMs - this.silenceMs;
      const endAfter = voicedMs < 1000 ? Math.max(this.o.endSilenceMs, this.o.shortEndSilenceMs ?? 0) : this.o.endSilenceMs;
      const ended = this.silenceMs >= endAfter || this.speechMs >= this.o.maxSpeechMs;
      if (this.flat() && (ended || this.voicedMs >= 1000)) {
        // a horn or a roar of traffic, not a voice: drop it and treat that level as the new background
        this.floor = Math.max(this.floor, (this.voicedSum / this.voicedFrames / this.o.noiseFactor) * 1.2);
        this.status = 'waiting';
        this.speechMs = 0;
        this.silenceMs = 0;
        this.startedAtFrame = -1;
        this.dropped++;
      } else if (ended) this.status = 'ended';
    }
    this.frames++;
    return this.status;
  }
}
