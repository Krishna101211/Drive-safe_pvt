import { describe, expect, it } from 'vitest';
import { renderToString } from 'react-dom/server';
import Gallery from './Gallery';

/** Every Android screen of the Orion design renders (design canvas "Android · Orion final (playable)"). */
describe('Android screens (Orion design)', () => {
  const html = (name: string, theme: 'light' | 'dark' = 'light', lang: 'hi' | 'mr' | 'en' | 'kn' = 'hi') =>
    renderToString(<Gallery name={name} theme={theme} lang={lang} />);
  const devanagari = /[ऀ-ॿ]/;

  it('home OFF: the switch is off, the dock and the ☰ menu button are there', () => {
    const h = html('off');
    expect(h).toContain('aria-checked="false"');
    expect(h).toContain('बोलने के लिए चालू करें');
    expect(h).toContain('aria-label="मेन्यू"');
    for (const s of ['रास्ता', 'कॉल', 'मैसेज', 'SOS']) expect(h).toContain(s);
    expect(h).not.toContain('कैब'); // the cab shortcut left the dock (design 04)
  });
  it('☰ menu: SOS, contacts, headset, language, vehicle, night theme, exit', () => {
    const h = html('menu');
    for (const s of ['SOS · मदद बुलाएँ', 'इमरजेंसी लोग · 2', 'हेडसेट', 'जुड़ा', 'हिन्दी', 'मराठी', 'English', 'बाइक', 'कार',
      'रात की थीम', 'DriveSafe से बाहर निकलें']) expect(h).toContain(s);
    expect(h).toMatch(/role="radio" aria-checked="true" aria-label="हिन्दी"/); // morph capsule: the chosen one grows
  });
  it('after ON: language and bike / car are asked every time', () => {
    const h = html('start');
    for (const s of ['शुरू करने से पहले', 'भाषा', 'गाड़ी', 'हिन्दी', 'मराठी', 'English', 'बाइक', 'कार', 'चालू करें']) expect(h).toContain(s);
  });
  it('the old dictation app is gone: no menu row, no typing box (design rule 4)', () => {
    for (const name of ['menu', 'on', 'off', 'start']) {
      expect(html(name), name).not.toMatch(/w[i]spr/i);
      expect(html(name), name).not.toContain('<textarea');
    }
  });
  it('SOS and crash screens have a back button', () => {
    expect(html('sos')).toContain('aria-label="पीछे · रोकें"');
    expect(html('crash')).toContain('aria-label="पीछे · ठीक हूँ"');
  });
  it('☰ menu: no "Orion" switch ("Orion" is always required) and four languages', () => {
    const h = html('menu');
    expect(h).not.toContain('“Orion” पहले');
    for (const l of ['हिन्दी', 'मराठी', 'ಕನ್ನಡ', 'English']) expect(h).toContain(l);
  });
  it('listening: the rider is told to start with "Orion"', () => {
    expect(html('on')).toContain('बोलिए, फिर काम बताइए');
  });
  it('Kannada means Kannada: no Hindi on the menu, the start sheet, home and the SOS people', () => {
    for (const name of ['off', 'menu', 'start', 'safety']) {
      // the language names and their letter marks (अ म ಕ A) themselves stay
      const h = html(name, 'light', 'kn').replace(/>(हिन्दी|मराठी|अ|म)</g, '><').replace(/aria-label="(हिन्दी|मराठी)"/g, '');
      expect(h, name).not.toMatch(devanagari);
      expect(h, name).toMatch(/[ಀ-೿]/);
    }
  });
  it('English means English only: no Hindi on the menu, the start sheet, home and the SOS people', () => {
    for (const name of ['off', 'menu', 'start', 'safety']) {
      // the language names and their letter marks (अ म ಕ A) themselves stay
      const h = html(name, 'light', 'en').replace(/>(हिन्दी|मराठी|ಕನ್ನಡ|अ|म|ಕ)</g, '><').replace(/aria-label="(हिन्दी|मराठी|ಕನ್ನಡ)"/g, '');
      expect(h, name).not.toMatch(devanagari);
      expect(h, name).not.toMatch(/[ಀ-೿]/);
    }
  });
  it('listening: what the rider said, the place in indigo, no box around it', () => {
    const h = html('listening');
    expect(h).toContain('aria-checked="true"');
    expect(h).toContain('<mark class="hl">शिवाजीनगर</mark>');
    expect(h).toContain('शोर ज़्यादा है');
  });
  it('yes / no card: question, ना and हाँ from the backend', () => {
    const h = html('confirm');
    expect(h).toContain('शिवाजीनगर चलें?');
    expect(h).toMatch(/ना<\/button>/);
    expect(h).toMatch(/हाँ<\/button>/);
  });
  it('hand-off and "try saying"', () => {
    expect(html('handoff')).toContain('Maps खोलें');
    expect(html('unclear')).toContain('पास में पेट्रोल पंप');
  });
  it('incoming call: known name, unknown number', () => {
    expect(html('incoming')).toContain('Rahul Sharma');
    expect(html('incoming')).toContain('उठाऊँ?');
    expect(html('unknown')).toContain('अनजान नंबर');
  });
  it('SOS countdown lists who gets the SMS and the call', () => {
    const h = html('sos');
    expect(h).toContain('मदद बुला रहा हूँ');
    expect(h).toContain('Aai');
    expect(h).toContain('SMS + कॉल');
    expect(h).toContain('SMS, फिर कॉल');
  });
  it('crash check: ठीक हूँ / मदद चाहिए with a 20 s countdown', () => {
    const h = html('crash');
    expect(h).toContain('आप ठीक हैं?');
    expect(h).toContain('>20<');
    expect(h).toContain('मदद चाहिए');
  });
  it('SOS people (☰ → इमरजेंसी लोग): add people by search or voice, national numbers, setup again', () => {
    const h = html('safety');
    for (const s of ['112', '108', '100', '1033', 'सेटअप फिर से']) expect(h).toContain(s);
    for (const s of ['मुसीबत में किसे बुलाऊँ?', 'नाम खोजें', 'aria-label="नाम बोलिए"', 'Aai', 'Vishal', 'हो गया']) expect(h).toContain(s);
  });
  it('the Orion sky, sphere and name on every home screen; ☰ is three lines, no headset button in the header', () => {
    const h = html('off');
    expect(h).toContain('class="or-sky');
    expect(h).toContain('or-sphere or-off');
    expect(h).toContain('Orion आराम कर रहा है');
    expect(h).toContain('<b>DriveSafe</b><i>ORION</i>');
    expect(h).toMatch(/d="M2 3h20".*d="M2 10h15".*d="M2 17h9"/); // ☰: long to short
    expect(html('listening')).toContain('or-sphere or-on');
    expect(h).not.toContain('हेडसेट माइक');
  });
  it('dark theme is applied to the whole app', () => {
    expect(html('off', 'dark')).toContain('data-theme="dark"');
  });
});
