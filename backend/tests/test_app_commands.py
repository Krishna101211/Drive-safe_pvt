"""Opening and closing apps by voice, coming back to DriveSafe and switching it off, in hi / mr / en / kn.
(The app requires "Orion" before each of these; the server gets the sentence without the name.)"""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Context, Profile, TurnRequest

P = Profile(city="Bengaluru", contacts=[Contact(name="Rahul", phone="+919800000001")])


def turn(text, lang="hi", nav=None, helper=None):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=P, lock_lang=True, maps_helper=helper,
                      context=Context(navigating=nav) if nav else None)
    return asyncio.run(run_turn(req, features=features_for("v3"), job=DEMO_JOB))


@pytest.mark.parametrize("text,lang,pkg", [("WhatsApp kholo", "hi", "com.whatsapp"), ("YouTube खोलो", "hi", "com.google.android.youtube"),
                                           ("व्हाट्सएप उघड", "mr", "com.whatsapp"), ("ಯೂಟ್ಯೂಬ್ ತೆರೆ", "kn", "com.google.android.youtube"),
                                           ("open spotify", "en", "com.spotify.music"), ("PhonePe kholo", "hi", "com.phonepe.app")])
def test_open_an_app(text, lang, pkg):
    r = turn(text, lang)
    assert r.action.type == "open_app" and r.action.app_package == pkg and r.action.fallback_url.endswith(pkg)
    assert r.ui.screen == "listening" and r.ui.handoff is None  # no "open again" card


def test_whatsapp_message_is_still_a_message_and_whatsapp_is_not_a_name():
    r = turn("WhatsApp pe Rahul ko message karo ki aa raha hoon")
    assert r.intent["intent"] == "message" and rules.contact_and_message("WhatsApp pe Rahul ko message karo ki aa raha hoon")[0] == "Rahul"


@pytest.mark.parametrize("text,lang", [("wapas aao", "hi"), ("DriveSafe kholo", "hi"), ("इधर आओ", "hi"), ("परत ये", "mr"), ("ಇಲ್ಲಿ ಬಾ", "kn"), ("come back", "en")])
def test_come_back_to_drivesafe(text, lang):
    r = turn(text, lang)
    assert r.intent["intent"] == "come_back" and r.action.type == "close_app" and r.ui.handoff is None


@pytest.mark.parametrize("text,lang", [("band ho jao", "hi"), ("so jao", "hi"), ("DriveSafe band karo", "hi"), ("drive mode band karo", "hi"),
                                       ("बंद हो जा", "mr"), ("ಮಲಗು", "kn"), ("turn off DriveSafe", "en")])
def test_switch_off_by_voice(text, lang):
    assert turn(text, lang).intent["intent"] == "end"


@pytest.mark.parametrize("text", ["turn off whisper", "वापस चलो", "maps band karo"])
def test_guards_other_commands_are_not_switch_off_or_come_back(text):
    assert turn(text).intent["intent"] not in ("end", "come_back")


def test_maps_band_karo_is_honest_when_the_maps_helper_is_off():
    off = turn("maps band karo", nav="Koramangala", helper=False)
    assert off.action.type == "close_maps" and "✕" in off.reply  # DriveSafe forward; tap ✕ in Maps to stop navigating
    on = turn("maps band karo", nav="Koramangala", helper=True)
    assert on.reply == "ठीक है, मैप बंद कर दिया।"
    assert on.ui.handoff is None and on.ui.screen == "listening"  # no "Maps खोलें" button after closing it


# ---- teaching the rider what to say (docs: tester feedback 9 Dec) ----
from app.schemas import Pending  # noqa: E402


@pytest.mark.parametrize("lang,yes,no", [("hi", "उठाओ", "काटो"), ("mr", "उचला", "कट करा"), ("en", "Answer", "Decline"), ("kn", "ಎತ್ತು", "ಕಟ್ ಮಾಡು")])
def test_incoming_call_teaches_one_consistent_answer(lang, yes, no):
    """Spoken line, buttons and hint all name the same two words, and those words really answer / decline."""
    req = TurnRequest(event="incoming_call", caller=Contact(name="Rahul", phone="+919800000001"), lang=lang, platform="android",
                      profile=P, lock_lang=True)
    r = asyncio.run(run_turn(req, features=features_for("v3"), job=DEMO_JOB))
    assert r.ui.card.yes == yes and r.ui.card.no == no
    assert "Orion" not in r.ui.card.hint  # while it rings the name is not needed
    for word, act in ((yes, "answer_call"), (no, "reject_call")):
        a = turn(word.lower(), lang) if False else asyncio.run(run_turn(TurnRequest(
            text=word, lang=lang, platform="android", profile=P, lock_lang=True,
            context=Context(pending=Pending(ask="confirm", intent="incoming_call", contact=Contact(name="Rahul", phone="+919800000001")))),
            features=features_for("v3"), job=DEMO_JOB))
        assert a.action and a.action.type == act, (lang, word)


@pytest.mark.parametrize("lang", ["hi", "mr", "en", "kn"])
def test_maps_status_tells_how_to_close_it(lang):
    r = turn({"hi": "मैप खोलो", "mr": "नकाशा उघड", "en": "open maps", "kn": "ಮ್ಯಾಪ್ ಓಪನ್ ಮಾಡು"}[lang], lang)
    assert "Orion" in r.ui.status and "Orion" in r.reply  # "बंद करें: “Orion, मैप बंद करो”"


@pytest.mark.parametrize("lang,stop", [("hi", "रुको"), ("mr", "थांबा"), ("en", "stop"), ("kn", "ನಿಲ್ಲಿಸು")])
def test_the_sos_stop_word_on_screen_really_stops_it(lang, stop):
    prof = Profile(city="Bengaluru", emergency_contacts=[Contact(name="Aai", phone="+919800000003")])
    armed = asyncio.run(run_turn(TurnRequest(text={"hi": "बचाओ", "mr": "मला वाचवा", "en": "help me", "kn": "ಕಾಪಾಡಿ"}[lang],
                                             lang=lang, platform="android", profile=prof, lock_lang=True), features=features_for("v3"), job=DEMO_JOB))
    assert stop in armed.ui.card.hint or stop in armed.reply
    stopped = asyncio.run(run_turn(TurnRequest(text=stop, lang=lang, platform="android", profile=prof, lock_lang=True, context=armed.context),
                                   features=features_for("v3"), job=DEMO_JOB))
    assert stopped.intent["intent"] == "sos_cancel"


# Teammate on a Moto G37 (13 Dec): "Orion maps se bahar aao" started a route to "बाहर आओ". "Leave" said to Maps is close.
@pytest.mark.parametrize("text,lang", [("maps se bahar aao", "hi"), ("मैप्स से बाहर आओ", "hi"), ("मैप से बाहर निकलो", "hi"),
                                       ("Maps se bahar nikal jao", "hi"), ("नकाशातून बाहेर ये", "mr"), ("मॅपमधून बाहेर पडा", "mr"),
                                       ("ಮ್ಯಾಪ್‌ನಿಂದ ಹೊರಗೆ ಬಾ", "kn"), ("get out of maps", "en"), ("exit maps", "en")])
def test_leave_maps_closes_maps_never_a_route(text, lang):
    for nav in ("Koramangala", None):
        r = turn(text, lang, nav=nav, helper=True)
        assert r.action is not None and r.action.type == "close_maps", (text, nav, r.reply)


@pytest.mark.parametrize("text", ["शहर से बाहर चलो", "Rahul ko bolo bahar aao", "Koramangala chalo"])
def test_leave_words_do_not_steal_places_or_messages(text):
    r = turn(text, nav="Indiranagar", helper=True)
    assert r.action is None or r.action.type != "close_maps", r.reply
