"""Noise handling (no network): the recorder tells the server how noisy it was, and DriveSafe says what will help."""
import asyncio

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Profile, TurnRequest


def turn(text, noise="quiet", context=None, lang="hi"):
    req = TurnRequest(text=text, lang=lang, context=context, noise=noise, platform="android", profile=Profile(city="Pune"))
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB, understand=None))


def test_not_understood_in_a_quiet_place_asks_to_repeat():
    r = turn("अं हम्म")
    assert r.reply == "माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।" and r.ui.screen == "unclear"


def test_not_understood_in_noise_asks_to_speak_up():
    for noise in ("noisy", "loud"):
        r = turn("अं हम्म", noise=noise)
        assert r.reply == "शोर बहुत है। फ़ोन के पास, ज़ोर से बोलिए।", noise
        assert r.ui.screen == "unclear" and r.action is None and r.context.misses == 1
    assert turn("blah blah", noise="loud", lang="en").reply == "It is noisy. Please speak louder, close to the phone."


def test_noise_never_changes_a_sentence_that_was_understood():
    quiet, loud = turn("शिवाजीनगर चलो"), turn("शिवाजीनगर चलो", noise="loud")
    assert loud.reply == quiet.reply and loud.expect == "confirm" and loud.action is None


def test_two_misses_in_noise_still_give_up_politely():
    first = turn("अं हम्म", noise="loud")
    second = turn("अं हम्म", noise="loud", context=first.context)
    assert second.ui.screen == "gave_up" and second.session == "end"
