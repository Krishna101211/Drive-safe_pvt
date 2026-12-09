import { describe, expect, it, vi } from 'vitest';
import { renderToStaticMarkup } from 'react-dom/server';
import COMMANDS from './commands.json';
import { commandsFor, HelpScreen, KeyPhrases, RotatingExample } from './HelpScreen';
import type { UiLang } from '../data/settings';

const LANGS: UiLang[] = ['hi', 'mr', 'kn', 'en'];

describe('What to say (HelpScreen, commands.json)', () => {
  it('every language teaches the same commands, and the name only where it is needed', () => {
    const intents = (l: UiLang) => commandsFor(l).items.map((i) => i.intent);
    for (const l of LANGS) expect(intents(l)).toEqual(intents('hi'));
    for (const l of LANGS) {
      for (const it of commandsFor(l).items) expect(it.say.includes('Orion')).toBe(it.orion !== false);
    }
    expect(Object.keys(COMMANDS).filter((k) => !k.startsWith('_')).sort()).toEqual([...LANGS].sort());
  });

  it.each(LANGS)('help screen in %s lists every command, incl. close Maps, answer a call and SOS', (lang) => {
    const html = renderToStaticMarkup(<HelpScreen lang={lang} onBack={vi.fn()} />);
    for (const it of commandsFor(lang).items) expect(html).toContain(it.what);
    expect(html).toContain('o-help-free'); // calls and SOS are marked: no "Orion" needed
  });

  it.each(LANGS)('setup tips in %s: close Maps, answer a call, call for help', (lang) => {
    const html = renderToStaticMarkup(<KeyPhrases lang={lang} />);
    const want = commandsFor(lang).items.filter((i) => ['close_maps', 'answer_call', 'sos'].includes(i.intent));
    expect(want).toHaveLength(3);
    for (const it of want) expect(html).toContain(it.what);
  });

  it('the home example starts with the first command and opens the list', () => {
    const html = renderToStaticMarkup(<RotatingExample lang="hi" onOpen={vi.fn()} />);
    expect(html).toContain(commandsFor('hi').items[0].what);
    expect(html).toContain(`aria-label="${commandsFor('hi').open}"`);
  });
});
