import { useEffect, useRef } from 'react';
import { DriveSafeNative, isNative } from '../native/DriveSafeNative';

/**
 * The Android back button / gesture. The handler returns true when it went back itself (previous setup step, a card
 * closed); otherwise DriveSafe goes to the background like the home button: it never closes in the middle of a ride.
 */
export function useBackButton(handler: () => boolean): void {
  const ref = useRef(handler);
  ref.current = handler;
  useEffect(() => {
    if (!isNative()) return;
    const sub = DriveSafeNative.addListener('backButton', () => {
      if (!ref.current()) void DriveSafeNative.minimize().catch(() => undefined);
    });
    return () => { void sub.then((h) => h.remove()); };
  }, []);
}
