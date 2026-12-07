"""The app's language lock (picked after ON) and settings changed by voice while riding."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.languages import locked_codes
from app.nlu.settings_cmd import settings_command
from app.schemas import Contact, Profile, TurnRequest

PROFILE = Profile(city="Pune", emergency_contacts=[Contact(name="Aai", phone="+919999900002")])


def turn(text: str, lang: str = "hi", lock: bool = True, **kw):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=PROFILE, lock_lang=lock, **kw)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


@pytest.mark.parametrize("said,want", [
    ("मराठीत बोल", {"lang": "mr"}),
    ("मला मराठीत सांग", {"lang": "mr"}),
    ("English mein bolo", {"lang": "en"}),
    ("speak in Hindi", {"lang": "hi"}),
    ("हिंदी नहीं, मराठी में बोलो", {"lang": "mr"}),
    ("change language to marathi", {"lang": "mr"}),
    ("मैं कार चला रहा हूँ", {"vehicle": "car"}),
    ("मी बाईक चालवतोय", {"vehicle": "bike"}),
    ("bike mode", {"vehicle": "bike"}),
    ("dark mode", {"theme": "dark"}),
    ("रात की थीम लगाओ", {"theme": "dark"}),
    ("light mode", {"theme": "light"}),
    ("Wispr चालू करो", {"wispr": True}),
    ("turn off whisper", {"wispr": False}),
])
def test_settings_commands(said, want):
    assert settings_command(said) == want


@pytest.mark.parametrize("said", [
    "मराठी गाणं लाव",                       # music, not a language change
    "Rahul ko Marathi mein message bhejo",  # a message
    "Rahul ko bolo English mein",           # a message for Rahul
    "आईला मराठीत सांग",                     # a message for Aai
    "कार से घर चलो",                        # a route by car, not the vehicle setting
    "मराठी",                                # a language word alone (e.g. an answer) is not a command
    "Shivajinagar chalo",
])
def test_not_settings(said):
    assert settings_command(said) is None


def test_language_change_answers_in_the_new_language():
    r = turn("मराठीत बोल", lang="hi")
    assert r.intent["intent"] == "settings"
    assert r.profile_update == {"settings": {"lang": "mr"}}
    assert r.reply_lang == "mr-IN" and "मराठीत" in r.reply


def test_vehicle_theme_and_wispr_by_voice():
    assert turn("मैं कार चला रहा हूँ").profile_update == {"settings": {"vehicle": "car"}}
    assert turn("dark mode", lang="en").reply == "Night theme is on."
    assert turn("Wispr चालू करो").profile_update == {"settings": {"wispr": True}}


def test_locked_english_never_flips_to_hindi():
    # English picked after ON: a Hindi-sounding sentence still gets an English answer
    r = turn("मुझे शिवाजीनगर जाना है", lang="en", spoken_lang="hi")
    assert r.reply_lang == "en-IN"
    assert all(not ("ऀ" <= ch <= "ॿ") for ch in r.ui.status)


def test_unlocked_still_follows_the_speaker():
    # the website (no lock) keeps answering in the language the rider spoke
    r = turn("Take me to Shivajinagar", lang="hi", lock=False, spoken_lang="en")
    assert r.reply_lang == "en-IN"


def test_no_settings_change_during_sos_question():
    r = turn("emergency", lang="hi")
    assert r.context.pending and r.context.pending.intent == "sos"
    r2 = turn("dark mode", lang="hi", context=r.context)
    assert r2.intent["intent"] != "settings"


def test_locked_engine_codes():
    assert locked_codes("mr")["sarvam"] == "mr-IN" and locked_codes("en")["groq"] == "en"
    assert locked_codes("hinglish")["wispr"] == "hi"


def _crash(lang: str):
    req = TurnRequest(event="crash", lang=lang, platform="android", profile=PROFILE, lock_lang=True)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


def test_english_cards_are_english_only():
    card = turn("take me to Shivajinagar", lang="en").ui.card
    assert (card.hint, card.yes, card.no) == ("Say “Orion yes” or “Orion no”", "Yes", "No")
    crash = _crash("en")
    k = crash.ui.card
    text = " ".join([k.title, k.subtitle, k.hint, k.yes, k.no, k.question, crash.ui.status])
    assert all(not ("ऀ" <= ch <= "ॿ") for ch in text), text
    # the buttons still work as answers
    assert turn(k.yes, lang="en", context=crash.context).intent["intent"] == "crash_ok"
    assert turn(k.no, lang="en", context=crash.context).intent["intent"] == "sos"


def test_marathi_cards_use_marathi_buttons():
    r = turn("मला शिवाजीनगरला जायचं आहे", lang="mr")
    assert (r.ui.card.yes, r.ui.card.no) == ("हो", "नाही")
    assert turn("हो", lang="mr", context=r.context).intent["intent"] == "yes"
