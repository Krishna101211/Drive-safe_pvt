"""The languages DriveSafe supports, and how each engine names them."""
from __future__ import annotations

from typing import Literal

Lang = Literal["hi", "en", "hinglish", "mr", "kn"]
LANGS: tuple[Lang, ...] = ("hi", "en", "hinglish", "mr", "kn")

# Speech-to-text AUTO-DETECTS the language (tested 27 Nov): forcing Hindi turned English speech into garbage on
# Groq ("Call the customer" -> "जाओ अबस्तुमर"). Code-mix keeps English words in English, Hindi in Devanagari.
# Hinglish replies are written Devanagari + English words (e.g. "Navigation शुरू कर रहा हूँ।") so TTS reads them well.
ENGINE_CODES: dict[str, dict[str, str | None]] = {
    "hi": {"sarvam": "unknown", "sarvam_mode": "codemix", "groq": None, "tts": "hi-IN", "web": "hi-IN"},
    "en": {"sarvam": "unknown", "sarvam_mode": "codemix", "groq": None, "tts": "en-IN", "web": "en-IN"},
    "hinglish": {"sarvam": "unknown", "sarvam_mode": "codemix", "groq": None, "tts": "hi-IN", "web": "hi-IN"},
    # Marathi is told to the engine: auto-detect often hears Marathi as Hindi (same script, many shared words) and
    # then writes "जायचं" as "जायचा". codemix still keeps English words ("call", "Uber") in English.
    "mr": {"sarvam": "mr-IN", "sarvam_mode": "codemix", "groq": "mr", "tts": "mr-IN", "web": "mr-IN"},
    # Kannada (Bengaluru): its own script, told to the engine; codemix keeps "call", "Maps" in English letters
    "kn": {"sarvam": "kn-IN", "sarvam_mode": "codemix", "groq": "kn", "tts": "kn-IN", "web": "kn-IN"},
}

# Whisper (Groq) follows the style of its prompt. One mixed prompt keeps English in English and Hindi in Devanagari:
# tested: "Call the customer." -> English, "कस्टमर को कॉल करो" -> "Customer को call करो।"
WHISPER_PROMPT = "Take me to Shivajinagar by bike. Call the customer. मुझे बाइक से हिंजवडी जाना है। Customer को call करो।"
WHISPER_PROMPTS: dict[str, str] = {
    "hi": WHISPER_PROMPT, "en": WHISPER_PROMPT, "hinglish": WHISPER_PROMPT,
    "mr": "मला शिवाजीनगरला जायचं आहे. राहुलला फोन लाव. Customer ला call कर. हो, चालेल. नाही, नको.",
    "kn": "Orion, ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು. ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡು. Customer ಗೆ call ಮಾಡು. ಹೌದು, ಸರಿ. ಬೇಡ, ಇಲ್ಲ.",
}


def spoken_lang(code: str | None) -> str | None:
    """Engine language label -> 'en' / 'hi' ('en-IN' -> 'en'; 'hi-IN' -> 'hi'; 'mr-IN' -> 'mr')."""
    c = (code or "").strip().lower()
    if c.startswith("en"):
        return "en"
    if c.startswith("hi"):
        return "hi"
    if c.startswith("mr") or c == "marathi":
        return "mr"
    if c.startswith("kn") or c == "kannada":
        return "kn"
    return None


def codes(lang: str) -> dict[str, str]:
    return {"wispr": None, **ENGINE_CODES.get(lang, ENGINE_CODES["hi"])}  # type: ignore[dict-item]


# The app's language lock (picked after ON): each engine is told the language instead of guessing it. In traffic
# auto-detect flipped between Hindi, Marathi and English and the answers went wrong. codemix still keeps English
# words ("call", "location") as they are, so mixed sentences work.
_LOCKED = {"hi": "hi", "hinglish": "hi", "en": "en", "mr": "mr", "kn": "kn"}


def locked_codes(lang: str) -> dict[str, str]:
    code = _LOCKED.get(lang, "hi")
    return {**codes(lang), "sarvam": f"{code}-IN", "groq": code, "wispr": code}
