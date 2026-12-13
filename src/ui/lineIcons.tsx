/**
 * Line icons of the glass design (design canvas "Android · glass, all screens"): 24 px grid, round caps, drawn with
 * currentColor so a parent sets the colour. Our own simple shapes: never another company's logo, never emoji.
 */
import type { ReactNode } from 'react';

type P = { size?: number; stroke?: number; className?: string };

const line = (paths: ReactNode) => function Icon({ size = 24, stroke = 2.2, className }: P) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth={stroke}
      strokeLinecap="round" strokeLinejoin="round" className={className} aria-hidden="true" focusable="false">
      {paths}
    </svg>
  );
};

export const Mic = line(<><path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3z" /><path d="M19 11a7 7 0 0 1-14 0" /><path d="M12 18v3" /></>);
export const Check = line(<path d="M20 6 9 17l-5-5" />);
export const Cross = line(<><path d="M18 6 6 18" /><path d="m6 6 12 12" /></>);
export const Back = line(<><path d="M19 12H5" /><path d="m12 19-7-7 7-7" /></>);
export const Plus = line(<><path d="M12 5v14" /><path d="M5 12h14" /></>);
export const Search = line(<><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></>);
export const Pin = line(<><path d="M12 21s-7-6.2-7-12a7 7 0 0 1 14 0c0 5.8-7 12-7 12z" /><circle cx="12" cy="9" r="2.5" /></>);
export const Phone = line(<path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z" />);
/** hang up: the same handset turned 135° (design §10) — decline a call */
export const PhoneDown = line(<g transform="rotate(135 12 12)"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z" /></g>);
/** the SOS siren (home dock, design §10) */
export const Siren = line(<><path d="M7 18v-6a5 5 0 1 1 10 0v6" /><path d="M5 21a1 1 0 0 0 1-1v-1a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v1a1 1 0 0 0 1 1z" />
  <path d="M21 12h1M2 12h1M12 2v1M18.5 4.5l-.7.7M5.5 4.5l.7.7" /><path d="M10 12a2 2 0 0 1 2-2" /></>);
export const Message = line(<path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />);
export const Cab = line(<><path d="M4 17V12l2.2-5h11.6L20 12v5z" /><path d="M4 12h16" /><circle cx="7.5" cy="17.5" r="1.8" /><circle cx="16.5" cy="17.5" r="1.8" /></>);
export const Car = line(<><path d="M5 16V12l2-5h10l2 5v4z" /><path d="M5 12h14" /><path d="M6 16v3M18 16v3" /><circle cx="8.5" cy="14" r="0.8" /><circle cx="15.5" cy="14" r="0.8" /></>);
/** a motorcycle (Indian commuter bike: flat seat, tank, round headlight, exhaust, thick wheels), never a bicycle (design §10) */
export const Bike = line(<>
  <circle cx="5" cy="16.6" r="3.3" strokeWidth={2.3} /><circle cx="19" cy="16.6" r="3.3" strokeWidth={2.3} />
  <circle cx="5" cy="16.6" r="1" fill="currentColor" stroke="none" /><circle cx="19" cy="16.6" r="1" fill="currentColor" stroke="none" />
  <path fill="currentColor" stroke="none" d="M2.2 11.3c0-.5.4-.8.9-.8h6.6c.5-1.4 1.7-2.2 3.3-2.2h2.4l1.5 1.7-1.6 2.4h-2.1l-.9 3.4H9.4l-1-2.6H4.6c-1.3 0-2.4-.9-2.4-1.9z" />
  <path d="M8.6 13.4 5 16.6M16.4 8.8l2.6 7.8M14.6 6.6h2.6l-.8 2.2M10.2 16.6h4.6" strokeWidth={2} />
  <circle cx="18.3" cy="10.2" r="1.25" fill="currentColor" stroke="none" />
</>);
export const People = line(<><circle cx="9" cy="8" r="3.5" /><path d="M2.5 20a6.5 6.5 0 0 1 13 0" /><path d="M16 4.5a3.5 3.5 0 0 1 0 7" /><path d="M18 14.5a6.5 6.5 0 0 1 3.5 5.5" /></>);
export const Layers = line(<><path d="m12 3 9 5-9 5-9-5z" /><path d="m3 13 9 5 9-5" /></>);
export const Shield = line(<><path d="M12 3 4 6v6c0 4.5 3.4 8.2 8 9 4.6-.8 8-4.5 8-9V6z" /><path d="m9 12 2 2 4-4" /></>);
export const Headset = line(<><path d="M3 18v-6a9 9 0 0 1 18 0v6" /><path d="M21 19a2 2 0 0 1-2 2h-1v-6h3z" /><path d="M3 19a2 2 0 0 0 2 2h1v-6H3z" /></>);
export const Speaker = line(<><path d="M11 5 6 9H3v6h3l5 4z" /><path d="M15.5 8.5a5 5 0 0 1 0 7" /></>);
export const Warning = line(<><path d="M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0z" /><path d="M12 9v4" /><path d="M12 17h.01" /></>);
export const Send = line(<path d="m3 11 19-9-9 19-2-8z" />);
export const Moon = line(<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z" />);
export const Sun = line(<><circle cx="12" cy="12" r="4" /><path d="M12 2v2" /><path d="M12 20v2" /><path d="m4.9 4.9 1.4 1.4" /><path d="m17.7 17.7 1.4 1.4" /><path d="M2 12h2" /><path d="M20 12h2" /><path d="m4.9 19.1 1.4-1.4" /><path d="m17.7 6.3 1.4-1.4" /></>);
export const Question = line(<><path d="M9 9a3 3 0 1 1 4.2 2.8c-.8.4-1.2 1-1.2 1.9v.6" /><path d="M12 18h.01" /></>);
export const Settings = line(<><circle cx="12" cy="12" r="3" /><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" /></>);
/** three lines: the side menu */
export const Menu = line(<><path d="M4 6h16" /><path d="M4 12h16" /><path d="M4 18h16" /></>);
/** leave the app */
export const Power = line(<><path d="M12 3v8" /><path d="M6.4 6.6a8 8 0 1 0 11.2 0" /></>);
export const Chevron = line(<path d="m9 6 6 6-6 6" />);
/** a four-point star: Orion, the assistant's name */
export const Star = line(<path d="M12 3c.6 4.6 2.4 6.4 7 7-4.6.6-6.4 2.4-7 7-.6-4.6-2.4-6.4-7-7 4.6-.6 6.4-2.4 7-7z" />);
/** a five-point star: the "Orion" first switch (design AN-06) */
export const Star5 = line(<path d="m12 3 2.6 5.6 6.1.7-4.5 4.2 1.2 6L12 16.6 6.6 19.5l1.2-6L3.3 9.3l6.1-.7z" />);
/** a round arrow: setup again */
export const Refresh = line(<><path d="M21 12a9 9 0 1 1-3-6.7L21 8" /><path d="M21 3v5h-5" /></>);
/** a door with an arrow: leave DriveSafe */
export const Logout = line(<><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" /><path d="m16 17 5-5-5-5" /><path d="M21 12H9" /></>);
