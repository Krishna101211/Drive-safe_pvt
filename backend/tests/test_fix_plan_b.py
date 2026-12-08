"""docs/FIX_PLAN.md B1-B10: sentences that used to get "समझ नहीं आया" or a junk place, in hi / mr / en / kn."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Context, Profile, TurnRequest

P = Profile(city="Bengaluru", contacts=[Contact(name="Rahul", phone="+919800000001"), Contact(name="Aai", phone="+919800000003")])
NAV = Context(navigating="Koramangala")


def turn(text, context=None, lang="hi", understand=None):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=P, lock_lang=True, context=context)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB, understand=understand))


@pytest.mark.parametrize("text,query", [("अस्पताल", "hospital"), ("मेट्रो", "metro station"), ("ಆಸ್ಪತ್ರೆ", "hospital"), ("ATM", "ATM")])
def test_b1_a_bare_kind_of_place_searches_nearby(text, query):
    r = turn(text)
    assert r.action.type == "search" and r.action.android_uri == "geo:0,0?q=" + query.replace(" ", "%20")


def test_b2_a_spoken_number_is_called_after_yes():
    r = turn("9876543210 पर कॉल करो")
    assert r.ui.screen == "confirm"
    assert turn("हाँ", r.context).action.android_uri.endswith("9876543210")


@pytest.mark.parametrize("text,person,msg", [("मैं पाँच मिनट में पहुँचूँगा राहुल को बोल दो", "राहुल", "मैं पाँच मिनट में पहुँचूँगा"),
                                             ("main paanch minute mein aa raha hoon Rahul ko bol do", "Rahul", "main paanch minute mein aa raha hoon"),
                                             ("Rahul ko bolo main aa raha hoon", "Rahul", "main aa raha hoon")])
def test_b3_person_named_first_or_last(text, person, msg):
    assert rules.contact_and_message(text) == (person, msg)


@pytest.mark.parametrize("text", ["अरे यार वो जो है ना कोरमंगला वहाँ चलो", "कोरमंगला जाऊँ क्या"])
def test_b4_b6_fillers_and_questions(text):
    assert turn(text).reply == "कोरमंगला चलें?"


@pytest.mark.parametrize("text", ["वापस चलो", "जहाँ से आया था वहीं चलो"])
def test_b5_go_back_asks_where_instead_of_searching_the_word(text):
    assert turn(text).reply == "कहाँ जाना है?"


def test_b5_guard_aai_is_still_a_person():
    assert turn("आई को कॉल करो").reply == "Aai को कॉल करूँ?"


@pytest.mark.parametrize("text,lang", [("गाना बजाओ", "hi"), ("आज मौसम कैसा है", "hi"), ("दो बजे याद दिलाना", "hi"),
                                       ("what's the weather", "en"), ("मराठी गाणं लाव", "mr")])
def test_b7_out_of_scope(text, lang):
    r = turn(text, lang=lang)
    assert r.intent["intent"] == "out_of_scope" and r.action is None


@pytest.mark.parametrize("text", ["गाने वाली गली ले चलो", "paas mein music shop dikhao"])
def test_b7_guard_a_request_is_never_out_of_scope(text):
    assert turn(text).intent["intent"] != "out_of_scope"


@pytest.mark.parametrize("text,lang", [("मुझे चक्कर आ रहा है", "hi"), ("feeling dizzy", "en"), ("ತಲೆ ಸುತ್ತುತ್ತಿದೆ", "kn")])
def test_b8_unwell(text, lang):
    r = turn(text, lang=lang)
    assert r.intent["intent"] == "unwell" and r.action is None


@pytest.mark.parametrize("said,ai,card", [("Orion, कोरामंगला चलो", "कौरमंगला", "कोरामंगला"), ("Orion, Silk Board chalo", "silk board", "Silk Board")])
def test_b9_card_shows_the_riders_words(said, ai, card):
    async def model(text, asked):
        return {"intent": "directions", "destination": ai, "origin": None, "mode": None, "query": None}
    assert turn(said, understand=model).ui.card.title == card


def test_b10_on_the_way_adds_a_stop_to_the_current_route():
    r = turn("रास्ते में पेट्रोल पंप", NAV)
    assert r.action.type == "directions" and "Koramangala" in r.action.android_uri and "waypoints" in r.action.web_url
