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

describe('Orion said with an accent: one letter off, only at the start', () => {
  it('wakes on spellings no list holds', () => {
    expect(stripWake('औरियन पुणे स्टेशन चलो')).toMatchObject({ woke: true, rest: 'पुणे स्टेशन चलो' });
    expect(stripWake('ओरेयन शो मी रूट')).toMatchObject({ woke: true, rest: 'शो मी रूट' });
    expect(stripWake('oryon take me home')).toMatchObject({ woke: true, rest: 'take me home' });
    expect(stripWake('hey oriun call mom')).toMatchObject({ woke: true, rest: 'call mom' });
    expect(stripWake('ಓರೀಯನ್ ಮೆಜೆಸ್ಟಿಕ್')).toMatchObject({ woke: true });
  });
  it('never wakes on ordinary words or in the middle of a sentence', () => {
    expect(stripWake('onion le lo').woke).toBe(false);
    expect(stripWake('bhai kal aurion ke saath').woke).toBe(false);
    expect(stripWake('औरियन मॉल चलो').woke).toBe(false); // the mall, said with an accent
  });
});

describe('Orion heard in the SOUND too (on-device keyword spotting)', () => {
  it('a name the transcript mangled more counts only when the phone heard it', () => {
    expect(stripWake('oreo take me to pune station').woke).toBe(false); // text alone: two letters off
    expect(stripWake('oreo take me to pune station', true)).toMatchObject({ woke: true, rest: 'take me to pune station' });
    expect(stripWake('ओरायोन पुणे स्टेशन चलो', true)).toMatchObject({ woke: true, rest: 'पुणे स्टेशन चलो' });
  });
  it('real words and the mall stay what they are, even when the sound was close', () => {
    expect(stripWake('orient bell ka shop', true).woke).toBe(false);
    expect(stripWake('onion le lo', true).woke).toBe(false);
    expect(stripWake('oreon mall chalo', true).woke).toBe(false);
    expect(stripWake('take me to pune station', true).woke).toBe(false); // nothing name-like at the start
  });
});

describe('SOS without the name: only real distress', () => {
  it('short distress sentences and explicit phrases go through', () => {
    for (const t of ['bachao', 'help me', 'मदद करो', 'emergency', 'ಸಹಾಯ', 'मला वाचवा',
      'mera accident ho gaya jaldi ambulance bulao bhai please']) expect(isSosWords(t)).toBe(true);
  });
  it('a longer sentence that only mentions a word does not', () => {
    for (const t of ['help me find a petrol pump near the highway', 'kal hospital mein emergency ward dekha tha yaar',
      'bhai woh madad wala app kholo na abhi']) expect(isSosWords(t)).toBe(false);
  });
});
