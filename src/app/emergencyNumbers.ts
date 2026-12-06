import { DriveSafeNative } from '../native/DriveSafeNative';

/**
 * India's national emergency numbers. Android never lets an app dial these by itself, so a tap opens the phone's dial
 * screen with the number typed in and the rider presses the green button. (After an SOS where none of the rider's own
 * emergency contacts picked up, the phone opens the 112 dial screen by itself: android/.../Sos.java.)
 */
export const EMERGENCY_NUMBERS: { number: string; label: string; en: string }[] = [
  { number: '112', label: 'सभी इमरजेंसी', en: 'All emergencies' },
  { number: '108', label: 'एम्बुलेंस', en: 'Ambulance' },
  { number: '100', label: 'पुलिस', en: 'Police' },
  { number: '1033', label: 'हाईवे हेल्पलाइन', en: 'Highway helpline' },
];

export function dialEmergency(number: string): void {
  void DriveSafeNative.openUrl({ url: `tel:${number}` }).catch(() => undefined);
}
