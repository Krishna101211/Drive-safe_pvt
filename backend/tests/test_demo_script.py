"""docs/DEMO_SCRIPT_BENGALURU.md, scene by scene, with NO AI model (rules only): the demo works even if Groq is busy.
If a change breaks a line of the script, this fails."""
import asyncio
from urllib.parse import unquote

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Contact, Context, Profile, TurnRequest

P = Profile(city="Bengaluru", vehicle="bike",
            contacts=[Contact(name="मम्मी", phone="+919800000002"), Contact(name="राहुल", phone="+919800000001")],
            emergency_contacts=[Contact(name="मम्मी", phone="+919800000002")])


def turn(text="", context=None, event="utterance", caller=None):
    req = TurnRequest(text=text, event=event, caller=caller, lang="hi", platform="android", profile=P, lock_lang=True,
                      context=context)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))  # understand=None: no AI


def maps(r):
    return unquote(r.action.android_uri) if r.action else ""


def test_scene_1_start_and_name_alone():
    assert turn(event="start").reply == "बताइए, क्या करना है?"
    assert turn("Orion").ui.screen != "unclear"


def test_scene_2_route_asks_then_starts_koramangala():
    r = turn("मुझे कोरमंगला जाना है")
    assert r.ui.screen == "confirm" and r.reply == "कोरमंगला चलें?"
    go = turn("हाँ", r.context)
    assert go.action.type == "directions" and "Koramangala, Bengaluru" in maps(go)
    assert go.context.navigating


def test_scene_3_route_change_while_riding_needs_no_card():
    r = turn("इंदिरानगर चलो", Context(navigating="Koramangala"))
    assert r.ui.card is None and r.action.type == "directions" and "Indiranagar, Bengaluru" in maps(r)


def test_scene_4_nearby_in_any_pronunciation_goes_to_maps_in_english():
    for said, query in [("पास में अस्पताल दिखाओ", "hospital"), ("पास में हॉस्पिटल दिखाओ", "hospital"),
                        ("पास में पेट्रोल पंप दिखाओ", "petrol pump"), ("पास में दवाई की दुकान दिखाओ", "pharmacy"),
                        ("पास में स्कूल दिखाओ", "school"), ("पास में एटीएम दिखाओ", "ATM")]:
        r = turn(said)
        assert r.action.type == "search" and maps(r) == f"geo:0,0?q={query}", said


def test_scene_5_traffic_and_where_is():
    t = turn("सिल्क बोर्ड पर ट्रैफिक कैसा है")
    assert t.intent["intent"] == "traffic" and "Silk Board" in unquote(t.action.web_url)
    w = turn("मेजेस्टिक कहाँ है")
    assert w.intent["intent"] == "show_place" and "Majestic, Bengaluru" in maps(w)


def test_scene_6_call_and_message_ask_first():
    c = turn("मम्मी को कॉल करो")
    assert c.reply == "मम्मी को कॉल करूँ?"
    assert turn("हाँ", c.context).action.type == "call"
    m = turn("राहुल को मैसेज करो कि मैं दस मिनट में पहुँच रहा हूँ")
    assert m.ui.screen == "confirm" and "दस मिनट" in m.reply
    assert turn("हाँ", m.context).action.type == "message"


def test_scene_7_incoming_call_answered_by_voice():
    ring = turn(event="incoming_call", caller=Contact(name="राहुल", phone="+919800000001"))
    assert "राहुल" in ring.reply
    assert turn("उठाओ", ring.context).action.type == "answer_call"


def test_scene_8_orion_mall_is_a_place_and_na_cancels():
    r = turn("ओरायन मॉल चलो")
    assert r.reply == "ओरायन मॉल चलें?"
    assert turn("ना", r.context).action is None


def test_scene_9_close_maps():
    r = turn("मैप बंद करो", Context(navigating="Indiranagar"))
    assert r.action.type == "close_maps" and r.reply == "ठीक है, मैप बंद कर दिया।"


def test_scene_10_sos_counts_down_and_ruko_stops_it():
    s = turn("बचाओ")
    assert s.action.type == "sos" and "मम्मी" in s.reply
    stop = turn("रुको", s.context)
    assert stop.intent["intent"] == "sos_cancel"
