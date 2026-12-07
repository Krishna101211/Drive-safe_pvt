import { describe, expect, it } from 'vitest';
import { isSosWords, normalize, stripWake } from './wake';

describe('wake phrase (checked on the device, before any server call)', () => {
  it('normalizes Hindi and English', () => {
    expect(normalize('फ़ोन करो।')).toBe('फोन करो');
    expect(normalize('  Hey,  Drive Safe!! ')).toBe('hey drive safe');
  });
  it('detects and strips', () => {
    expect(stripWake('Hey Drive Safe, Shivajinagar chalo')).toMatchObject({ woke: true, rest: 'shivajinagar chalo' });
    expect(stripWake('हे ड्राइव सेफ')).toMatchObject({ woke: true, rest: '' });
    expect(stripWake('please hey drive safe go home')).toMatchObject({ woke: true, rest: 'go home' });
    expect(stripWake('navigate home').woke).toBe(false);
  });
});

import cases from './orion_cases.json';

/** "Orion" the way riders really say it. The same list is checked on the server (backend/tests/test_orion_scenarios.py). */
describe('Orion: the assistant name, on the phone', () => {
  it.each(cases.wakes as [string, string][])('wakes: %s', (said, rest) => {
    expect(stripWake(said)).toMatchObject({ woke: true, rest });
  });
  it.each(cases.only_name)('only the name: %s', (said) => {
    expect(stripWake(said)).toMatchObject({ woke: true, rest: '' });
  });
  it.each(cases.ignored)('ignored (place / chatter): %s', (said) => {
    expect(stripWake(said).woke).toBe(false);
  });
  it('SOS words never need the name, in every language', () => {
    for (const s of ['bachao', 'मदद करो', 'मला वाचवा', 'ಸಹಾಯ ಮಾಡಿ', 'I need help', 'accident ho gaya']) expect(isSosWords(s)).toBe(true);
    for (const s of ['Rahul ko call karo', 'ghar chalo', 'ಮನೆಗೆ ಹೋಗೋಣ']) expect(isSosWords(s)).toBe(false);
  });
});
