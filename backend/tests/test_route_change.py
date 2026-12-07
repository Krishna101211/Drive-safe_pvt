"""While Maps is already guiding the rider, a new place changes the route at once (no yes / no card while riding).
The first route still asks "चलें?" (design rule 6)."""
import asyncio

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Context, Profile, TurnRequest

PROFILE = Profile(city="Pune")


def turn(text: str, context: Context | None = None):
    req = TurnRequest(text=text, lang="hi", platform="android", profile=PROFILE, lock_lang=True, context=context)
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


def test_first_route_asks_then_a_new_place_changes_it_without_a_card():
    first = turn("शिवाजीनगर चलो")
    assert first.ui.screen == "confirm" and first.ui.card  # the first route asks
    going = turn("हाँ", context=first.context)
    assert going.action and going.action.type == "directions"
    assert going.context.navigating  # Maps is guiding now

    # the app keeps only the route between turns (session ended)
    kept = Context(navigating=going.context.navigating)
    change = turn("वाकड चलो", context=kept)
    assert change.ui.screen != "confirm" and change.ui.card is None
    assert change.action and change.action.type == "directions" and change.action.label == "वाकड"
    assert change.context.navigating == "वाकड"


def test_without_a_route_the_place_is_still_confirmed():
    r = turn("वाकड चलो", context=Context())
    assert r.ui.screen == "confirm" and r.ui.card
