"""Spoken settings: language, vehicle, theme and the Wispr Flow switch, changed while riding.

    "मराठीत बोल" / "English mein bolo" / "speak in Hindi"  -> {"lang": "mr" | "en" | "hi"}
    "मैं कार चला रहा हूँ" / "bike mode" / "मी बाईक चालवतोय"   -> {"vehicle": "car" | "bike"}
    "dark mode" / "रात की थीम" / "light mode"             -> {"theme": "dark" | "light"}
    "Wispr चालू करो" / "turn off Whisper"                 -> {"wispr": True | False}

Strict on purpose: a language or vehicle word alone is not enough ("मराठी गाणं लाव", "कार से घर चलो" are not
settings), so each needs a clear "speak in / I'm driving / mode" cue, and messages, calls and routes are left alone.
"""
from __future__ import annotations

from . import lexicon as L
from .text import normalize

# language names, matched as the start of a word: "मराठीत", "इंग्रजीत", "हिंदीमध्ये" are "Marathi/English/Hindi" + ending
_LANG_NAMES = {
    "en": ("english", "inglish", "angrezi", "angreji", "इंग्लिश", "इंग्लीश", "इंग्रजी", "अंग्रेजी", "अंग्रेज़ी", "ಇಂಗ್ಲಿಷ್",
           "ಇಂಗ್ಲೀಷ್"),
    "hi": ("hindi", "हिंदी", "हिन्दी", "ಹಿಂದಿ"),
    "mr": ("marathi", "मराठी", "ಮರಾಠಿ"),
    "kn": ("kannada", "kannad", "कन्नड", "कन्नड़", "ಕನ್ನಡ"),
}
_LANG_CUES = {"बोल", "बोलो", "बोलिए", "बोलिये", "बोला", "बोलें", "बोलना", "बोलत", "बात", "बोलशील", "speak", "talk", "language",
              "भाषा", "लैंग्वेज", "लँग्वेज", "switch", "change", "बदलो", "बदल", "बदला", "बदलून", "reply", "answer", "जवाब",
              "उत्तर", "bolo", "bol", "baat", "karo", "करो", "कर", "करा", "mein", "me", "में", "मे", "मध्ये", "madhe",
              "mode", "मोड", "सांग", "सांगा", "बताओ", "बताइए", "समझाओ",
              # Kannada: "ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡು", "ಭಾಷೆ ಬದಲಿಸು", "ಹಿಂದಿಯಲ್ಲಿ ಹೇಳು"
              "ಮಾತಾಡು", "ಮಾತಾಡಿ", "ಮಾತನಾಡು", "ಮಾತನಾಡಿ", "ಹೇಳು", "ಹೇಳಿ", "ಬದಲಿಸು", "ಬದಲಾಯಿಸು", "ಭಾಷೆ", "ಮೋಡ್",
              "maatadu", "matadu"}

_BIKE = {"bike", "बाइक", "बाईक", "scooter", "स्कूटर", "scooty", "स्कूटी", "motorcycle", "मोटरसाइकिल", "two-wheeler",
         "ಬೈಕ್", "ಸ್ಕೂಟರ್", "ಸ್ಕೂಟಿ"}
_CAR = {"car", "कार", "ಕಾರ್", "ಕಾರು"}
_VEHICLE_CUES = ("mode", "मोड", "चला रहा", "चला रही", "चलाता", "चलाती", "चालवतो", "चालवतोय", "चालवते", "चालवतेय",
                 "चालवत", "driving", "riding", "i am on", "i'm on", "im on", "vehicle", "वाहन", "gaadi", "गाडी",
                 "चला रहे", "चलाऊँगा", "चालवणार", "ಓಡಿಸ್ತಿದ್ದೀನಿ", "ಓಡಿಸುತ್ತಿದ್ದೇನೆ", "ಓಡಿಸ್ತೀನಿ", "ಮೋಡ್", "odistiddini")

_DARK = ("dark mode", "dark theme", "night mode", "night theme", "डार्क मोड", "डार्क थीम", "नाइट मोड", "नाईट मोड",
         "रात की थीम", "रात वाली थीम", "रात्रीची थीम", "dark करो", "डार्क करो", "डार्क कर", "ಡಾರ್ಕ್ ಮೋಡ್", "ಡಾರ್ಕ್ ಥೀಮ್",
         "ರಾತ್ರಿ ಥೀಮ್", "ನೈಟ್ ಮೋಡ್")
_LIGHT = ("light mode", "light theme", "day mode", "day theme", "लाइट मोड", "लाईट मोड", "लाइट थीम", "डे मोड",
          "दिन की थीम", "दिन वाली थीम", "दिवसाची थीम", "light करो", "लाइट करो", "लाईट कर", "ಲೈಟ್ ಮೋಡ್", "ಲೈಟ್ ಥೀಮ್",
         "ಹಗಲು ಥೀಮ್")

_WISPR = {"wispr", "whisper", "wisper", "wispar", "विस्पर", "व्हिस्पर", "विसपर", "व्हिसपर", "विस्पार", "ವಿಸ್ಪರ್", "ವಿಸ್ಪರ್‌"}
_ON = {"on", "chalu", "चालू", "शुरू", "start", "enable", "connect", "जोड़ो", "जोडो", "लगाओ", "सुरू", "use", "चालु", "ಆನ್", "ಶುರು"}
_OFF = {"off", "band", "बंद", "stop", "disable", "disconnect", "हटाओ", "नको", "बंद्ध", "ಆಫ್", "ಬಂದ್", "ಬೇಡ", "ನಿಲ್ಲಿಸು"}

# a sentence with these is a message, a call, a route or music, never a setting
_NOT_SETTINGS = {w for phrase in L.MESSAGE + L.CALL + L.NAV for w in normalize(phrase).split() if len(w) > 2} | {
    "गाना", "गाने", "गाणं", "गाणी", "song", "songs", "music", "म्यूजिक", "news", "न्यूज़", "न्यूज", "जाना", "जायचं",
    "जायचंय", "जायचे", "चलो", "चल", "le", "ले", "चलें", "ko", "को"}  # "Rahul को English में बोलो" = a message for Rahul
# verbs a setting uses too ("मराठीत बोल", "कार चला रहा हूँ") are not a reason to skip it
_NOT_SETTINGS -= {"करो", "कर", "करा", "बोलो", "बोल", "बोला", "बोलिए", "चला", "चलाओ", "karo", "kar", "bolo", "bol", "mode",
                   "बात", "सांग", "सांगा", "बताओ", "बताइए"}
_NEGATION = {"नहीं", "नही", "नाही", "नको", "not", "nahi", "nahin", "no"}
_MAX_WORDS = 8


def _has(text: str, phrases) -> bool:
    padded = f" {text} "
    return any(f" {normalize(p)} " in padded for p in phrases)


def _lang(words: list[str]) -> str | None:
    found: list[str] = []
    for w in words:
        for code, names in _LANG_NAMES.items():
            if any(w == n or (w.startswith(n) and not n.isascii()) for n in names):
                found.append(code)
    if len(set(found)) > 1:
        # "हिंदी नहीं, मराठी में बोलो": the language after the "not" wins; two languages without a "not" = unsure
        return found[-1] if any(w in _NEGATION for w in words) else None
    return found[0] if found else None


def settings_command(text: str) -> dict | None:
    """The setting the rider asked to change, or None. Only one setting per sentence."""
    t = normalize(text)
    words = t.split()
    if not words or len(words) > _MAX_WORDS:
        return None

    if any(w in _WISPR for w in words):
        if any(w in _OFF for w in words):
            return {"wispr": False}
        if any(w in _ON for w in words):
            return {"wispr": True}
        return None

    if _has(t, _DARK):
        return {"theme": "dark"}
    if _has(t, _LIGHT):
        return {"theme": "light"}

    if any(w in _NOT_SETTINGS for w in words):
        return None

    lang = _lang(words)
    if lang:
        others = [w for w in words if not any(w.startswith(n) for names in _LANG_NAMES.values() for n in names)]
        if any(len(w) > 3 and w.endswith("ला") and w != "मला" for w in others) or \
                any(len(w) > 3 and w.endswith(("ಗೆ", "ರಿಗೆ")) and w not in ("ನನಗೆ", "ನಂಗೆ") for w in others):
            return None  # "आईला मराठीत सांग" = a message for Aai; "मला मराठीत सांग" = speak Marathi to me
        if any(w in _LANG_CUES for w in others) or any(w.startswith(("बोल", "बात", "ಮಾತ")) for w in others):
            return {"lang": lang}
        return None

    bike, car = any(w in _BIKE for w in words), any(w in _CAR for w in words)
    if bike != car and _has(t, _VEHICLE_CUES):
        return {"vehicle": "bike" if bike else "car"}
    return None
