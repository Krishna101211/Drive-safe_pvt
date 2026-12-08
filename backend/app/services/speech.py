"""Speech-to-text chain and text-to-speech with cache + daily budget. Every external call is budgeted."""
from __future__ import annotations

import asyncio
import struct
import time

from ..config import Settings
from ..languages import WHISPER_PROMPTS, codes, locked_codes
from ..nlu.text import normalize
from .audio import analyze
from .providers import GroqClient, ProviderError, SarvamClient, SttResult, WisprClient
from .store import Caches, Events, Usage, sha

MIN_SECONDS, MAX_SECONDS, MAX_BYTES = 0.3, 15.0, 1_500_000


class NoSpeech(Exception):
    """The audio held no words. Not an error: the client just listens again."""

    def __init__(self, reason: str = "no_speech"):
        super().__init__(reason)
        self.reason = reason  # no_speech (engine heard nothing) / silence / steady_noise / no_voice (gated, free)


class Unavailable(Exception):
    """No engine could serve this (key not set / budget used up / provider down). Client uses its free fallback."""

    def __init__(self, reason: str, tried: list[str]):
        super().__init__(reason)
        self.reason, self.tried = reason, tried


def wav_seconds(audio: bytes) -> float | None:
    """Duration of a PCM WAV, or None if it is not a WAV we can read (then only size limits apply)."""
    if len(audio) < 44 or audio[:4] != b"RIFF" or audio[8:12] != b"WAVE":
        return None
    pos, byte_rate = 12, 0
    while pos + 8 <= len(audio):
        cid, size = audio[pos:pos + 4], struct.unpack("<I", audio[pos + 4:pos + 8])[0]
        if cid == b"fmt " and size >= 16:
            byte_rate = struct.unpack("<I", audio[pos + 16:pos + 20])[0]
        elif cid == b"data":
            return min(size, len(audio) - pos - 8) / byte_rate if byte_rate else None
        pos += 8 + size + (size & 1)
    return None


class SpeechService:
    def __init__(self, settings: Settings, sarvam: SarvamClient | None, groq: GroqClient | None,
                 usage: Usage, caches: Caches, events: Events, wispr: WisprClient | None = None):
        self.s, self.sarvam, self.groq, self.wispr = settings, sarvam, groq, wispr
        self.usage, self.caches, self.events = usage, caches, events
        self._inflight: dict[str, asyncio.Future[bytes]] = {}

    # ---------- speech -> text ----------
    def stt_engines(self, prefer: str | None = None) -> list[str]:
        """Engines to try, in order. prefer="wispr" (the rider's Wispr Flow switch) puts Wispr Flow first; the
        others stay behind it, so a Wispr hiccup never leaves the rider unheard."""
        ready = {"sarvam": self.sarvam is not None, "groq": self.groq is not None, "wispr": self.wispr is not None}
        order = list(self.s.stt_order)
        if prefer and prefer in ready:
            order = [prefer] + [n for n in order if n != prefer]
        return [name for name in order if ready.get(name)]

    async def transcribe(self, audio: bytes, content_type: str, lang: str, keyterms: list[str], *,
                         lock: bool = False, prefer: str | None = None) -> SttResult:
        """lock = the rider's language is fixed for this ride: every engine is told it (no auto-detect, so road noise
        can't flip the language). Unlocked: auto-detect, as before (the website)."""
        engines = self.stt_engines(prefer)
        if not engines:
            raise Unavailable("key_not_set", [])
        noisy, short = False, False
        if self.s.audio_gate:  # free check: silence and steady background noise never reach a paid engine
            stats = analyze(audio)
            if stats is not None:
                if not stats.has_voice:
                    self.events.log("stt", lang=lang, provider="gate", outcome=f"gated_{stats.reject_reason}")
                    raise NoSpeech(stats.reject_reason or "no_voice")
                noisy, short = stats.noisy, stats.voice_ms < 400
        c, tried = (locked_codes(lang) if lock else codes(lang)), []
        for name in engines:
            if not self.usage.try_consume(f"{name}_stt_calls"):
                tried.append(f"{name}:budget")
                continue
            t0 = time.perf_counter()
            try:
                if name == "wispr":
                    res = await self.wispr.transcribe(audio, c["wispr"], keyterms)  # type: ignore[union-attr]
                elif name == "sarvam":
                    res = await self.sarvam.transcribe(audio, content_type, c["sarvam"], c["sarvam_mode"], keyterms)  # type: ignore[union-attr]
                else:
                    prompt = WHISPER_PROMPTS.get(lang, "") + (" " + ", ".join(keyterms) if keyterms else "")
                    res = await self.groq.transcribe(audio, content_type, c["groq"], prompt)  # type: ignore[union-attr]
            except ProviderError as e:
                tried.append(f"{name}:{e.reason}")
                self.events.log("stt", lang=lang, provider=name, outcome="error", latency_ms=_ms(t0))
                continue
            self.events.log("stt", lang=lang, provider=name, outcome="ok" if res.text else "empty", latency_ms=_ms(t0))
            if not res.text:
                raise NoSpeech()  # silence is silence: do NOT pay a second engine to hear it
            if (noisy or short) and _is_hint_echo(res.text, keyterms):
                # the whole transcript is one hint word, from noisy / very short audio: the engine echoed its hint
                self.events.log("stt", lang=lang, provider=name, outcome="hint_echo")
                raise NoSpeech("hint_echo")
            res.noisy = noisy
            return res
        raise Unavailable("all_failed", tried)

    # ---------- self-test: are both keys working? ----------
    async def selftest(self) -> dict[str, dict]:
        """Sarvam speaks one sentence, then Sarvam AND Groq speech-to-text each transcribe it: proves every speech key
        works, even the backup that only runs when Sarvam fails. Budgeted like real calls; no key is ever returned."""
        out: dict[str, dict] = {}
        wav = None

        async def run(name: str, budget: str, call):
            if not self.usage.try_consume(budget):
                out[name] = {"ok": False, "detail": "daily budget used"}
                return None
            t0 = time.perf_counter()
            try:
                res = await call()
            except ProviderError as e:
                out[name] = {"ok": False, "detail": e.reason, "ms": _ms(t0)}
                return None
            out[name] = {"ok": True, "ms": _ms(t0)}
            return res

        sentence = "नमस्ते, मुझे कोरमंगला जाना है"
        if self.sarvam is None:
            out["sarvam_voice"] = out["sarvam_stt"] = {"ok": False, "detail": "key not set"}
        else:
            wav = await run("sarvam_voice", "sarvam_tts_chars", lambda: self.sarvam.speak(sentence, "hi-IN"))  # type: ignore[union-attr]
        c = codes("hi")
        if wav and self.sarvam is not None:
            r = await run("sarvam_stt", "sarvam_stt_calls",
                          lambda: self.sarvam.transcribe(wav, "audio/wav", c["sarvam"], c["sarvam_mode"], []))  # type: ignore[union-attr]
            if r is not None:
                out["sarvam_stt"]["detail"] = r.text[:60]
        if self.groq is None:
            out["groq_stt"] = {"ok": False, "detail": "key not set"}
        elif wav:
            r = await run("groq_stt", "groq_stt_calls", lambda: self.groq.transcribe(wav, "audio/wav", None, ""))  # type: ignore[union-attr]
            if r is not None:
                out["groq_stt"]["detail"] = r.text[:60]
        else:
            out["groq_stt"] = {"ok": False, "detail": "no test audio (Sarvam voice failed)"}
        return out

    # ---------- text -> speech ----------
    def tts_ready(self) -> bool:
        return self.sarvam is not None and self.s.tts_provider == "sarvam"

    async def speak(self, text: str, lang: str) -> tuple[bytes, bool]:
        """Returns (wav, from_cache). Same sentence = paid once, then served from the database forever."""
        if not self.tts_ready():
            raise Unavailable("key_not_set", [])
        tts_lang = codes(lang)["tts"]
        key = sha(self.s.sarvam_tts_model, tts_lang, text)
        cached = self.caches.get_tts(key)
        if cached:
            self.events.log("tts", lang=lang, provider="cache", outcome="cache_hit")
            return cached, True
        if key in self._inflight:  # the same sentence is being generated right now: wait for it
            return await asyncio.shield(self._inflight[key]), True
        if not self.usage.try_consume("sarvam_tts_chars", len(text)):
            raise Unavailable("budget", ["sarvam:budget"])
        fut: asyncio.Future[bytes] = asyncio.get_running_loop().create_future()
        self._inflight[key] = fut
        t0 = time.perf_counter()
        try:
            wav = await self.sarvam.speak(text, tts_lang)  # type: ignore[union-attr]
            self.caches.put_tts(key, tts_lang, text, wav)
            self.events.log("tts", lang=lang, provider="sarvam", outcome="ok", latency_ms=_ms(t0))
            fut.set_result(wav)
            return wav, False
        except ProviderError as e:
            self.events.log("tts", lang=lang, provider="sarvam", outcome="error", latency_ms=_ms(t0))
            fut.set_exception(Unavailable(e.reason, [f"sarvam:{e.reason}"]))
            fut.exception()  # mark retrieved
            raise Unavailable(e.reason, [f"sarvam:{e.reason}"]) from e
        finally:
            self._inflight.pop(key, None)


def _is_hint_echo(text: str, keyterms: list[str]) -> bool:
    t = normalize(text)
    return bool(t) and any(t == normalize(k) for k in keyterms)


def _ms(t0: float) -> int:
    return int((time.perf_counter() - t0) * 1000)
