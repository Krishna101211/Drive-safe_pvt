import { describe, expect, it } from 'vitest';
import { renderToString } from 'react-dom/server';
import Gallery from './Gallery';

/** Every Android screen of the glass design renders (design canvas "Android · glass, all screens"). */
describe('Android screens (glass design)', () => {
  const html = (name: string, theme: 'light' | 'dark' = 'light') => renderToString(<Gallery name={name} theme={theme} />);

  it('home OFF: the switch is off, the dock and the SOS button are there', () => {
    const h = html('off');
    expect(h).toContain('aria-checked="false"');
    expect(h).toContain('बोलने के लिए चालू करें');
    for (const s of ['रास्ता', 'कॉल', 'मैसेज', 'कैब', 'SOS']) expect(h).toContain(s);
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
  it('safety sheet: national numbers and setup again', () => {
    const h = html('safety');
    for (const s of ['112', '108', '100', '1033', 'सेटअप फिर से']) expect(h).toContain(s);
  });
  it('dark theme is applied to the whole app', () => {
    expect(html('off', 'dark')).toContain('data-theme="dark"');
  });
});
