"""Accuracy layer: audio gate (silence / noise never paid for), expected words, place-name correction,
and the safety rule that a low-confidence "हाँ" is never acted on."""
import asyncio
import json

import pytest
from conftest import hum, silence, wav

from app.dialog.engine import run_turn
from app.features import DEMO_JOB, features_for
from app.nlu import vocab
from app.schemas import Contact, Profile, SavedPlace, TurnRequest
from app.services.audio import analyze


# ---------------- audio gate ----------------

def test_speech_like_audio_passes_the_gate():
    s = analyze(wav(1.2))
    assert s is not None and s.has_voice and s.voice_ms >= 90 and s.snr_db > 10


@pytest.mark.parametrize("clip,reason", [(silence(1.5), "silence"), (hum(1.5), "steady_noise")])
def test_silence_and_steady_noise_are_rejected(clip, reason):
    s = analyze(clip)
    assert s is not None and not s.has_voice and s.reject_reason == reason


def test_bluetooth_rate_audio_is_analysed_too():
    s = analyze(wav(1.0, rate=8000))
    assert s is not None and s.sample_rate == 8000 and s.has_voice


def test_non_wav_audio_skips_the_gate():
    assert analyze(b"OggS" + b"\x00" * 3000) is None


def test_silence_never_reaches_a_paid_engine(make_client, fake):
    c = make_client()
    r = c.post("/api/v1/transcribe", files={"audio": ("a.wav", silence(1.5), "audio/wav")})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "silence" and fake.calls == {}
    r = c.post("/api/v1/transcribe", files={"audio": ("a.wav", hum(1.5), "audio/wav")})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "steady_noise" and fake.calls == {}


def test_gate_can_be_switched_off(make_client, fake):
    c = make_client(audio_gate=False)
    fake.sarvam_stt = (200, {"transcript": ""})
    r = c.post("/api/v1/transcribe", files={"audio": ("a.wav", silence(1.5), "audio/wav")})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "no_speech" and fake.n("speech-to-text") == 1


# ---------------- expected words ----------------

def test_keyterms_put_the_riders_own_words_first_and_respect_the_limit():
    prof = Profile(city="Pune", places=[SavedPlace(name="dukaan", address="Shop 4, FC Road")],
                   contacts=[Contact(name=f"Person {i}", phone=f"+9199999000{i:02d}") for i in range(40)])
    terms = vocab.keyterms(prof, ["Customer"])
    assert terms[:2] == ["Customer", "dukaan"] and "Person 0" in terms and "Hinjewadi" in terms
    assert len(terms) <= 50 and len({t.lower() for t in terms}) == len(terms)
    assert "Person 20" not in terms  # contacts are capped so places still fit


@pytest.mark.parametrize("city,key", [("Bangalore", "bengaluru"), ("पुणे", "pune"), ("Bombay", "mumbai"),
                                      ("नागपूर", "nagpur"), ("Ahmedabad", None)])
def test_city_aliases(city, key):
    assert vocab.city_key(city) == key


# ---------------- place correction ----------------

@pytest.mark.parametrize("heard,fixed", [
    ("सिवाजी नगर चलो", "Shivajinagar चलो"),
    ("मुझे हिंजवडी जाना है", "मुझे Hinjewadi जाना है"),
    ("take me to Kothrood", "take me to Kothrud"),
    ("Hinjawadi phase 1 chalo", "Hinjewadi phase 1 chalo"),
])
def test_misheard_places_are_fixed(heard, fixed):
    text, fixes = vocab.correct_places(heard, vocab.known_places(Profile(city="Pune")))
    assert text == fixed and fixes


@pytest.mark.parametrize("text", ["Rahul ko call karo", "maps kholo", "मम्मी को बोलो खाना रख देना",
                                  "petrol pump kahan hai", "haan", "Shivajinagar chalo"])
def test_ordinary_words_are_never_changed(text):
    assert vocab.correct_places(text, vocab.known_places(Profile(city="Pune")))[0] == text


def test_voice_turn_returns_the_corrected_place(make_client, fake):
    c = make_client()
    fake.sarvam_stt = (200, {"transcript": "सिवाजी नगर चलो", "language_code": "hi-IN"})
    fake.llm = {"intent": "directions", "destination": "Shivajinagar", "origin": None, "mode": None, "query": None}
    body = {"lang": "hi", "profile": {"city": "Pune"}}
    r = c.post("/api/v1/voice-turn", data={"request": json.dumps(body)},
               files={"audio": ("a.wav", wav(1.0), "audio/wav")}).json()
    assert r["transcript"] == "Shivajinagar चलो" and r["corrections"] == ["सिवाजी नगर → Shivajinagar"]
    assert "Hinjewadi" in fake.body("speech-to-text")  # the city's localities were sent as expected words


# ---------------- safety: unsure "हाँ" ----------------

def _turn(req: TurnRequest):
    return asyncio.run(run_turn(req, features=features_for("v2"), job=DEMO_JOB))


def _confirm_card() -> dict:
    t = _turn(TurnRequest(text="Rahul ko call karo", lang="hinglish", platform="android",
                                   profile=Profile(contacts=[Contact(name="Rahul Sharma", phone="+919999900001")])))
    assert t.expect == "confirm"
    return t.context.model_dump()


def test_low_confidence_yes_is_asked_again_not_acted_on():
    ctx = _confirm_card()
    prof = Profile(contacts=[Contact(name="Rahul Sharma", phone="+919999900001")])
    r = _turn(TurnRequest(text="हाँ", lang="hinglish", platform="android", context=ctx, profile=prof, stt_confidence=0.2))
    assert r.action is None and r.expect == "confirm" and r.context.misses == 1
    r = _turn(TurnRequest(text="हाँ", lang="hinglish", platform="android", context=ctx, profile=prof, stt_confidence=0.9))
    assert r.action is not None and r.action.type == "call"


def test_confidence_unknown_still_works_as_before():
    ctx = _confirm_card()
    prof = Profile(contacts=[Contact(name="Rahul Sharma", phone="+919999900001")])
    r = _turn(TurnRequest(text="हाँ", lang="hinglish", platform="android", context=ctx, profile=prof))
    assert r.action is not None and r.action.type == "call"


def test_noisy_flag_only_for_loud_background():
    from conftest import _pcm_wav
    import math
    import random
    assert analyze(wav(1.5)).noisy is False  # clean speech
    rng = random.Random(9)
    loud = []
    for i in range(24000):
        t = i / 16000
        voice = 14000 * max(0.0, math.sin(2 * math.pi * 4 * t)) * math.sin(2 * math.pi * 180 * t)
        loud.append(int(max(-32768, min(32767, voice + rng.gauss(0, 3000)))))
    s = analyze(_pcm_wav(loud, 16000))
    assert s.has_voice and s.noisy  # still heard, but the app is told it is loud


def test_hint_word_heard_in_noise_is_treated_as_silence(make_client, fake):
    """In road noise Sarvam once 'heard' the hinted city. A transcript that is only a hint word, from noisy or very
    short audio, is not trusted."""
    from conftest import _pcm_wav
    import math
    import random
    rng = random.Random(9)
    loud = []
    for i in range(24000):
        t = i / 16000
        voice = 14000 * max(0.0, math.sin(2 * math.pi * 4 * t)) * math.sin(2 * math.pi * 180 * t)
        loud.append(int(max(-32768, min(32767, voice + rng.gauss(0, 3000)))))
    c = make_client()
    fake.sarvam_stt = (200, {"transcript": "Pune.", "language_code": "hi-IN"})
    r = c.post("/api/v1/transcribe", data={"keyterms": '["Pune"]'},
               files={"audio": ("a.wav", _pcm_wav(loud, 16000), "audio/wav")})
    assert r.status_code == 422 and r.json()["detail"]["reason"] == "hint_echo"
    # the same word from clear speech is fine
    r = c.post("/api/v1/transcribe", data={"keyterms": '["Pune"]'}, files={"audio": ("a.wav", wav(1.5), "audio/wav")})
    assert r.status_code == 200 and r.json()["text"] == "Pune."


def test_transcribe_city_fixes_places_but_is_not_a_hint(make_client, fake):
    c = make_client()
    fake.sarvam_stt = (200, {"transcript": "सिवाजी नगर चलो", "language_code": "hi-IN"})
    r = c.post("/api/v1/transcribe", data={"city": "Pune"}, files={"audio": ("a.wav", wav(1.0), "audio/wav")}).json()
    assert r["text"] == "Shivajinagar चलो" and r["corrections"] == ["सिवाजी नगर → Shivajinagar"]
    assert "keyterms" not in fake.body("speech-to-text")
