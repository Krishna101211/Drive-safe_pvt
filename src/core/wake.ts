/**
 * "Orion": the assistant's name. The check runs on the device, BEFORE anything is sent to the server, so background
 * chatter, laughter and the radio never cost an API call and never trigger anything.
 *
 * Rules (driveController.handleUtterance):
 *   - "Orion, Aai ko call karo"     -> heard: "Aai ko call karo"
 *   - "Aai ko call karo"            -> ignored (no name)
 *   - "bachao" / "help" / "ಸಹಾಯ"    -> always heard: SOS never needs the name
 *   - an answer while DriveSafe is asking something ("हाँ", "Rahul") -> heard: the rider is answering DriveSafe
 *   - "Orion Mall chalo"            -> ignored: Orion Mall (Bengaluru) is a place; "Orion, Orion Mall chalo" works
 * Speech-to-text writes the name many ways ("O Ryan", "ओरायन", "ಓರಿಯನ್"): all of them count.
 * The backend has the same list (backend/app/nlu/lexicon.py ORION).
 */

export function normalize(text: string): string {
  return text
    .normalize('NFC')
    .toLowerCase()
    .replace(/[़‌‍]/g, '') // nukta, zero-width joiners ("ಸ್ಟೇಷನ್‌ಗೆ")
    .replace(/[.,!?;:"'()।॥-]/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

const YES_NO = new Set(['हाँ', 'हां', 'हा', 'जी', 'haan', 'haa', 'ha', 'han', 'yes', 'yeah', 'ok', 'okay', 'ठीक', 'ना', 'नहीं', 'नही',
  'nahi', 'nahin', 'na', 'no', 'हाँ जी', 'ठीक है', 'हो', 'होय', 'नाही', 'नको', 'ಹೌದು', 'ಹೂಂ', 'ಸರಿ', 'ಬೇಡ', 'ಇಲ್ಲ']);

/** "हाँ" / "nahi" / "ಹೌದು" alone: an answer to a yes/no card (the request stays on screen as the transcript). */
export function isYesNo(text: string): boolean {
  return YES_NO.has(normalize(text));
}

/** The name as speech-to-text writes it, in Latin, Devanagari and Kannada letters. */
export const ORION = ['orion', 'oriyan', 'oriyon', 'orian', 'orien', 'oreon', 'orean', 'oraiyan', 'orayan', 'o ryan', 'oh ryan',
  'o rion', 'o rayan', 'orions', 'ओरायन', 'ओरियन', 'ओरिओन', 'ओरीयन', 'ओरिअन', 'ओरियॉन', 'ओरायॅन', 'ओरीऑन', 'ओ रायन', 'ओ रियन',
  'ओरॉयन', 'ओराईन', 'ऑरियन', 'ऑरायन', 'ಓರಿಯನ್', 'ಒರಿಯನ್', 'ಓರಾಯನ್', 'ಒರಾಯನ್', 'ಓರಿಯಾನ್', 'ಓರಿಯೋನ್', 'ಓ ರಾಯನ್', 'ಓರಾಯ್ನ್',
  'ಆರಿಯನ್'];
const PREFIX = ['hey', 'hi', 'ok', 'okay', 'हे', 'हाय', 'ओके', 'ಹೇ', 'ಹಾಯ್', 'ಓಕೆ'];
/** after the name these make it the Bengaluru mall ("Orion Mall", "ओरायन मॉलला", "ಓರಿಯನ್ ಮಾಲ್‌ಗೆ"); before it, "Brigade Orion" */
const PLACE_NEXT_START = ['mall', 'maal', 'मॉल', 'माल', 'मोल', 'ಮಾಲ್', 'ಮಾಲ'];
const PLACE_NEXT = new Set(['avenue', 'east', 'एवेन्यू', 'ಅವೆನ್ಯೂ']);
const PLACE_BEFORE = new Set(['brigade', 'ब्रिगेड', 'ಬ್ರಿಗೇಡ್']);
/** said around the name, never a command: "arre Orion suno", "Orion ji", "ಓರಿಯನ್ ಗುರು" */
const FILLERS = new Set(['ji', 'jee', 'जी', 'bhai', 'भाई', 'please', 'plz', 'sun', 'suno', 'सुन', 'सुनो', 'arre', 'are', 'अरे', 'ऐ',
  'oye', 'ओए', 'yaar', 'यार', 'hey', 'हे', 'ಹೇ', 'ok', 'okay', 'ओके', 'ಗುರು', 'ಅಣ್ಣ', 'ಕೇಳು', 'ಕೇಳಿ', 'ರೀ', 'ऐका', 'ऐक']);

export const WAKE_PHRASES = [
  ...PREFIX.flatMap((p) => ORION.map((o) => `${p} ${o}`)), ...ORION,
  'hey drive safe', 'hey drivesafe', 'hi drive safe', 'हे ड्राइव सेफ', 'हे ड्राइवसेफ', 'हे ड्राईव सेफ', 'हे ड्राइव सेव', 'hey drive save',
].map(normalize).sort((a, b) => b.length - a.length); // longest first: "hey orion" before "orion"
const PHRASE_WORDS = WAKE_PHRASES.map((p) => p.split(' '));

const isPlaceAfter = (w: string | undefined): boolean =>
  !!w && (PLACE_NEXT.has(w) || PLACE_NEXT_START.some((m) => w.startsWith(m)));

/**
 * "Orion shivajinagar chalo" -> { woke: true, rest: "shivajinagar chalo" }; "Orion Mall chalo" -> woke: false.
 * Every time the name is said counts ("Orion! Orion! bachao" -> "bachao"); words said only to call it go too.
 */
export function stripWake(text: string): { woke: boolean; rest: string; said: string } {
  const n = normalize(text);
  const words = n.split(' ').filter(Boolean);
  const keep: string[] = [];
  let woke = false;
  for (let i = 0; i < words.length;) {
    const hit = PHRASE_WORDS.find((pw) => pw.every((w, k) => words[i + k] === w));
    if (hit && !isPlaceAfter(words[i + hit.length]) && !PLACE_BEFORE.has(words[i - 1] ?? '')) {
      woke = true;
      i += hit.length;
      continue;
    }
    keep.push(words[i]);
    i++;
  }
  if (!woke) return { woke: false, rest: n, said: n };
  // said = everything but the name ("Orion ok" -> "ok"): an answer to DriveSafe's question may be one of the fillers
  const said = keep.join(' ');
  while (keep.length && FILLERS.has(keep[0])) keep.shift();
  while (keep.length && FILLERS.has(keep[keep.length - 1])) keep.pop();
  return { woke: true, rest: keep.join(' '), said };
}

/** Emergency words in every language: they never need "Orion" (the backend decides what they mean). */
const SOS = ['emergency', 'sos', 's o s', 'bachao', 'help', 'help me', 'madad', 'accident', 'ambulance', 'i need help',
  'इमरजेंसी', 'एमरजेंसी', 'बचाओ', 'मदद', 'एक्सीडेंट', 'एम्बुलेंस', 'इमर्जन्सी', 'वाचवा', 'मदत', 'अपघात',
  'ಸಹಾಯ', 'ಕಾಪಾಡಿ', 'ಕಾಪಾಡು', 'ತುರ್ತು', 'ಎಮರ್ಜೆನ್ಸಿ', 'ಅಪಘಾತ', 'ಆಕ್ಸಿಡೆಂಟ್', 'ಆಂಬುಲೆನ್ಸ್'].map(normalize);

export function isSosWords(text: string): boolean {
  const padded = ` ${normalize(text)} `;
  return SOS.some((w) => padded.includes(` ${w} `));
}
