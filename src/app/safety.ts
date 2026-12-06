import type { Contact, TurnRequest, TurnResponse } from '../core/types';
import { DriveSafeNative } from '../native/DriveSafeNative';
import { trace } from './debug';

/**
 * Safety wiring for the Android app: spoken SOS, the crash check and emergency contacts.
 *
 * Who does what:
 *   phone (android/.../Sos.java)  the countdown, the location SMS, the call. Works with no server and no web code.
 *   backend                        what to say and ask; when to arm, send or stop (the `sos` action, `profile_update`).
 *   this file                      tells the phone to stop the countdown when the conversation says the rider is
 *                                  fine, and saves emergency contacts the rider added by voice.
 */
type Brain = (req: TurnRequest) => Promise<TurnResponse>;

const isSafety = (intent: string | null | undefined): boolean => intent === 'sos' || intent === 'crash_check';

/**
 * true = the countdown on the phone must stop now. That is: DriveSafe had asked a safety question ("आप ठीक हैं?" /
 * "रोकना हो तो ना बोलिए"), and this answer closed it without sending the SOS (the rider said they are fine, said ना,
 * or asked for something else). An unclear answer keeps the question open, so the phone keeps counting.
 */
export function stopsCountdown(req: TurnRequest, res: TurnResponse): boolean {
  if (req.event === 'sos_fired') return false; // already sent
  return isSafety(req.context?.pending?.intent) && !isSafety(res.context?.pending?.intent) && res.action?.type !== 'sos';
}

export function withSafety(brain: Brain, onEmergencyContacts: (list: Contact[]) => void): Brain {
  return async (req) => {
    const res = await brain(req); // server down: this throws, nothing is stopped, the phone still sends the SOS
    if (req.event === 'crash') void DriveSafeNative.crashAck().catch(() => undefined); // we ask; the phone stays quiet
    const saved = res.profile_update?.emergency_contacts;
    if (saved) onEmergencyContacts(saved);
    if (stopsCountdown(req, res)) {
      trace('sos stop');
      void DriveSafeNative.sosCancel().catch(() => undefined);
    }
    return res;
  };
}

/** Keeps the phone's own copy of the emergency contacts in step, so an SOS works with no server. */
export function syncEmergencyContacts(list: Contact[]): void {
  void DriveSafeNative.setEmergency({ contacts: list.map(({ name, phone }) => ({ name, phone })) }).catch(() => undefined);
}
