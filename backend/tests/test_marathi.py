"""Marathi (मराठी): understanding, fluent replies, language detection and setup.

Real rider sentences, checked with the FREE rules only (no AI model), so Marathi works even offline or without a key.
"""
import asyncio

import pytest
from conftest import wav

from app.dialog import setup
from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.nlu.names import match_names
from app.schemas import Contact, Profile, SetupAnswer, TurnRequest

CONTACTS = [Contact(name="Rahul Sharma", phone="+919999900001"), Contact(name="Aai", phone="+919999900002",
            aliases=["आई"]), Contact(name="Sheela Patil", phone="+919999900003", aliases=["शीला"]),
            Contact(name="Suresh Dada", phone="+919999900004")]
PROFILE = Profile(city="Pune", contacts=CONTACTS)


def turn(text: str, lang: str = "mr", **kw):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=kw.pop("profile", PROFILE), **kw)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


# ---------------- understanding ----------------

@pytest.mark.parametrize("said,dest,mode", [
    ("मला शिवाजीनगरला जायचं आहे", "शिवाजीनगर", None),
    ("बाईकने हिंजवडीला घेऊन चल", "हिंजवडी", "two_wheeler"),
    ("मला स्टेशनला सोडा", "स्टेशन", None),                   # "सोडा" = drop me (not cancel)
    ("कोथरूडला चला", "कोथरूड", None),
    ("कमला नगरला जायचं", "कमला नगर", None),                 # a place that itself ends in "ला" keeps it
    ("mala Shivajinagarla jaycha aahe", "Shivajinagar", None),
    ("चालत स्टेशनपर्यंत जायचं", "स्टेशन", "walking"),
])
def test_marathi_directions(said, dest, mode):
    u = rules.understand(said)
    assert u["intent"] == "directions" and u["destination"] == dest and u["mode"] == mode


def test_from_and_to_in_marathi():
    u = rules.understand("शिवाजीनगरपासून हिंजवडीला जायचं आहे")
    assert u["intent"] == "directions" and u["origin"] == "शिवाजीनगर" and u["destination"] == "हिंजवडी"


@pytest.mark.parametrize("said", ["घरी चल", "मला घरी सोडा", "घरी जायचं आहे"])
def test_home_in_marathi(said):
    r = turn(said, profile=Profile(city="Pune", home="Flat 4, Baner Road", contacts=CONTACTS))
    # a saved place goes straight to Maps (no question), said in correct Marathi: "घराचा", not "घर चा"
    assert r.action is not None and r.action.type == "directions" and r.reply == "घराचा रस्ता सुरू करतोय."


def test_change_destination():
    u = rules.understand("Hinjewadi नको, Wakad ला चल")
    assert u["intent"] == "change_destination" and u["destination"] == "Wakad"


def test_nearby_search():
    u = rules.understand("जवळचा पेट्रोल पंप दाखव")
    assert u["intent"] == "search_nearby" and u["query"] == "पेट्रोल पंप"


@pytest.mark.parametrize("said,ctl", [("थांब", "cancel"), ("राहू दे", "cancel"), ("पुन्हा सांग", "repeat"),
                                      ("परत सांगा", "repeat"), ("ड्राइव्ह मोड बंद कर", "end")])
def test_instant_controls(said, ctl):
    assert rules.control(said) == ctl


@pytest.mark.parametrize("said,yn", [("हो", "yes"), ("होय", "yes"), ("हो, चालेल", "yes"), ("ठीक आहे", "yes"),
                                     ("नाही", "no"), ("नको", "no"), ("नको रे", "no")])
def test_yes_no(said, yn):
    assert rules.parse_yes_no(said) == yn


# ---------------- people: Marathi joins "ला" to the name ----------------

@pytest.mark.parametrize("said,who", [("राहुलला फोन लाव", "Rahul Sharma"), ("Rahul ला कॉल कर", "Rahul Sharma"),
                                      ("आईला कॉल करा", "Aai"), ("शीलाला फोन लाव", "Sheela Patil"),
                                      ("सुरेश दादांना फोन लाव", "Suresh Dada")])
def test_call_by_name_with_marathi_endings(said, who):
    r = turn(said)
    assert r.expect == "confirm" and r.reply == f"{who} ला कॉल करू?"


def test_name_that_ends_in_la_is_not_cut():
    names = [[c.name, *c.aliases] for c in CONTACTS]
    assert match_names("शीला", names) == [2]
    assert match_names("राहुलला", names) == [0]


def test_message_in_marathi():
    r = turn("आईला सांग जेवण ठेव")
    assert r.expect == "confirm" and r.reply == "Aai ला पाठवू: “जेवण ठेव”?"


def test_customer_call():
    r = turn("कस्टमरला कॉल कर")
    assert r.expect == "confirm" and "कॉल करू?" in r.reply


def test_full_call_flow_yes_in_marathi():
    first = turn("राहुलला फोन लाव")
    done = turn("हो", context=first.context.model_dump())
    assert done.action is not None and done.action.type == "call" and done.reply == "Rahul Sharma ला कॉल करतोय."


def test_no_cancels_in_marathi():
    first = turn("राहुलला फोन लाव")
    r = turn("नको", context=first.context.model_dump())
    assert r.action is None and r.reply == "ठीक आहे, रद्द केलं."


# ---------------- fluency: reply in the language the rider spoke ----------------

@pytest.mark.parametrize("text,lang", [("मला शिवाजीनगरला जायचं आहे", "mr"), ("मुझे शिवाजीनगर जाना है", "hi"),
                                       ("राहुलला फोन लाव", "mr"), ("राहुल को फोन लगाओ", "hi"), ("हो", "mr"),
                                       ("हाँ", "hi"), ("take me to Shivajinagar", "en"),
                                       ("mala station la jaycha aahe", "mr"), ("mujhe station jana hai", "hi")])
def test_marathi_and_hindi_are_told_apart(text, lang):
    assert rules.detect_lang(text) == lang


def test_marathi_reply_even_when_speech_engine_says_hindi():
    r = turn("मला शिवाजीनगरला जायचं आहे", lang="hi", spoken_lang="hi")
    assert r.reply == "शिवाजीनगर ला जाऊया?" and r.reply_lang == "mr-IN"


def test_hindi_rider_still_gets_hindi():
    r = turn("मुझे शिवाजीनगर जाना है", lang="hi", spoken_lang="hi")
    assert r.reply == "शिवाजीनगर चलें?" and r.reply_lang == "hi-IN"


def test_short_answer_keeps_marathi():
    first = turn("राहुलला फोन लाव")
    r = turn("Rahul", context=first.context.model_dump(), spoken_lang="hi")
    assert r.context.lang == "mr"


def test_start_greets_in_marathi():
    r = asyncio.run(run_turn(TurnRequest(event="start", lang="mr"), features=features_for("v2"), job=DEMO_JOB))
    assert r.reply == "सांगा, काय करायचं?" and r.reply_lang == "mr-IN"


# ---------------- speech engines get Marathi ----------------

def test_sarvam_is_told_marathi_and_voice_is_marathi(make_client, fake):
    c = make_client()
    c.post("/api/v1/transcribe", data={"lang": "mr"}, files={"audio": ("a.wav", wav(1.0), "audio/wav")})
    assert "mr-IN" in fake.body("speech-to-text")
    c.post("/api/v1/speak", json={"text": "सांगा, काय करायचं?", "lang": "mr"})
    assert '"language_code":"mr-IN"' in fake.body("text-to-speech").replace(" ", "")


def test_config_lists_marathi(make_client):
    assert "mr" in make_client().get("/api/v1/config").json()["languages"]


# ---------------- voice setup in Marathi ----------------

def test_setup_offers_marathi_and_continues_in_marathi():
    first = setup.script("hi")[0]
    assert {"value": "mr", "label": "मराठी"} in first["chips"]
    r = setup.answer(SetupAnswer(step="language", text="मराठी", lang="hi"))
    assert r.ok and r.value == "mr" and r.label == "मराठी" and r.reply == "माझ्याशी बोलण्यासाठी माइक चालू करा."


@pytest.mark.parametrize("said,value", [("दुचाकी", "bike"), ("बाईक", "bike"), ("चारचाकी", "car")])
def test_setup_vehicle_in_marathi(said, value):
    r = setup.answer(SetupAnswer(step="vehicle", text=said, lang="mr"))
    assert r.ok and r.value == value and r.reply == "तुम्ही कोणत्या शहरात आहात?"


def test_setup_city_in_marathi():
    r = setup.answer(SetupAnswer(step="city", text="नागपूर", lang="mr"))
    assert r.ok and r.value == "Nagpur"


def test_status_line_follows_marathi():
    """The line under the orb is in Marathi for a Marathi rider (it was Hindi + English)."""
    from app.dialog.replies import STATUS_LANG
    assert STATUS_LANG["mr"]["listening"] == "ऐकतोय"
    assert "मॅप" in STATUS_LANG["mr"]["handoff_maps"]
