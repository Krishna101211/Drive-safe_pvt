"""Orion (the assistant's name) and Kannada (ಕನ್ನಡ) for Bengaluru riders.

Real rider sentences, checked with the FREE rules only (no AI model), so both work offline and without a key.
"""
import asyncio

import pytest

from app.dialog import setup
from app.dialog.engine import run_turn
from app.dialog.replies import KN_REPLIES, REPLIES
from app.features import DEMO_JOB, features_for
from app.languages import locked_codes
from app.nlu import rules
from app.nlu.names import match_names
from app.nlu.settings_cmd import settings_command
from app.schemas import Contact, Profile, SetupAnswer, TurnRequest

CONTACTS = [Contact(name="Rahul Sharma", phone="+919999900001"), Contact(name="Amma", phone="+919999900002"),
            Contact(name="Kaiyala", phone="+919999900003")]
PROFILE = Profile(city="Bengaluru", contacts=CONTACTS, emergency_contacts=[Contact(name="Amma", phone="+919999900002")])
KANNADA = lambda s: any("ಀ" <= ch <= "೿" for ch in s)  # noqa: E731
DEVANAGARI = lambda s: any("ऀ" <= ch <= "ॿ" for ch in s)  # noqa: E731


def turn(text: str, lang: str = "kn", **kw):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=PROFILE, lock_lang=True, **kw)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


# ---------------- Orion: the wake word ----------------

@pytest.mark.parametrize("said,rest", [
    ("Orion, Aai ko call karo", "aai ko call karo"),
    ("hey Orion ghar chalo", "ghar chalo"),
    ("O Ryan, rasta dikhao", "rasta dikhao"),           # how speech-to-text often writes it
    ("ओरायन, मराठीत बोल", "मराठीत बोल"),
    ("ओरियन घर चलो", "घर चलो"),
    ("ಓರಿಯನ್, ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು", "ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು"),
    ("Orion, Orion Mall chalo", "orion mall chalo"),      # the name, then the place
    ("Rahul ko call karo Orion", "rahul ko call karo"),   # the name at the end works too
])
def test_orion_wakes(said, rest):
    assert rules.strip_wake(said) == (True, rest)


@pytest.mark.parametrize("said", [
    "Orion Mall chalo",          # the Bengaluru mall is a place, not the assistant
    "ओरायन मॉल ला जायचं",
    "ಓರಿಯನ್ ಮಾಲ್ ಗೆ ಹೋಗಬೇಕು",
    "Ryan ko call karo",         # a contact called Ryan never wakes it
    "हाँ हाँ ठीक है",            # laughter / chatter
    "rahul ko call karo",
])
def test_not_a_wake(said):
    assert rules.strip_wake(said)[0] is False


def test_orion_never_becomes_a_destination():
    r = turn("Orion, ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು")
    assert r.context.pending and r.context.pending.destination == "ಕೋರಮಂಗಲ"
    r = turn("Orion, Orion Mall chalo", lang="hi")
    assert "orion mall" in (r.context.pending.destination or "").lower()


# ---------------- Kannada ----------------

def test_every_sentence_exists_in_kannada():
    assert set(KN_REPLIES) == set(REPLIES)
    assert all(KANNADA(REPLIES[k]["kn"]) for k in REPLIES)


@pytest.mark.parametrize("said,dest", [
    ("ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು", "ಕೋರಮಂಗಲ"),
    ("ನನಗೆ ಮೆಜೆಸ್ಟಿಕ್ ಗೆ ಹೋಗಬೇಕು", "ಮೆಜೆಸ್ಟಿಕ್"),
    ("ಇಂದಿರಾನಗರಕ್ಕೆ ಕರ್ಕೊಂಡು ಹೋಗು", "ಇಂದಿರಾನಗರ"),
    ("ಸ್ಟೇಷನ್‌ಗೆ ಹೋಗೋಣ", "ಸ್ಟೇಷನ್"),
])
def test_kannada_directions(said, dest):
    u = rules.understand(said)
    assert u["intent"] == "directions" and u["destination"] == dest


def test_kannada_route_conversation():
    r = turn("ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು")
    assert r.reply_lang == "kn-IN" and KANNADA(r.reply) and not DEVANAGARI(r.reply)
    card = r.ui.card
    assert (card.yes, card.no, card.hint) == ("ಹೌದು", "ಬೇಡ", "“Orion ಹೌದು” ಅಥವಾ “Orion ಬೇಡ” ಅನ್ನಿ")
    done = turn(card.yes, context=r.context)
    assert done.action and done.action.type == "directions" and KANNADA(done.reply)
    assert turn("ಬೇಡ", context=r.context).intent["intent"] in ("no", "cancel")


def test_kannada_call_by_name():
    r = turn("ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡು")
    assert r.context.pending.contact.name == "Rahul Sharma"
    assert "ಕಾಲ್ ಮಾಡಲಾ" in r.reply
    assert turn("ಹೌದು", context=r.context).action.type == "call"


def test_kannada_names_match_english_contacts():
    names = [[c.name] for c in CONTACTS]
    for said, who in (("ರಾಹುಲ್", "Rahul Sharma"), ("ಅಮ್ಮನಿಗೆ", "Amma"), ("ಕೈಯಾಲ", "Kaiyala")):
        assert [CONTACTS[i].name for i in match_names(said, names)][:1] == [who]


def test_kannada_incoming_call():
    ring = TurnRequest(event="incoming_call", caller=Contact(name="Rahul Sharma", phone="+919999900001"), lang="kn",
                       platform="android", profile=PROFILE, lock_lang=True)
    r = asyncio.run(run_turn(ring, features=features_for("v2"), job=DEMO_JOB))
    assert "‘ಎತ್ತು’" in r.reply and "‘ಕಟ್ ಮಾಡು’" in r.reply  # the answer words are taught
    assert turn("ಎತ್ತು", context=r.context).action.type == "answer_call"
    assert turn("ಕಟ್ ಮಾಡು", context=r.context).action.type == "reject_call"


def test_kannada_sos_and_crash():
    r = turn("ಸಹಾಯ ಮಾಡಿ")
    assert r.intent["intent"] == "sos" and KANNADA(r.reply)
    assert turn("ಬೇಡ", context=r.context).intent["intent"] == "sos_cancel"
    crash = asyncio.run(run_turn(TurnRequest(event="crash", lang="kn", platform="android", profile=PROFILE, lock_lang=True),
                                 features=features_for("v2"), job=DEMO_JOB))
    k = crash.ui.card
    assert not DEVANAGARI(" ".join([k.title, k.subtitle, k.hint, k.yes, k.no, crash.ui.status]))
    assert turn(k.yes, context=crash.context).intent["intent"] == "crash_ok"
    assert turn(k.no, context=crash.context).intent["intent"] == "sos"


def test_kannada_settings_by_voice():
    assert settings_command("ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡು") == {"lang": "kn"}
    assert settings_command("Kannada mein bolo") == {"lang": "kn"}
    assert settings_command("ಹಿಂದಿಯಲ್ಲಿ ಮಾತಾಡು") == {"lang": "hi"}
    assert settings_command("ಡಾರ್ಕ್ ಮೋಡ್") == {"theme": "dark"}
    assert settings_command("Wispr ಆನ್ ಮಾಡು") == {"wispr": True}
    assert settings_command("ರಾಹುಲ್‌ಗೆ ಕನ್ನಡದಲ್ಲಿ ಹೇಳು") is None  # a message for Rahul
    r = turn("Kannada mein bolo", lang="hi")
    assert r.profile_update == {"settings": {"lang": "kn"}} and KANNADA(r.reply)


def test_kannada_setup_and_speech_codes():
    chips = [c["value"] for c in setup.script("kn")[0]["chips"]]
    assert "kn" in chips
    assert setup.answer(SetupAnswer(step="language", text="ಕನ್ನಡ", lang="hi")).value == "kn"
    assert setup.answer(SetupAnswer(step="city", text="ಬೆಂಗಳೂರು", lang="kn")).value == "Bengaluru"
    assert locked_codes("kn")["sarvam"] == "kn-IN"
