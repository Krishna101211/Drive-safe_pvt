"""Contact names and dictated messages, tuned for Indian speech.

Speech-to-text writes the same name many ways: "राहुल", "Rahul", "Raahul"; "Shreyas" may come back as "Shrayas",
"Vaibhav" as "Vebhav". Riders save contacts in English letters, Hindi letters, or a mix. So names are compared by
SOUND, not spelling:
  1. Devanagari is converted to English letters (राहुल -> rahul).
  2. Spellings that sound alike become the same key (sh/s, v/w, ee/i, aa/a, ph/f, z/j, kh/k, double letters...).
  3. Exact or prefix match on those keys first; only if nothing matches, the closest-sounding names.

clean_message() removes the person and the command words from a dictated message:
  "मम्मी को बोलो खाना रख देना" -> "खाना रख देना";  "message Rahul" -> None (DriveSafe asks what to write).
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from .text import clean, normalize

# ---------------- Devanagari -> English letters (enough for names) ----------------

_VOWELS = {"अ": "a", "आ": "aa", "इ": "i", "ई": "ee", "उ": "u", "ऊ": "oo", "ए": "e", "ऐ": "ai", "ओ": "o", "औ": "au",
           "ऋ": "ri", "ऑ": "o", "ॲ": "e", "ऎ": "e", "ऒ": "o"}
_MATRAS = {"ा": "aa", "ि": "i", "ी": "ee", "ु": "u", "ू": "oo", "े": "e", "ै": "ai", "ो": "o", "ौ": "au", "ृ": "ri",
           "ॉ": "o", "ॅ": "e", "ॆ": "e", "ॊ": "o"}
_CONS = {"क": "k", "ख": "kh", "ग": "g", "घ": "gh", "ङ": "n", "च": "ch", "छ": "chh", "ज": "j", "झ": "jh", "ञ": "n",
         "ट": "t", "ठ": "th", "ड": "d", "ढ": "dh", "ण": "n", "त": "t", "थ": "th", "द": "d", "ध": "dh", "न": "n",
         "प": "p", "फ": "ph", "ब": "b", "भ": "bh", "म": "m", "य": "y", "र": "r", "ल": "l", "ळ": "l", "व": "v",
         "श": "sh", "ष": "sh", "स": "s", "ह": "h", "ऱ": "r"}
_VIRAMA = "्"
_NASAL = {"ं": "n", "ँ": "n", "ः": "h"}


def _translit_word(w: str) -> str:
    out: list[str] = []
    i, n = 0, len(w)
    while i < n:
        ch = w[i]
        if ch in _CONS:
            out.append(_CONS[ch])
            nxt = w[i + 1] if i + 1 < n else ""
            if nxt in _MATRAS:
                out.append(_MATRAS[nxt])
                i += 2
                continue
            if nxt == _VIRAMA:
                i += 2
                continue
            # inherent "a", dropped at the end of a word ("राहुल" -> rahul) unless after a conjunct ("आदित्य" -> aditya)
            at_end = i + 1 >= n or nxt in _NASAL and i + 2 >= n
            after_conjunct = i >= 2 and w[i - 1] == _VIRAMA
            if not at_end or after_conjunct:
                out.append("a")
            i += 1
            continue
        out.append(_VOWELS.get(ch) or _MATRAS.get(ch) or _NASAL.get(ch) or (ch if ch.isascii() else ""))
        i += 1
    return "".join(out)


def kannada_to_devanagari(text: str) -> str:
    """Kannada and Devanagari letters sit at the same places in Unicode (both follow the old Indian ISCII layout), so
    a Kannada name becomes Devanagari by a fixed shift: "ರಾಹುಲ್" -> "राहुल". Then the Devanagari rules below apply."""
    return "".join(chr(ord(ch) - 0x380) if "ಀ" <= ch <= "೿" else ch for ch in text)


def to_latin(text: str) -> str:
    """'राहुल शर्मा' -> 'rahul sharma' (approximate, for matching only)."""
    return " ".join(_translit_word(w) for w in normalize(kannada_to_devanagari(text)).split())


# ---------------- sound-alike key ----------------

_SOUND = [
    ("ksh", "x"), ("chh", "c"), ("ch", "c"), ("sh", "s"), ("ph", "f"), ("kh", "k"), ("gh", "g"), ("jh", "j"),
    ("th", "t"), ("dh", "d"), ("bh", "b"), ("w", "v"), ("z", "j"), ("q", "k"), ("ck", "k"), ("ee", "i"), ("oo", "u"),
    ("aa", "a"), ("ai", "e"), ("ay", "e"), ("ei", "e"), ("au", "o"), ("ou", "o"), ("y", "i"),
]


def sound_key(word: str) -> str:
    """'Shreyas' / 'Shrayas' / 'श्रेयस' -> close keys. Also merges double letters and a final 'a' / 'h'."""
    s = to_latin(word) if re.search(r"[ऀ-ॿಀ-೿]", word) else normalize(word)
    s = re.sub(r"[^a-z]", "", s)
    for a, b in _SOUND:
        s = s.replace(a, b)
    s = re.sub(r"(.)\1+", r"\1", s)  # "Pappu" -> "papu"
    if len(s) > 3 and s[-1] in "ah":  # "Shreya" ~ "Shrey", "Sneha" ~ "Sneh"
        s = s[:-1]
    return s


def _tokens(name: str) -> list[str]:
    return [k for k in (sound_key(t) for t in normalize(name).split()) if k]


# ---------------- matching ----------------

_NOISE = {"ji", "जी", "bhai", "भाई", "sir", "सर", "madam", "मैडम", "didi", "दीदी", "bhaiya", "भैया", "ko", "को",
          "sirf", "सिर्फ", "सिर्फ़", "just", "only", "wala", "wale", "wali", "वाला", "वाले", "वाली", "the",
          # Marathi: "ला" written apart, and respect words ("Rahul भाऊ", "Sunita ताई", "Patil साहेब")
          "ला", "la", "भाऊ", "bhau", "दादा", "dada", "ताई", "tai", "साहेब", "saheb", "राव", "rao", "मावशी", "mavshi",
          # Kannada: "ಗೆ" written apart, and respect words ("Rahul ಅಣ್ಣ", "Gopal ಸರ್", "Shilpa ಅಕ್ಕ")
          "ಗೆ", "ge", "ಅಣ್ಣ", "anna", "ಅಕ್ಕ", "akka", "ಸರ್", "ಮೇಡಂ", "ಅವರಿಗೆ", "avrige", "ಅವರ"}
MIN_SCORE = 0.75


# Marathi joins the ending to the name: "राहुलला" (to Rahul), "आईला", "दादांना", "सुरेशकडे", "राहुलचा".
_MR_NAME_ENDINGS = ("ांना", "कडे", "ला", "ना", "चा", "ची", "चे", "च्या")
# Kannada: "ರಾಹುಲ್ಗೆ" (to Rahul), "ಅಮ್ಮನಿಗೆ", "ಗೋಪಾಲ್ ಅವರಿಗೆ", "ರಾಹುಲ್ದು"
_KN_NAME_ENDINGS = ("ಅವರಿಗೆ", "ರಿಗೆ", "ನಿಗೆ", "ಳಿಗೆ", "ಗೆ", "ಕ್ಕೆ", "ಅವರ", "ದು")


def _strip_name_ending(word: str) -> str:
    if any("ಀ" <= ch <= "೿" for ch in word):
        for end in _KN_NAME_ENDINGS:
            if word.endswith(end) and len(word) - len(end) >= 2:
                return word[: -len(end)]
    elif any("ऀ" <= ch <= "ॿ" for ch in word):
        for end in _MR_NAME_ENDINGS:
            if word.endswith(end) and len(word) - len(end) >= 2:
                return word[: -len(end)]
    elif len(word) > 4 and word.endswith(("la", "na")):  # Roman Marathi: "Rahulla", "Aaila"
        return word[:-2]
    return word


def match_names(query: str, names: list[list[str]]) -> list[int]:
    """Index of the contacts whose name (or alias) sounds like `query`, best first.

    names[i] = the contact's name plus its aliases. Every word the rider said must match some word of the name:
    exact / prefix match on the sound key first; if no contact matches that way, the closest-sounding ones
    (score >= MIN_SCORE, and within 0.05 of the best, so 'Shrayas' -> 'Shreyas' but two similar names both come back).
    Marathi endings are tried only after the words as heard: "शीला" (a name) is never cut, "राहुलला" finds Rahul.
    """
    words = [w for w in normalize(query).split() if w not in _NOISE]
    stripped = [_strip_name_ending(w) for w in words]
    keys = [[t for nm in group for t in _tokens(nm)] for group in names]
    tries = [words] + ([stripped] if stripped != words else [])
    for ws in tries:
        q = [k for k in (sound_key(w) for w in ws) if k]
        r = _exact(q, keys, names)
        if r:
            return r
    for ws in tries:
        q = [k for k in (sound_key(w) for w in ws) if k]
        r = _closest(q, keys)
        if r:
            return r
    # last try: the consonant outline. Speech-to-text often swaps the soft sounds of a name it does not know
    # ("Kaiyala" heard as "Kavaly" / "Kavalyala"): drop vowels and v / y / h, keep the first letter and the rest.
    # Only a last resort, and DriveSafe still asks "Kaiyala ला कॉल करू?" before doing anything.
    for ws in tries:
        q = [k for k in (_outline(sound_key(w)) for w in ws) if len(k) >= 2]
        if not q:
            continue
        hits = [i for i, group in enumerate(names)
                if any(_outline(t) == qk for qk in q for nm in group for t in _tokens(nm))]
        if hits and len(q) == 1:
            return hits
    return []


def _outline(key: str) -> str:
    """'keial' (Kaiyala) / 'kavali' (Kavaly) -> 'kl': the first letter plus the hard consonants."""
    if not key:
        return ""
    return key[0] + re.sub(r"[aeiouvyh]", "", key[1:])


def _exact(q: list[str], keys: list[list[str]], names: list[list[str]]) -> list[int]:
    if not q:
        return []

    # a word matches the start of a name word only when it has 3+ letters: "पे" must not find "Peth"
    def hit(qk: str, t: str) -> bool:
        return t == qk or (len(qk) >= 3 and t.startswith(qk))

    exact = [i for i, ts in enumerate(keys) if ts and all(any(hit(qk, t) for t in ts) for qk in q)]
    if exact:
        # "Aditya Zope" said and saved exactly like that: it wins over "Aditya Zope Gym" / "... College"
        whole = [i for i in exact if any(_tokens(nm) == q for nm in names[i])]
        return whole or exact
    return []


def _closest(q: list[str], keys: list[list[str]]) -> list[int]:
    if not q:
        return []
    scored: list[tuple[float, int]] = []
    for i, ts in enumerate(keys):
        if not ts:
            continue
        per_word = [max(SequenceMatcher(None, qk, t).ratio() for t in ts) for qk in q if len(qk) >= 3]
        if per_word and min(per_word) >= MIN_SCORE:
            scored.append((min(per_word), i))
    if not scored:
        return []
    scored.sort(reverse=True)
    best = scored[0][0]
    return [i for s, i in scored if s >= best - 0.05]


# ---------------- dictated message ----------------

_MSG_WORDS = r"message|msg|मैसेज|मेसेज|संदेश|sms|एसएमएस|telegram|टेलीग्राम|whatsapp|व्हाट्सएप"
_VERBS = (r"bol do|bolo|bol|batao|bata do|bhejo|bhej do|bhej|karo|kar do|likho|likh do|kah do|keh do|kaho|"
          r"बोल दो|बोलो|बताओ|बता दो|बताइए|भेजो|भेज दो|करो|कर दो|लिखो|लिख दो|कह दो|कहो|send|tell|write")
_LEAD = re.compile(rf"^(?P<who>.{{1,40}}?)\s+(?:ko|को|se|से|ke liye|के लिए)\s+(?:(?:{_MSG_WORDS})\s+)?(?:(?:pe|पर|par)\s+)?"
                   rf"(?:(?:{_VERBS})\s+)?(?:(?:ki|कि|that|saying)\s+)?", re.IGNORECASE)
_LEAD_EN = re.compile(rf"^(?:send\s+(?:a\s+)?(?:{_MSG_WORDS})\s+to|tell|message|text)\s+(?P<rest>.+)$", re.IGNORECASE)
_THAT = re.compile(r"^(?:that|saying)\s+", re.IGNORECASE)


def _strip_english_lead(m: str, contact_name: str | None) -> str | None:
    """'Tell Vaibhav I will be late' -> 'I will be late'. The name is 1 or 2 words: keep whichever is the contact."""
    lead = _LEAD_EN.match(m)
    if not lead:
        return None
    words = lead.group("rest").split()
    for k in (2, 1):
        if len(words) > k and (not contact_name or _is_name(" ".join(words[:k]), contact_name)):
            return _THAT.sub("", " ".join(words[k:])).strip()
    return None
_TRAIL = re.compile(rf"\s+(?:(?:{_MSG_WORDS})\s+)?(?:{_VERBS})$", re.IGNORECASE)
_ONLY_COMMAND = re.compile(rf"^(?:(?:{_MSG_WORDS}|{_VERBS}|ki|कि|ko|को|to|a|the)\s*)+$", re.IGNORECASE)


def _is_name(text: str, contact_name: str | None) -> bool:
    """True when `text` is just the person's name (or a part of it)."""
    if not contact_name:
        return False
    return bool(match_names(text, [[contact_name]])) and len(normalize(text).split()) <= len(normalize(contact_name).split()) + 1


def clean_message(message: str | None, contact_name: str | None) -> str | None:
    """Removes the person and the command words; None when nothing is left to send."""
    if not message:
        return None
    m = clean(message)
    lead = _LEAD.match(m)
    if lead and (_is_name(lead.group("who"), contact_name) or not contact_name):
        m = m[lead.end():].strip()
    else:
        english = _strip_english_lead(m, contact_name)
        if english is not None:
            m = english
    m = _TRAIL.sub("", m).strip()
    if not m or _ONLY_COMMAND.match(m) or _is_name(m, contact_name):
        return None
    return m
