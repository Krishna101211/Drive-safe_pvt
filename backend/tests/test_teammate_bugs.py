"""Bugs found by the team on 8 Dec 2026: commands while Maps is guiding, closing Maps by voice, SOS too sensitive."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Context, Profile, TurnRequest

PROFILE = Profile(city="Pune", contacts=[Contact(name="Rahul", phone="+919800000001"),
                                         Contact(name="Aai", phone="+919800000003")])
NAV = Context(navigating="Shivajinagar")


def turn(text, context=None, lang="hi"):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=PROFILE, lock_lang=True, context=context)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


@pytest.mark.parametrize("text", ["Rahul ko call karo", "आईला फोन लाव"])
def test_a_call_while_maps_is_guiding_is_a_call_not_a_new_route(text):
    r = turn(text, NAV)
    assert r.intent["intent"] == "call" and r.ui.screen == "confirm"
    yes = turn("हाँ", r.context)
    assert yes.action and yes.action.type == "call" and yes.action.auto


@pytest.mark.parametrize("text,lang", [("maps band karo", "hi"), ("navigation band karo", "hi"), ("मैप बंद करो", "hi"),
                                       ("maps exit karo", "hi"), ("नकाशा बंद कर", "mr"), ("ಮ್ಯಾಪ್ ಬಂದ್ ಮಾಡು", "kn"),
                                       ("exit navigation", "en"), ("band karo", "hi")])
def test_closing_maps_by_voice_never_starts_a_route(text, lang):
    r = turn(text, NAV, lang)
    assert r.action and r.action.type == "close_maps"
    assert not r.context.navigating  # the next place is a new route again (asked with "चलें?")


def test_close_without_maps_object_only_while_navigating_and_never_a_question():
    assert rules.close_target("band karo") is None
    assert rules.close_target("road band hai kya", navigating=True) is None
    assert rules.close_target("whatsapp band karo") == "app"


@pytest.mark.parametrize("text", ["bachao", "help me", "मदद करो", "mujhe jaldi madad chahiye", "accident ho gaya",
                                  "main gir gaya", "ambulance bulao", "मला मदत करा", "ಸಹಾಯ ಬೇಕು", "ಕಾಪಾಡಿ", "sos"])
def test_real_distress_is_sos(text):
    assert rules.is_sos(text)


@pytest.mark.parametrize("text", ["help me find a petrol pump", "help me find hospital", "madad karo route batao",
                                  "phone gir gaya", "hospital emergency ward le chalo", "emergency contact banao Rahul ko"])
def test_a_request_that_mentions_an_sos_word_is_not_an_sos(text):
    assert not rules.is_sos(text)


def test_help_me_find_a_petrol_pump_searches():
    assert turn("help me find a petrol pump").intent["intent"] != "sos"
