/**
 * "बोलकर क्या-क्या": what a rider can say, in their language. One source, src/app/commands.json, feeds this screen,
 * the rotating example under the home switch and the tips at the end of setup; backend/tests/test_commands_help.py
 * proves every phrase in it really works. Riders asked how to exit Maps, stop an SOS and answer a call: it is all here.
 */
import { useEffect, useState } from 'react';
import type { UiLang } from '../data/settings';
import { Back, Check } from '../ui/lineIcons';
import COMMANDS from './commands.json';
import { copy } from './copy';
import { Sky, WithOrion } from './orion';

export type Command = { what: string; say: string; then?: string; intent: string; orion?: boolean; tip?: boolean };
type Block = { title: string; open: string; items: Command[] };

export const commandsFor = (lang: UiLang): Block => (COMMANDS as unknown as Record<string, Block>)[lang] ?? (COMMANDS as unknown as Record<string, Block>).hi;

/** The full list: what it does, the words to say, and what follows ("फिर “Orion हाँ”", "Orion नहीं चाहिए"). */
export function HelpScreen({ lang, onBack }: { lang: UiLang; onBack: () => void }) {
  const c = copy(lang);
  const block = commandsFor(lang);
  return (
    <section className="o-menu" role="dialog" aria-label={block.title}>
      <Sky />
      <header className="o-menu-head">
        <button type="button" className="o-round o-glass" onClick={onBack} aria-label={c.backToMenu}><Back size={22} /></button>
        <div style={{ flex: 1, minWidth: 0 }}>
          <h2 style={{ margin: 0, fontSize: 26, lineHeight: 1.15 }}>{block.title}</h2>
        </div>
      </header>
      <ul className="o-help">
        {block.items.map((it) => (
          <li key={it.what} className={'o-help-row o-glass' + (it.orion === false ? ' o-help-free' : '')}>
            <b className="o-help-what">{it.what}</b>
            <span className="o-help-say" lang={lang}>“<WithOrion text={it.say} />”</span>
            {it.then && <span className="o-help-then">{it.then}</span>}
          </li>
        ))}
      </ul>
      <span className="o-menu-gap" />
      <button type="button" className="o-btn o-btn-main" style={{ flex: 'none', marginTop: 12 }} onClick={onBack}>
        <Check size={22} stroke={2.6} /> {c.done}
      </button>
    </section>
  );
}

/** Under the home switch: one example at a time, changing every few seconds; a tap opens the full list. */
export function RotatingExample({ lang, onOpen }: { lang: UiLang; onOpen: () => void }) {
  const items = commandsFor(lang).items;
  const [i, setI] = useState(0);
  useEffect(() => {
    const t = setInterval(() => setI((n) => (n + 1) % items.length), 3500);
    return () => clearInterval(t);
  }, [items.length]);
  const it = items[i % items.length];
  return (
    <button type="button" className="o-example o-soft o-example-btn" onClick={onOpen} aria-label={commandsFor(lang).open}>
      <span key={i} className="o-example-text" lang={lang}>
        {it.what}: “<WithOrion text={it.say} />”{it.orion === false && it.then ? ` · ${it.then.split('·').pop()?.trim()}` : ''}
      </span>
    </button>
  );
}

/** The few phrases a new rider must know (setup's last screen): items marked "tip" in commands.json. */
export function KeyPhrases({ lang }: { lang: UiLang }) {
  const tips = commandsFor(lang).items.filter((it) => it.tip && ['close_maps', 'answer_call', 'sos'].includes(it.intent));
  return (
    <ul className="o-help o-help-tips">
      {tips.map((it) => (
        <li key={it.what} className="o-help-row o-glass">
          <b className="o-help-what">{it.what}</b>
          <span className="o-help-say" lang={lang}>“<WithOrion text={it.say} />”</span>
          {it.then && <span className="o-help-then">{it.then}</span>}
        </li>
      ))}
    </ul>
  );
}
