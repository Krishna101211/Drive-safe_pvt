import { DriveSafeNative } from '../native/DriveSafeNative';

/**
 * India's national emergency numbers. Android never lets an app dial these by itself, so a tap opens the phone's dial
 * screen with the number typed in and the rider presses the green button. (After an SOS where none of the rider's own
 * emergency contacts picked up, the phone opens the 112 dial screen by itself: android/.../Sos.java.)
 */
export const EMERGENCY_NUMBERS: { number: string; label: string; en: string; kn: string }[] = [
  { number: '112', label: 'इमरजेंसी', en: 'Emergency', kn: 'ತುರ್ತು' },
  { number: '108', label: 'एम्बुलेंस', en: 'Ambulance', kn: 'ಆಂಬುಲೆನ್ಸ್' },
  { number: '100', label: 'पुलिस', en: 'Police', kn: 'ಪೊಲೀಸ್' },
  { number: '1033', label: 'हाईवे', en: 'Highway', kn: 'ಹೈವೇ' },
];

/** The number's name in the rider's language (Hindi labels serve Hindi and Marathi). */
export const numberLabel = (n: (typeof EMERGENCY_NUMBERS)[number], lang: string): string =>
  lang === 'en' ? n.en : lang === 'kn' ? n.kn : n.label;

export function dialEmergency(number: string): void {
  void DriveSafeNative.openUrl({ url: `tel:${number}` }).catch(() => undefined);
}
