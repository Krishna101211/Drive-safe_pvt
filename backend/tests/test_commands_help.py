"""Every phrase the app teaches (src/app/commands.json: help screen, home examples, setup tips) must really do what
the help says, in every language. Change a phrase there and this proves it still works."""
import asyncio
import json
from pathlib import Path

import pytest

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.schemas import Contact, Context, Pending, Profile, TurnRequest

COMMANDS = json.loads((Path(__file__).resolve().parents[2] / "src" / "app" / "commands.json").read_text(encoding="utf-8"))
P = Profile(city="Bengaluru", contacts=[Contact(name="Rahul", phone="+919800000001"), Contact(name="Mummy", phone="+919800000002"),
                                       Contact(name="Mom", phone="+919800000002"), Contact(name="Aai", phone="+919800000003"),
                                       Contact(name="Amma", phone="+919800000004"), Contact(name="राहुल", phone="+919800000001"),
                                       Contact(name="ರಾಹುಲ್", phone="+919800000001")],
            emergency_contacts=[Contact(name="Aai", phone="+919800000003")])
CASES = [(lang, item) for lang, block in COMMANDS.items() if not lang.startswith("_") for item in block["items"]]


@pytest.mark.parametrize("lang,item", CASES, ids=[f"{lang}:{item['what']}" for lang, item in CASES])
def test_every_taught_phrase_works(lang, item):
    ringing = Context(pending=Pending(ask="confirm", intent="incoming_call", contact=Contact(name="Rahul", phone="+919800000001")))
    req = TurnRequest(text=item["say"], lang=lang, platform="android", profile=P, lock_lang=True,
                      context=ringing if item["intent"] in ("answer_call",) else None)
    r = asyncio.run(run_turn(req, features=features_for("v3"), job=DEMO_JOB))  # rules only: works even if the AI is busy
    got = r.action.type if item["intent"] == "answer_call" and r.action else r.intent.get("intent")
    assert got == item["intent"], (lang, item["say"], r.intent, r.reply)
    assert ("Orion" in item["say"]) == item.get("orion", True)  # the name is taught exactly where it is needed


def test_same_commands_in_every_language():
    langs = [k for k in COMMANDS if not k.startswith("_")]
    intents = {lang: [i["intent"] for i in COMMANDS[lang]["items"]] for lang in langs}
    assert all(v == intents["hi"] for v in intents.values()), intents
