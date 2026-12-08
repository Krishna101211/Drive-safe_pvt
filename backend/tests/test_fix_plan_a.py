"""docs/FIX_PLAN.md A1-A6: sentences that used to do the WRONG thing, in hi / mr / en / kn, plus the guards that keep
what already worked."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Context, Pending, Profile, TurnRequest

P = Profile(city="Bengaluru", contacts=[Contact(name="Rahul", phone="+919800000001"), Contact(name="Aai", phone="+919800000003"),
                                       Contact(name="मम्मी", phone="+919800000002")],
            emergency_contacts=[Contact(name="मम्मी", phone="+919800000002")])
NAV = Context(navigating="Koramangala")


def turn(text, context=None, lang="hi"):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=P, lock_lang=True, context=context)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


# A1: a message with "नहीं" inside stays a message (it is never split into a route either)
@pytest.mark.parametrize("ctx", [None, NAV])
def test_a1_message_with_nahi_stays_a_message(ctx):
    r = turn("राहुल को मैसेज करो कि भाई आज नहीं आ पाऊँगा क्योंकि गाड़ी खराब है और कल सुबह आता हूँ", ctx)
    assert r.intent["intent"] == "message" and "नहीं आ पाऊँगा" in r.reply and not r.action


# A2: "don't" never does it
@pytest.mark.parametrize("text,lang", [("मम्मी को कॉल मत करना", "hi"), ("कोरमंगला मत जाना", "hi"), ("mummy ko call mat karo", "hi"),
                                       ("don't call Rahul", "en"), ("आईला फोन करू नको", "mr"), ("ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡಬೇಡ", "kn"),
                                       ("मैप बंद मत करो", "hi"), ("मुझे कोरमंगला नहीं जाना", "hi")])
@pytest.mark.parametrize("ctx", [None, NAV])
def test_a2_negated_request_is_cancelled(text, lang, ctx):
    r = turn(text, ctx, lang)
    assert r.intent["intent"] == "cancel" and r.action is None


@pytest.mark.parametrize("text", ["Rahul ko call karo na", "कोरमंगला चलो ना", "Koramangala nahi, Wakad chalo", "nahi"])
def test_a2_guard_softener_na_and_corrections_still_work(text):
    assert not rules.is_negated(text)


def test_a2_guard_correction_still_changes_the_place():
    assert rules.understand("Koramangala nahi, Indiranagar chalo")["destination"] == "Indiranagar"


def test_a2_ringing_call_mat_uthao_still_declines():
    ring = turn("मत उठाओ", Context(pending=Pending(ask="confirm", intent="incoming_call", contact=Contact(name="Rahul", phone="+919800000001"))))
    assert ring.action and ring.action.type == "reject_call"


# A3: someone else's accident opens the 112 dial screen (never auto-dial, never the rider's family)
@pytest.mark.parametrize("text,lang", [("किसी का एक्सीडेंट हुआ है सामने", "hi"), ("there is an accident ahead, need help", "en"),
                                       ("समोर कोणाचा अपघात झाला", "mr"), ("ಮುಂದೆ ಯಾರೋ ಆಕ್ಸಿಡೆಂಟ್ ಆಯ್ತು", "kn")])
def test_a3_someone_elses_accident(text, lang):
    r = turn(text, lang=lang)
    assert r.intent["intent"] == "accident_ahead"
    assert r.action.type == "call" and r.action.android_uri == "tel:112" and not r.action.auto


@pytest.mark.parametrize("text", ["मेरा एक्सीडेंट हो गया", "accident ho gaya", "बचाओ", "मला वाचवा", "ಕಾಪಾಡಿ"])
def test_a3_guard_own_accident_is_still_sos(text):
    assert turn(text).intent["intent"] == "sos"


# A4 / A6: statements and messages never close Maps
@pytest.mark.parametrize("text", ["रास्ता बंद है", "road band hai", "राहुल को बोलो दुकान बंद है"])
def test_a4_a6_statements_and_messages_do_not_close_maps(text):
    assert rules.close_target(text, navigating=True) is None
    assert turn(text, NAV).intent["intent"] != "close_maps"


@pytest.mark.parametrize("text", ["मैप बंद करो", "maps band karo", "whatsapp band karo", "नकाशा बंद कर", "ಮ್ಯಾಪ್ ಬಂದ್ ಮಾಡು"])
def test_a4_guard_close_commands_still_close(text):
    assert rules.close_target(text, navigating=True) in ("maps", "app")


# A5: "हो गया" is not a yes; a breakdown finds help nearby
@pytest.mark.parametrize("text,query", [("पंक्चर हो गया", "puncture repair shop"), ("मेरी गाड़ी खराब हो गई", "bike repair shop"),
                                        ("पेट्रोल खत्म हो गया", "petrol pump"), ("bike ka puncture ho gaya", "puncture repair shop"),
                                        ("ಪಂಕ್ಚರ್ ಆಯ್ತು", "puncture repair shop")])
def test_a5_breakdown_finds_help(text, query):
    r = turn(text)
    assert r.intent["intent"] == "search_nearby" and r.action.android_uri.startswith("geo:")
    assert query.replace(" ", "%20") in r.action.android_uri


@pytest.mark.parametrize("text,yn", [("हो", "yes"), ("हो, चालेल", "yes"), ("हाँ", "yes"), ("हाँ भाई ले चलो", "yes"), ("ना", "no"),
                                     ("नहीं", "no"), ("ಹೌದು", "yes"), ("पंक्चर हो गया", None), ("खराब हो गई", None)])
def test_a5_guard_yes_no(text, yn):
    assert rules.parse_yes_no(text) == yn
