import { describe, expect, it, vi } from 'vitest';

vi.mock('../native/DriveSafeNative', () => ({
  DriveSafeNative: {
    sosCancel: vi.fn(async () => ({ cancelled: true })),
    crashAck: vi.fn(async () => undefined),
    setEmergency: vi.fn(async () => undefined),
  },
}));

import { DriveController } from '../core/driveController';
import type { Action, Contact, TurnContext, TurnRequest, TurnResponse, Ui } from '../core/types';
import { toProfile, DEFAULTS } from '../data/settings';
import { DriveSafeNative } from '../native/DriveSafeNative';
import { stopsCountdown, syncEmergencyContacts, withSafety } from './safety';

const ui: Ui = { screen: 'listening', highlight: null, status: '', card: null, handoff: null, try_saying: [], tries: null };
const ctx = (intent: 'sos' | 'crash_check' | 'call' | null): TurnContext =>
  ({ pending: intent ? { ask: 'confirm', intent } : null, last_reply: null, misses: 0 });
const res = (over: Partial<TurnResponse>): TurnResponse => ({
  intent: { intent: 'x' }, reply: 'ok', reply_lang: 'hi-IN', action: null, context: ctx(null), session: 'end', expect: null,
  understood_by: 'rules', ui, ...over,
});
const req = (over: Partial<TurnRequest>): TurnRequest => ({ lang: 'hi', profile: toProfile(DEFAULTS), ...over });
const sos: Action = { type: 'sos', label: 'Mummy', web_url: 'tel:+91981', android_uri: 'tel:+91981', auto: true, delay_s: 0,
  contacts: [{ name: 'Mummy', phone: '+91981' }] };

describe('safety wiring', () => {
  it('stops the phone countdown only when the safety question was closed without an SOS', () => {
    // "ठीक हूँ" after a fall, "ना" after a spoken emergency, or another request: stop
    expect(stopsCountdown(req({ text: 'ठीक हूँ', context: ctx('crash_check') }), res({}))).toBe(true);
    expect(stopsCountdown(req({ text: 'ना', context: ctx('sos') }), res({}))).toBe(true);
    expect(stopsCountdown(req({ text: 'Rahul ko call karo', context: ctx('crash_check') }), res({ context: ctx('call') }))).toBe(true);
    // unclear answer: the question stays open, the phone keeps counting
    expect(stopsCountdown(req({ text: 'अं', context: ctx('crash_check') }), res({ context: ctx('crash_check') }))).toBe(false);
    // "मदद" / "हाँ": the SOS goes out now
    expect(stopsCountdown(req({ text: 'मदद', context: ctx('crash_check') }), res({ action: sos }))).toBe(false);
    // the phone already sent it; and ordinary turns never touch the countdown
    expect(stopsCountdown(req({ event: 'sos_fired', context: ctx('crash_check') }), res({}))).toBe(false);
    expect(stopsCountdown(req({ text: 'हाँ', context: ctx('call') }), res({}))).toBe(false);
    expect(stopsCountdown(req({ event: 'crash' }), res({ context: ctx('crash_check') }))).toBe(false);
  });

  it('tells the phone to stop, saves contacts added by voice, and answers the crash event', async () => {
    const saved: Contact[][] = [];
    const answers: TurnResponse[] = [
      res({ context: ctx('crash_check') }),
      res({}),
      res({ profile_update: { emergency_contacts: [{ name: 'Aditya', phone: '+91982' }] } }),
    ];
    const brain = withSafety(async () => answers.shift()!, (list) => saved.push(list));

    await brain(req({ event: 'crash' }));
    expect(DriveSafeNative.crashAck).toHaveBeenCalledTimes(1);
    expect(DriveSafeNative.sosCancel).not.toHaveBeenCalled();

    await brain(req({ text: 'ठीक हूँ', context: ctx('crash_check') }));
    expect(DriveSafeNative.sosCancel).toHaveBeenCalledTimes(1);

    await brain(req({ text: 'हाँ' }));
    expect(saved).toEqual([[{ name: 'Aditya', phone: '+91982' }]]);
  });

  it('never stops the countdown when the server cannot be reached', async () => {
    vi.mocked(DriveSafeNative.sosCancel).mockClear();
    const brain = withSafety(async () => { throw new Error('offline'); }, () => undefined);
    await expect(brain(req({ text: 'ठीक हूँ', context: ctx('crash_check') }))).rejects.toThrow();
    expect(DriveSafeNative.sosCancel).not.toHaveBeenCalled(); // the phone still sends the SOS when its countdown ends
  });

  it('sends emergency contacts with every turn and keeps a copy on the phone', () => {
    const list = [{ name: 'Mummy', phone: '+91981', aliases: ['मम्मी'] }];
    expect(toProfile({ ...DEFAULTS, emergencyContacts: list }).emergency_contacts).toEqual([{ name: 'Mummy', phone: '+91981' }]);
    syncEmergencyContacts(list);
    expect(DriveSafeNative.setEmergency).toHaveBeenCalledWith({ contacts: [{ name: 'Mummy', phone: '+91981' }] });
  });

  it('a hard fall joins the live conversation: the backend is asked with event "crash"', async () => {
    const sent: TurnRequest[] = [];
    let release: () => void = () => undefined;
    const ctrl = new DriveController(
      () => ({ lang: 'hi', profile: toProfile(DEFAULTS), threshold: 0.5, wakeRequired: false }),
      [{ name: 'fake', isSupported: () => true,
        listen: (_l, signal) => new Promise((_, reject) => {
          release = () => reject(Object.assign(new Error('aborted'), { code: 'aborted' }));
          signal.addEventListener('abort', () => release());
        }) }],
      {
        brain: async (r) => { sent.push(r); return res({ reply: 'आप ठीक हैं?', context: ctx(r.event === 'crash' ? 'crash_check' : null), session: 'continue' }); },
        speak: async () => undefined,
        cancelSpeech: () => undefined,
        openUrl: () => true,
      },
    );
    void ctrl.start();
    await new Promise((r) => setTimeout(r, 10));
    await ctrl.event('crash');
    expect(sent.map((r) => r.event ?? r.text)).toEqual(['start', 'crash']);
    expect(ctrl.getSnapshot().reply).toBe('आप ठीक हैं?');
    ctrl.stop();
  });
});
