"""Third layer: understanding by meaning (multilingual-e5-small). Runs only where the model files are present
(they are downloaded when the server image is built); skipped otherwise."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu.semantic import SemanticNlu
from app.schemas import Profile, TurnRequest

NLU = SemanticNlu()
pytestmark = pytest.mark.skipif(not NLU.available, reason="model files not downloaded (backend/models/e5-small)")


def turn(text: str, lang: str = "hi"):
    req = TurnRequest(text=text, lang=lang, platform="android", profile=Profile(city="Pune"), lock_lang=True)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB, meaning=NLU))  # no AI model


@pytest.mark.parametrize("text,intent", [
    ("मला पुणे स्टेशनला पोचव", "directions"),
    ("pune station ka raasta chahiye", "directions"),
    ("ಕೋರಮಂಗಲಕ್ಕೆ ಕರ್ಕೊಂಡು ಹೋಗು", "directions"),
    ("दीदी को फोन लगा दो", "call"),
    ("koi hotel hai aas paas", "search_nearby"),
    ("pahunchne mein kitna waqt", "route_info"),
    ("naksha chalu karo", "open_maps"),
])
def test_new_ways_of_saying_it_are_understood_by_meaning(text, intent):
    assert NLU.classify(text)[0] == intent


@pytest.mark.parametrize("text", ["आज ऑफिस में बहुत काम था", "bhai tu kahan hai", "ಇವತ್ತು ಮಳೆ ಬರುತ್ತಾ", "kuch nahi bas aise hi",
                                  "aaj bahut thand hai"])
def test_chatter_is_never_a_request(text):
    assert NLU.classify(text) is None


def test_the_place_comes_from_the_words_and_is_confirmed():
    r = turn("pune station ka raasta chahiye")
    assert r.understood_by in ("rules", "meaning")
    assert r.ui.screen == "confirm" and r.ui.card  # still asks "चलें?" before Maps opens
