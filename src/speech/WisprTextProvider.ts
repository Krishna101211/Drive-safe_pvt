import type { Heard, Lang } from '../core/types';
import { SpeechError, type SpeechProvider } from './SpeechProvider';

/**
 * Wispr Flow as the rider's ears (the Wispr switch in the ☰ menu, when the server has no Wispr API key).
 *
 * The rider speaks through the Wispr Flow app, Wispr Flow types the words into DriveSafe's "Wispr box", and the box
 * hands them here. To the conversation it looks like any speech engine: DriveSafe's own microphone stays off, the
 * answer is spoken by DriveSafe as usual, and yes / no questions work the same way.
 *
 * Text that arrives while DriveSafe is still speaking is kept and used as soon as it listens again.
 */
export class WisprTextProvider implements SpeechProvider {
  readonly name = 'Wispr Flow';
  private waiter: ((text: string) => void) | null = null;
  private queued: string[] = [];
  private listeners = new Set<(waiting: boolean) => void>();

  isSupported(): boolean {
    return true;
  }

  /** The Wispr box: one finished sentence from Wispr Flow. */
  submit(text: string): void {
    const t = text.trim();
    if (!t) return;
    if (this.waiter) {
      const w = this.waiter;
      this.waiter = null;
      this.emit();
      w(t);
    } else {
      this.queued.push(t);
    }
  }

  /** true while DriveSafe waits for the rider's words (the box shows "speak now"). */
  get waiting(): boolean {
    return this.waiter !== null;
  }

  onWaiting(fn: (waiting: boolean) => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private emit(): void {
    this.listeners.forEach((f) => f(this.waiting));
  }

  listen(_lang: Lang, signal: AbortSignal): Promise<Heard> {
    if (signal.aborted) return Promise.reject(new SpeechError('aborted'));
    const next = this.queued.shift();
    if (next) return Promise.resolve({ text: next, confidence: 1, provider: 'wispr-flow', language: null });
    return new Promise<Heard>((resolve, reject) => {
      const onAbort = () => {
        this.waiter = null;
        this.emit();
        reject(new SpeechError('aborted'));
      };
      signal.addEventListener('abort', onAbort, { once: true });
      this.waiter = (text) => {
        signal.removeEventListener('abort', onAbort);
        resolve({ text, confidence: 1, provider: 'wispr-flow', language: null });
      };
      this.emit();
    });
  }
}
