"""Incoming call (Android): the phone rings -> DriveSafe asks -> हाँ answers / ना declines with an SMS.
Nothing happens on a guess: an unsure "हाँ" is asked again, unclear speech never answers or declines."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Contact, Profile, TurnRequest

RAHUL = Contact(name="Rahul Sharma", phone="+919999900001")


def turn(lang="hi", **kw):
    req = TurnRequest(lang=lang, platform="android", profile=Profile(city="Pune"), **kw)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


def ring(lang="hi", caller=RAHUL):
    return turn(lang, event="incoming_call", caller=caller)


@pytest.mark.parametrize("lang,question", [("hi", "Rahul Sharma का कॉल है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।"), ("en", "Rahul Sharma is calling. Say ‘answer’ or ‘decline’."),
                                           ("hinglish", "Rahul Sharma का call है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।"), ("mr", "Rahul Sharma चा कॉल आहे. उचलायचा असेल तर ‘उचला’, कट करायचा असेल तर ‘कट करा’ म्हणा.")])
def test_ringing_asks_in_the_riders_language(lang, question):
    r = ring(lang)
    assert r.reply == question and r.expect == "confirm" and r.action is None
    assert r.ui.card is not None and r.ui.card.title == "Rahul Sharma" and r.ui.card.subtitle == "+91 99999 00001"


def test_unknown_number_is_named_as_unknown():
    r = ring("hi", Contact(name="", phone="+918888800000"))
    assert r.reply == "अनजान नंबर से कॉल है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।" and r.ui.card.title == "+91 88888 00000"


@pytest.mark.parametrize("lang,yes", [("hi", "हाँ"), ("en", "yes"), ("mr", "हो"), ("hinglish", "haan uthao")])
def test_yes_answers(lang, yes):
    r = turn(lang, text=yes, context=ring(lang).context.model_dump())
    assert r.action is not None and r.action.type == "answer_call" and r.action.auto
    assert r.ui.screen == "listening" and r.ui.handoff is None  # no "Maps opened" card for a phone call


@pytest.mark.parametrize("lang,no,sms", [("hi", "नहीं", "गाड़ी चला रहा हूँ, बाद में कॉल करूँगा। (Riding, will call back)"),
                                         ("en", "no", "Riding, will call back."),
                                         ("mr", "नको", "गाडी चालवतोय, नंतर कॉल करतो. (Riding, will call back)")])
def test_no_declines_with_a_callback_sms(lang, no, sms):
    r = turn(lang, text=no, context=ring(lang).context.model_dump())
    assert r.action is not None and r.action.type == "reject_call" and r.action.phone == "+919999900001"
    assert r.action.message == sms and r.action.auto


def test_private_number_declined_without_sms():
    r = turn("hi", text="नहीं", context=ring("hi", Contact(name="", phone="")).context.model_dump())
    assert r.action.type == "reject_call" and r.action.phone is None and r.action.message is None
    assert r.reply == "ठीक है, कॉल काट दिया।"


def test_unsure_yes_does_not_answer():
    r = turn("hi", text="हाँ", context=ring().context.model_dump(), stt_confidence=0.2)
    assert r.action is None and r.expect == "confirm"


def test_unclear_speech_neither_answers_nor_declines():
    r = turn("hi", text="asdf qwer", context=ring().context.model_dump())
    assert r.action is None


def test_call_question_keeps_the_conversation_language():
    ctx = ring("hi").context.model_dump()
    ctx["lang"] = "mr"
    r = turn("hi", event="incoming_call", caller=RAHUL, context=ctx)
    assert r.reply == "Rahul Sharma चा कॉल आहे. उचलायचा असेल तर ‘उचला’, कट करायचा असेल तर ‘कट करा’ म्हणा."


def test_api_accepts_incoming_call_event(make_client):
    c = make_client(sarvam=False, groq=False)
    r = c.post("/api/v1/turn", json={"event": "incoming_call", "lang": "hi", "platform": "android",
                                     "caller": {"name": "Rahul Sharma", "phone": "+919999900001"}}).json()
    assert r["reply"] == "Rahul Sharma का कॉल है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।"
    r = c.post("/api/v1/turn", json={"text": "हाँ", "lang": "hi", "platform": "android", "context": r["context"]}).json()
    assert r["action"]["type"] == "answer_call"


# ---------- what people actually say when the phone rings ----------
@pytest.mark.parametrize("lang,said", [("mr", "हॅलो"), ("hi", "हैलो"), ("hi", "उठाओ"), ("mr", "उचल"), ("en", "pick up")])
def test_hello_and_pick_up_answer_the_call(lang, said):
    r = turn(lang, text=said, context=ring(lang).context.model_dump())
    assert r.action is not None and r.action.type == "answer_call"


@pytest.mark.parametrize("lang,said", [("hi", "काटो"), ("hi", "बाद में"), ("mr", "नंतर"), ("en", "cut")])
def test_cut_and_later_decline_the_call(lang, said):
    r = turn(lang, text=said, context=ring(lang).context.model_dump())
    assert r.action is not None and r.action.type == "reject_call"


# ---------- "who called me?" ----------
from app.schemas import CallInfo  # noqa: E402


@pytest.mark.parametrize("lang,said", [("hi", "किसने कॉल किया"), ("hinglish", "missed call kiska tha"),
                                       ("mr", "कोणाचा कॉल आला होता"), ("en", "who called me")])
def test_who_called_asks_the_phone_to_read_its_call_log(lang, said):
    r = turn(lang, text=said)
    assert r.action is not None and r.action.type == "read_calls" and r.reply == ""


@pytest.mark.parametrize("lang,want", [
    ("hi", "आखिरी मिस्ड कॉल Rahul Sharma का था, 10 मिनट पहले। वापस कॉल करूँ?"),
    ("mr", "शेवटचा मिस्ड कॉल Rahul Sharma चा होता, 10 मिनिटांपूर्वी. परत कॉल करू?"),
    ("en", "Your last missed call was from Rahul Sharma, 10 minutes ago. Call back?"),
])
def test_last_missed_call_named_and_call_back_on_yes(lang, want):
    r = turn(lang, event="call_info", call_info=CallInfo(name="Rahul Sharma", phone="+919999900001", kind="missed", minutes_ago=10))
    assert r.reply == want and r.expect == "confirm"
    yes = {"hi": "हाँ", "mr": "हो", "en": "yes"}[lang]
    r2 = turn(lang, text=yes, context=r.context.model_dump())
    assert r2.action is not None and r2.action.type == "call" and r2.action.phone == "+919999900001"


@pytest.mark.parametrize("lang,want", [("hi", "आखिरी मिस्ड कॉल अनजान नंबर का था, 2 घंटे पहले। वापस कॉल करूँ?"),
                                       ("mr", "शेवटचा मिस्ड कॉल अनोळखी नंबरचा होता, 2 तासांपूर्वी. परत कॉल करू?")])
def test_unsaved_number_is_called_unknown(lang, want):
    r = turn(lang, event="call_info", call_info=CallInfo(name="", phone="+918888800000", kind="missed", minutes_ago=125))
    assert r.reply == want
    assert r.ui.card.title == "+91 88888 00000"


def test_no_recent_calls():
    assert turn("hi", event="call_info").reply == "हाल में कोई कॉल नहीं आया।"


# ---------- found on the phone (6 Dec): Marathi, English loanwords, unclear answers while ringing ----------
from app.nlu import rules as _rules
from app.nlu.names import match_names as _match


def test_marathi_decline_words():
    for t in ["कट कर", "call कट कर", "नको", "उचलू नको", "फोन ठेव", "नंतर बोलतो", "रख दो"]:
        assert _rules.incoming_answer(t) == "no", t
    for t in ["हो", "हॅलो", "उचल", "hello"]:
        assert _rules.incoming_answer(t) == "yes", t


def test_who_called_with_english_call_word():
    for t in ["मला शेवटचा call कोणाचा होता?", "कोणाचा call आला होता", "किसने call किया था", "last missed call"]:
        assert _rules.last_call_request(t), t
    for t in ["Rahul ko call karo", "राहुलला call कर", "कोणाला call करू"]:
        assert not _rules.last_call_request(t), t


def test_name_heard_with_soft_sounds_swapped():
    names = [["Kaiyala"], ["Vishal Sir"], ["Kamal"]]
    for heard in ["Kavaly", "Kavalyala", "Kayala", "कैयाला"]:
        assert [names[i][0] for i in _match(heard, names)] == ["Kaiyala"], heard
