"""Safety flows (no network): spoken SOS, the crash check after a hard fall, and emergency contacts by voice.

The phone owns the countdown and the sending; the server only decides what to say, when to arm, send or stop.
"""
import asyncio

from app.dialog import actions
from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import rules
from app.schemas import Contact, Context, Pending, Profile, TurnRequest

V2 = features_for("v2")
MUMMY = {"name": "Mummy", "phone": "+919811100001"}
RAHUL = {"name": "Rahul Sharma", "phone": "+919811100002"}
CONTACTS = [MUMMY, RAHUL, {"name": "Rahul Verma", "phone": "+919811100003"}, {"name": "Aditya", "phone": "+919811100004"}]


def turn(text="", context=None, event="utterance", platform="android", lang="hi", understand=None, features=V2,
         emergency=(MUMMY, RAHUL), contacts=CONTACTS):
    prof = Profile(city="Pune", contacts=[Contact(**c) for c in contacts],
                   emergency_contacts=[Contact(**c) for c in emergency])
    req = TurnRequest(event=event, text=text, lang=lang, context=context, platform=platform, profile=prof)
    return asyncio.run(run_turn(req, features=features, job=DEMO_JOB, understand=understand))


def pending(intent):
    return Context(pending=Pending(ask="confirm", intent=intent), last_reply="…", lang="hi")


# ---------- the words ----------
def test_sos_words_in_hindi_hinglish_and_english():
    for said in ["emergency", "DriveSafe emergency", "bachao", "बचाओ", "मदद करो", "help me", "mera accident ho gaya",
                 "एक्सीडेंट हो गया", "SOS", "ambulance bulao"]:
        assert rules.is_sos(said), said


def test_ordinary_sentences_are_not_sos():
    for said in ["mujhe help chahiye route mein", "aage accident hai kya", "Rahul ko call karo", "hospital jana hai",
                 "Mummy ko emergency contact banao", "शिवाजीनगर चलो"]:
        assert not rules.is_sos(said), said


def test_okay_answers_after_a_fall():
    for said in ["हाँ", "ठीक हूँ", "main theek hoon", "I am fine", "okay", "नहीं, ठीक हूँ", "kuch nahi hua", "बच गया"]:
        assert rules.parse_okay(said) == "ok", said
    for said in ["नहीं", "ठीक नहीं हूँ", "theek nahi hoon", "not okay", "chot lagi hai", "no"]:
        assert rules.parse_okay(said) == "help", said
    assert rules.parse_okay("शिवाजीनगर") is None


# ---------- spoken SOS ----------
def test_spoken_sos_arms_a_countdown_and_can_be_stopped_with_na():
    armed = turn("बचाओ")
    assert armed.intent["intent"] == "sos" and armed.understood_by == "rules"
    assert armed.reply == "Mummy और Rahul Sharma को मदद के लिए बुला रहा हूँ। रोकना हो तो ‘ना’ या ‘रुको’ बोलिए।"
    assert armed.action.type == "sos" and armed.action.delay_s == actions.SOS_SECONDS and armed.action.auto
    assert [c.name for c in armed.action.contacts] == ["Mummy", "Rahul Sharma"]
    assert armed.expect == "confirm" and armed.context.pending.intent == "sos"
    assert armed.ui.screen == "confirm" and armed.ui.countdown == actions.SOS_SECONDS
    assert armed.ui.status == "मदद बुला रहा हूँ · Say ना to stop"

    stopped = turn("ना", context=armed.context)
    assert stopped.intent["intent"] == "sos_cancel" and stopped.action is None
    assert stopped.reply == "ठीक है, मदद का कॉल रोक दिया।" and stopped.context.pending is None


def test_haan_or_saying_it_again_sends_the_sos_now():
    armed = turn("emergency")
    for said in ["हाँ", "bachao", "मदद"]:
        now = turn(said, context=armed.context)
        assert now.action.type == "sos" and now.action.delay_s == 0 and now.session == "end", said
        assert now.reply == "मदद बुला ली है, लोकेशन भेज दी है। Mummy को कॉल लगा रहा हूँ, न उठे तो Rahul Sharma को लगाऊँगा।"
        assert now.ui.screen == "handoff" and now.ui.handoff.subtitle == "इमरजेंसी · Mummy, Rahul Sharma"
        assert now.action.phone == MUMMY["phone"] and "मदद" in now.action.message


def test_ruko_stops_an_armed_sos():
    armed = turn("emergency")
    r = turn("रुको", context=armed.context)
    assert r.intent["intent"] == "sos_cancel" and r.action is None and r.session == "end"


def test_unclear_words_never_stop_the_countdown():
    armed = turn("emergency")
    r = turn("अं हम्म", context=armed.context)
    assert r.context.pending.intent == "sos" and r.action is None  # still armed on the phone, asked again
    assert r.reply == armed.reply


def test_sos_without_emergency_contacts_opens_the_112_dial_screen_never_dials():
    r = turn("bachao", emergency=())
    assert r.action.type == "sos" and r.action.contacts == [] and r.action.auto is False
    assert r.action.android_uri == "tel:112" and r.action.delay_s == 0
    assert "112" in r.reply and r.ui.status == "112 का कॉल स्क्रीन · Tap the green button"
    assert r.ui.handoff.button == "112 डायल करें"


def test_sos_interrupts_any_open_question():
    card = turn("Rahul Sharma ko call karo")
    assert card.expect == "confirm"
    r = turn("bachao", context=card.context)
    assert r.intent["intent"] == "sos" and r.action.type == "sos"


def test_a_dictated_message_is_not_an_sos():
    ask = turn("Mummy ko message bhejo")
    assert ask.expect == "message"
    r = turn("emergency hai jaldi aao", context=ask.context)
    assert r.intent["intent"] != "sos" and (r.action is None or r.action.type != "sos")


def test_website_asks_once_then_opens_the_dialer():
    card = turn("emergency", platform="web")
    assert card.action is None and card.expect == "confirm" and card.reply == "Mummy को इमरजेंसी कॉल करूँ?"
    done = turn("हाँ", context=card.context, platform="web")
    assert done.action.type == "call" and done.action.web_url == f"tel:{MUMMY['phone']}" and not done.action.auto
    assert turn("emergency", platform="web", emergency=()).reply == "112 को इमरजेंसी कॉल करूँ?"


def test_sos_is_off_in_v1():
    r = turn("bachao", features=features_for("v1"))
    assert r.intent["intent"] != "sos" and r.action is None


# ---------- crash check ----------
def test_a_hard_fall_asks_are_you_okay_with_a_countdown():
    r = turn(event="crash")
    assert r.intent["intent"] == "crash_check" and r.reply == "आप ठीक हैं? ठीक हैं तो हाँ बोलिए।"
    assert r.action is None  # the phone started its own countdown before asking the server
    assert r.context.pending.intent == "crash_check" and r.ui.countdown == actions.CRASH_SECONDS
    assert r.ui.card.yes == "ठीक हूँ" and r.ui.card.no == "मदद"
    assert turn(event="crash", lang="en").reply == "Are you okay? Say yes if you are fine."


def test_saying_i_am_fine_stops_the_crash_countdown():
    for said in ["हाँ", "ठीक हूँ", "नहीं, ठीक हूँ", "main theek hoon", "रुको"]:
        r = turn(said, context=pending("crash_check"))
        assert r.intent["intent"] == "crash_ok" and r.action is None and r.context.pending is None, said
        assert r.reply == "ठीक है। ध्यान से चलाइए।"


def test_not_okay_or_help_sends_the_sos_at_once():
    for said in ["नहीं", "मदद", "ठीक नहीं हूँ", "bachao", "chot lagi hai"]:
        r = turn(said, context=pending("crash_check"))
        assert r.action is not None and r.action.type == "sos" and r.action.delay_s == 0, said


def test_unclear_answer_after_a_fall_asks_again_and_keeps_counting():
    r = turn("अं", context=pending("crash_check"))
    assert r.context.pending.intent == "crash_check" and r.action is None
    assert r.reply == "आप ठीक हैं? ठीक हैं तो हाँ बोलिए।"


def test_asking_for_something_else_after_a_fall_means_the_rider_is_fine():
    r = turn("Aditya ko call karo", context=pending("crash_check"))
    assert r.intent["intent"] == "call" and r.context.pending.intent == "call"


def test_phone_reports_it_sent_the_sos_by_itself():
    r = turn(event="sos_fired", context=pending("crash_check"))
    assert r.action is None and r.session == "end" and r.context.pending is None
    assert r.reply == "मदद बुला ली है, लोकेशन भेज दी है। Mummy को कॉल लगा रहा हूँ, न उठे तो Rahul Sharma को लगाऊँगा।"
    one = turn(event="sos_fired", context=pending("crash_check"), emergency=(MUMMY,))
    assert one.reply == "मदद बुला ली है। Mummy को कॉल लगा रहा हूँ और लोकेशन भेज दी है।"


# ---------- emergency contacts by voice ----------
def test_add_an_emergency_contact_by_voice():
    card = turn("Aditya ko emergency contact banao", emergency=())
    assert card.intent == {"intent": "emergency_contact", "contact": "Aditya"}
    assert card.reply == "Aditya को इमरजेंसी कॉन्टैक्ट बनाऊँ?" and card.expect == "confirm" and card.profile_update is None
    saved = turn("हाँ", context=card.context, emergency=())
    assert saved.reply == "Aditya अब आपके इमरजेंसी कॉन्टैक्ट हैं।" and saved.action is None
    assert saved.profile_update == {"emergency_contacts": [{"name": "Aditya", "phone": "+919811100004", "aliases": []}]}


def test_added_contact_goes_after_the_ones_already_saved():
    card = turn("आदित्य को इमरजेंसी कॉन्टैक्ट बनाओ")
    saved = turn("हाँ", context=card.context)
    assert [c["name"] for c in saved.profile_update["emergency_contacts"]] == ["Mummy", "Rahul Sharma", "Aditya"]


def test_saying_no_saves_nothing():
    card = turn("Aditya ko emergency contact banao", emergency=())
    r = turn("ना", context=card.context, emergency=())
    assert r.profile_update is None and r.reply == "ठीक है, रद्द कर दिया।"


def test_asks_whom_then_which_one():
    ask = turn("emergency contact add karo", emergency=())
    assert ask.reply == "किसे इमरजेंसी कॉन्टैक्ट बनाऊँ?" and ask.context.pending.ask == "who"
    which = turn("Rahul", context=ask.context, emergency=())
    assert which.expect == "pick" and which.reply == "कौन से: Sharma और Verma?"
    card = turn("Verma", context=which.context, emergency=())
    assert card.reply == "Rahul Verma को इमरजेंसी कॉन्टैक्ट बनाऊँ?"
    saved = turn("हाँ", context=card.context, emergency=())
    assert saved.profile_update["emergency_contacts"][0]["phone"] == "+919811100003"


def test_same_person_twice_and_more_than_three():
    again = turn("Mummy ko emergency contact banao")
    assert again.reply == "Mummy पहले से इमरजेंसी कॉन्टैक्ट हैं।" and again.profile_update is None
    full = turn("Aditya ko emergency contact banao", emergency=(MUMMY, RAHUL, CONTACTS[2]))
    assert full.reply == "तीन इमरजेंसी कॉन्टैक्ट पहले से हैं। ऐप में एक हटाइए।" and full.profile_update is None


def test_unknown_name_asks_again():
    r = turn("Sunita ko emergency contact banao", emergency=())
    assert r.reply == "Sunita नहीं मिले। नाम फिर से बोलिए।" and r.context.pending.intent == "emergency_contact"
