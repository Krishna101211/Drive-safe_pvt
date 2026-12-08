"""Riders speak with masculine or feminine verb forms ("गया / गई", "रहा / रही", "पडलो / पडले"). DriveSafe never
detects or uses gender: both forms must get exactly the same answer."""
import asyncio

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Contact, Profile, TurnRequest

P = Profile(city="Bengaluru", contacts=[Contact(name="राहुल", phone="+919800000001")],
            emergency_contacts=[Contact(name="राहुल", phone="+919800000001")])


def intent(text):
    req = TurnRequest(text=text, lang="hi", platform="android", profile=P, lock_lang=True)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB)).intent["intent"]


@pytest.mark.parametrize("masc,fem,expected", [
    ("मैं गिर गया", "मैं गिर गई", "sos"),
    ("मी पडलो", "मी पडले", "sos"),
    ("मैं कोरमंगला जा रहा हूँ, रास्ता बताओ", "मैं कोरमंगला जा रही हूँ, रास्ता बताओ", "directions"),
    ("राहुल को बोलो मैं आ रहा हूँ", "राहुल को बोलो मैं आ रही हूँ", "message"),
    ("मैं पाँच मिनट में पहुँचूँगा राहुल को बोल दो", "मैं पाँच मिनट में पहुँचूँगी राहुल को बोल दो", "message"),
    ("मैं थक गया हूँ", "मैं थक गई हूँ", "unwell"),
    ("मी थकलो आहे", "मी थकले आहे", "unwell"),
    ("main thak gaya hoon", "main thak gayi hoon", "unwell"),
])
def test_masculine_and_feminine_forms_get_the_same_answer(masc, fem, expected):
    assert intent(masc) == intent(fem) == expected
