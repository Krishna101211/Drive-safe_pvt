"""Many ways to ask for the same route, in every language, even when the AI model is busy (rules only).
Speech-to-text writes English spoken by a Hindi / Marathi / Kannada rider in that language's letters."""
import pytest

from app.nlu import rules

ROUTE = [
    # English
    ("tell me route to pune station", "pune station"),
    ("show me route to pune station", "pune station"),
    ("show me the route pune station", "pune station"),
    ("navigate to pune station", "pune station"),
    ("take me to pune station", "pune station"),
    ("I want to go to pune station", "pune station"),
    ("how do I go to pune station", "pune station"),
    ("can you show me the way to pune station", "pune station"),
    ("give me directions for pune station", "pune station"),
    ("drop me at pune station", "pune station"),
    ("how can i reach koregaon park", "koregaon park"),
    ("umm take me to hinjewadi", "hinjewadi"),
    ("could you please navigate to baner", "baner"),
    # Hindi, and English in Devanagari
    ("टेल मी रूट टू पुणे स्टेशन", "पुणे स्टेशन"),
    ("शो मी रूट टू पुणे स्टेशन प्लीज", "पुणे स्टेशन"),
    ("शो मी द रूट पुणे स्टेशन", "पुणे स्टेशन"),
    ("नेविगेट टू पुणे स्टेशन", "पुणे स्टेशन"),
    ("टेक मी टू पुणे स्टेशन", "पुणे स्टेशन"),
    ("आई वांट टू गो टू पुणे स्टेशन", "पुणे स्टेशन"),
    ("पुणे स्टेशन का रूट बताओ", "पुणे स्टेशन"),
    ("उम्म पुणे स्टेशन ले चलो", "पुणे स्टेशन"),
    ("mujhe koregaon park jana hai", "koregaon park"),
    # Marathi
    ("मला पुणे स्टेशनला जायचं आहे", "पुणे स्टेशन"),
    ("ड्रॉप मी ॲट स्वारगेट", "स्वारगेट"),
    ("टेल मी द वे टू शिवाजीनगर", "शिवाजीनगर"),
    # Kannada, and English in Kannada letters
    ("ಟೇಕ್ ಮೀ ಟು ಮೆಜೆಸ್ಟಿಕ್", "ಮೆಜೆಸ್ಟಿಕ್"),
    ("ಶೋ ಮೀ ರೂಟ್ ಟು ಕೋರಮಂಗಲ", "ಕೋರಮಂಗಲ"),
    ("ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು", "ಕೋರಮಂಗಲ"),
    ("ಮೆಜೆಸ್ಟಿಕ್ ರೂಟ್ ತೋರಿಸು", "ಮೆಜೆಸ್ಟಿಕ್"),
]


@pytest.mark.parametrize("text,place", ROUTE)
def test_every_way_of_asking_for_a_route(text, place):
    u = rules.understand(text)
    assert u["intent"] == "directions", text
    assert u["destination"].lower() == place


@pytest.mark.parametrize("text", ["मी पुण्याला जातो", "आई को कॉल करो", "मी घरी आहे"])
def test_real_words_are_never_rewritten(text):
    """'मी' is "I" in Marathi and 'आई' is mother: only "शो मी" / "आई वांट" are English."""
    assert rules.canon(text) == text
