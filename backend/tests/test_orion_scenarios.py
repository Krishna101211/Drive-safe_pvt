""""Orion" the way riders really say it, in Hindi, Marathi, Kannada, English and Hinglish.

1. The shared sentence list (src/core/orion_cases.json): the phone (src/core/wake.ts) and this server must agree on
   what wakes DriveSafe, what is only the name, and what is a place / chatter.
2. Whole conversations: the name in different places and forms, then the request DriveSafe should act on.
Free rules only (no AI model), so these hold offline too.
"""
import asyncio
import json
from pathlib import Path

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Profile, TurnRequest

CASES = json.loads((Path(__file__).resolve().parents[2] / "src" / "core" / "orion_cases.json").read_text(encoding="utf8"))
CONTACTS = [Contact(name="Rahul Sharma", phone="+919999900001"), Contact(name="Aai", phone="+919999900002", aliases=["आई"]),
            Contact(name="Amma", phone="+919999900003"), Contact(name="Mummy", phone="+919999900004", aliases=["मम्मी"])]
PROFILE = Profile(city="Bengaluru", contacts=CONTACTS, emergency_contacts=[Contact(name="Amma", phone="+919999900003")])


def turn(text: str, lang: str, **kw):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=PROFILE, lock_lang=True, **kw)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


@pytest.mark.parametrize("said,rest", CASES["wakes"])
def test_wakes(said, rest):
    assert rules.strip_wake(said) == (True, rest)


@pytest.mark.parametrize("said", CASES["only_name"])
def test_only_the_name(said):
    assert rules.strip_wake(said) == (True, "")


@pytest.mark.parametrize("said", CASES["ignored"])
def test_ignored(said):
    assert rules.strip_wake(said)[0] is False


# ---- whole conversations: (language, what the rider says, expected intent, check on the slots) ----
SCENARIOS = [
    # Hindi / Hinglish
    ("hi", "Orion, Rahul ko call karo", "call", lambda r: r.context.pending.contact.name == "Rahul Sharma"),
    ("hi", "arre Orion suno, mummy ko call karo", "call", lambda r: r.context.pending.contact.name == "Mummy"),
    ("hi", "Rahul ko call karo Orion", "call", lambda r: r.context.pending.contact.name == "Rahul Sharma"),
    ("hi", "ओरियन, मुझे शिवाजीनगर जाना है", "directions", lambda r: r.context.pending.destination == "शिवाजीनगर"),
    ("hi", "Orion, Orion Mall chalo", "directions", lambda r: "orion mall" in r.context.pending.destination.lower()),
    ("hi", "Orion, paas mein petrol pump dikhao", "search_nearby", None),
    ("hi", "Orion, kisne call kiya tha", "last_call", None),
    ("hi", "Orion, Uber se airport chalo", "ride", None),
    ("hi", "Orion, Kannada mein bolo", "settings", lambda r: r.profile_update == {"settings": {"lang": "kn"}}),
    ("hi", "Orion bachao", "sos", None),
    # Marathi
    ("mr", "ओरायन, मला शिवाजीनगरला जायचं आहे", "directions", lambda r: r.context.pending.destination == "शिवाजीनगर"),
    ("mr", "ओरियन, आईला फोन लाव", "call", lambda r: r.context.pending.contact.name == "Aai"),
    ("mr", "ओरायन, ओरायन मॉलला जायचं", "directions", lambda r: "मॉल" in r.context.pending.destination),
    ("mr", "ओरायन, शेवटचा कॉल कोणाचा होता", "last_call", None),
    # Kannada
    ("kn", "ಓರಿಯನ್, ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು", "directions", lambda r: r.context.pending.destination == "ಕೋರಮಂಗಲ"),
    ("kn", "ಹೇ ಓರಿಯನ್, ಅಮ್ಮನಿಗೆ ಕಾಲ್ ಮಾಡು", "call", lambda r: r.context.pending.contact.name == "Amma"),
    ("kn", "ಓರಿಯನ್ ಗುರು, ಹತ್ತಿರದ ಪೆಟ್ರೋಲ್ ಬಂಕ್ ಹುಡುಕು", "search_nearby", None),
    ("kn", "ಓರಿಯನ್, ಯಾರು ಕಾಲ್ ಮಾಡಿದ್ರು", "last_call", None),
    ("kn", "Orion, ಹಿಂದಿಯಲ್ಲಿ ಮಾತಾಡು", "settings", lambda r: r.profile_update == {"settings": {"lang": "hi"}}),
    ("kn", "ಓರಿಯನ್ ಸಹಾಯ ಮಾಡಿ", "sos", None),
    # English
    ("en", "Hey Orion, take me to Indiranagar", "directions", lambda r: "indiranagar" in r.context.pending.destination.lower()),
    ("en", "Orion, take me to Orion Mall", "directions", lambda r: "orion mall" in r.context.pending.destination.lower()),
    ("en", "O Ryan, call Rahul", "call", lambda r: r.context.pending.contact.name == "Rahul Sharma"),
    ("en", "Orion, who called me", "last_call", None),
    ("en", "Orion dark mode", "settings", lambda r: r.profile_update == {"settings": {"theme": "dark"}}),
]


@pytest.mark.parametrize("lang,said,intent,check", SCENARIOS, ids=[s[1] for s in SCENARIOS])
def test_orion_conversations(lang, said, intent, check):
    r = turn(said, lang)
    assert r.intent["intent"] == intent, (r.intent, r.reply)
    assert "orion" not in (r.context.pending.contact.name.lower() if r.context.pending and r.context.pending.contact else "")
    if check:
        assert check(r), (r.context, r.profile_update)
    # the reply is in the rider's language (locked), never another one; a language change answers in the new one
    if (r.profile_update or {}).get("settings", {}).get("lang"):
        return
    if lang == "kn":
        assert any("ಀ" <= ch <= "೿" for ch in r.reply) or not r.reply
    if lang == "en":
        assert not any("ऀ" <= ch <= "ॿ" or "ಀ" <= ch <= "೿" for ch in r.reply)


def test_only_orion_asks_what_to_do():
    for lang, said in (("hi", "Orion"), ("kn", "ಓರಿಯನ್ ಗುರು"), ("en", "Hey Orion")):
        r = turn(said, lang)
        assert r.intent["intent"] == "wake" and r.context.pending.ask == "request"


# ---- yes / no answers: with the name, without it, in every language ----
ANSWERS = [
    ("hi", ["हाँ", "haa", "haan ji", "ha", "yes", "ok", "ठीक है", "Orion haa", "Orion yes", "Orion ok", "Orion ji",
            "ओरियन हाँ", "Orion haan karo"], ["ना", "nahi", "no", "Orion na", "Orion nahi", "ओरायन नहीं", "Orion no"]),
    ("mr", ["हो", "होय", "चालेल", "ओरायन हो", "Orion ho", "ओरियन चालेल"], ["नाही", "नको", "ओरायन नको", "Orion nako"]),
    ("kn", ["ಹೌದು", "ಸರಿ", "ಓರಿಯನ್ ಹೌದು", "Orion ಸರಿ", "ಓರಿಯನ್ ಓಕೆ"], ["ಬೇಡ", "ಇಲ್ಲ", "ಓರಿಯನ್ ಬೇಡ", "Orion ಇಲ್ಲ"]),
    ("en", ["yes", "yeah", "ok", "okay", "Orion yes", "Hey Orion yes", "Orion okay", "yes Orion"],
     ["no", "nope", "Orion no", "no Orion", "Orion cancel"]),
]
ASK = {"hi": "Orion, Rahul ko call karo", "mr": "ओरायन, आईला फोन लाव", "kn": "ಓರಿಯನ್, ಅಮ್ಮನಿಗೆ ಕಾಲ್ ಮಾಡು", "en": "Orion, call Rahul"}


@pytest.mark.parametrize("lang,yes,no", ANSWERS, ids=[a[0] for a in ANSWERS])
def test_yes_no_with_and_without_the_name(lang, yes, no):
    asked = turn(ASK[lang], lang)
    assert asked.context.pending and asked.context.pending.ask == "confirm", asked.reply
    for said in yes:
        r = turn(said, lang, context=asked.context)
        assert r.action and r.action.type == "call", (said, r.intent, r.reply)
    for said in no:
        r = turn(said, lang, context=asked.context)
        assert not r.action, (said, r.intent, r.reply)
