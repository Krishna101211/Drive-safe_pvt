import { describe, expect, it } from 'vitest';
import { WisprTextProvider } from './WisprTextProvider';

/** The Wispr box: Wispr Flow types the rider's words, DriveSafe takes them like heard speech. */
describe('Wispr Flow text provider', () => {
  it('hands typed words to the waiting conversation', async () => {
    const p = new WisprTextProvider();
    const heard = p.listen('hi', new AbortController().signal);
    expect(p.waiting).toBe(true);
    p.submit('  Shivajinagar chalo ');
    await expect(heard).resolves.toMatchObject({ text: 'Shivajinagar chalo', confidence: 1, provider: 'wispr-flow' });
    expect(p.waiting).toBe(false);
  });
  it('keeps words typed while DriveSafe was speaking', async () => {
    const p = new WisprTextProvider();
    p.submit('हाँ');
    await expect(p.listen('hi', new AbortController().signal)).resolves.toMatchObject({ text: 'हाँ' });
  });
  it('stops when switched off', async () => {
    const p = new WisprTextProvider();
    const a = new AbortController();
    const heard = p.listen('hi', a.signal);
    a.abort();
    await expect(heard).rejects.toMatchObject({ code: 'aborted' });
    expect(p.waiting).toBe(false);
  });
  it('ignores an empty box', () => {
    const p = new WisprTextProvider();
    p.submit('   ');
    expect(p.waiting).toBe(false);
  });
});
