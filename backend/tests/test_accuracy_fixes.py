"""9 Dec accuracy set: 7 misses found by 76 labelled commands in hi / mr / kn / Hinglish / en (docs/FIX_PLAN.md)."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import places, rules
from app.schemas import Contact, Profile, TurnRequest

P = Profile(city="Bengaluru", contacts=[Contact(name="Rahul", phone="+919800000001"), Contact(name="राहुल", phone="+919800000001")],
            emergency_contacts=[Contact(name="Rahul", phone="+919800000001")])


def turn(text, lang="hi", understand=None):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=P, lock_lang=True)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB, understand=understand))


# 1: an explicit distress phrase is SOS even when the general SOS list does not have it
@pytest.mark.parametrize("text", ["I had an accident", "i need help", "send help"])
def test_1_explicit_distress_is_sos(text):
    assert rules.is_sos(text)


def test_1_guard_someone_elses_accident_is_still_not_my_sos():
    assert not rules.is_sos("there is an accident ahead") and not rules.is_sos("there is an accident ahead, need help")


# 2 / 7: yes and no as people (and Sarvam) say them
@pytest.mark.parametrize("text,yn", [("हान", "yes"), ("ओरियन हान", "yes"), ("han ji", "yes"), ("not now", "no"), ("no thanks", "no")])
def test_2_7_yes_no_words(text, yn):
    assert rules.parse_yes_no(rules.strip_wake_full(text)[1] or text) == yn


# 3: "near" + "where is" -> the nearest one; a named place stays "show that place"
@pytest.mark.parametrize("text,lang", [("जवळ दवाखाना कुठे आहे", "mr"), ("ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಎಲ್ಲಿದೆ", "kn"), ("हॉस्पिटल कहाँ है", "hi")])
@pytest.mark.parametrize("field", ["destination", "query"])  # live Render put "hospital" in query (v13 check)
def test_3_near_where_is_searches_nearby(text, lang, field):
    async def model(t, asked):  # what the AI answered in the accuracy run
        return {"intent": "show_place", "destination": None, "origin": None, "mode": None, "query": None, field: "hospital"}
    r = turn(text, lang, model)
    assert r.action.type == "search" and r.action.android_uri == "geo:0,0?q=hospital"


def test_3_named_place_in_query_is_shown_not_asked():
    async def model(t, asked):
        return {"intent": "show_place", "destination": None, "origin": None, "mode": None, "query": "Majestic"}
    r = turn("Majestic kahan hai", "hi", model)
    assert r.action is not None and r.action.type == "show_place"


def test_3_guard_named_place_is_still_shown():
    assert turn("मेजेस्टिक कहाँ है").action.type == "show_place"


# 4: replies name the place kind in their own script
@pytest.mark.parametrize("query,said,lang,name", [("hospital", "पास में Hospital दिखाओ", "hi", "अस्पताल"),
                                                  ("hospital", "पास में हॉस्पिटल दिखाओ", "hi", "हॉस्पिटल"),
                                                  ("hospital", "ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಎಲ್ಲಿದೆ", "kn", "ಆಸ್ಪತ್ರೆ"),
                                                  ("hospital", "जवळ hospital", "mr", "दवाखाना"),
                                                  ("hospital", "nearest hospital", "en", "hospital"),
                                                  ("पंक्चर की दुकान", "पंक्चर हो गया", "hi", "पंक्चर की दुकान"),
                                                  ("Domino's", "Domino's dikhao", "hi", "Domino's")])
def test_4_spoken_kind(query, said, lang, name):
    assert places.spoken_kind(query, said, lang) == name


# 5: "बात करवाओ" is a call
@pytest.mark.parametrize("text", ["राहुल से बात करवाओ", "Rahul se baat karwao", "connect me to Rahul"])
def test_5_baat_karwao_is_a_call(text):
    assert turn(text).intent["intent"] == "call"


# 6: Marathi "…ला ने" = take me there; Hindi "… ने …" untouched
def test_6_marathi_ne_is_a_route():
    r = turn("इंदिरानगरला ने", "mr")
    assert r.intent["intent"] == "directions" and r.reply.startswith("इंदिरानगर")


def test_6_guard_hindi_ne_is_not_a_route():
    assert rules.understand("राहुल ने बोला था")["intent"] != "directions"
