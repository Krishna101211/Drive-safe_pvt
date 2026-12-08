"""The AI model that understands what the rider said (Groq, openai/gpt-oss-20b, JSON mode).

Every sentence that is not an instant control (stop / cancel / repeat) goes here first. If the model is not
available (no key, daily budget used, error), the free rules in nlu/rules.py answer instead, in the same shape:
  {"intent": ..., "destination": str|None, "origin": str|None, "mode": str|None, "query": str|None}
Answers are cached in the database: the same sentence never costs twice.
"""
from __future__ import annotations

import logging
import time

from ..services.providers import GroqClient, ProviderError, RateLimited
from ..services.store import Caches, Events, Usage, sha
from . import rules
from .text import normalize

log = logging.getLogger("drivesafe.llm")

INTENTS = {"directions", "change_destination", "open_maps", "search_nearby", "show_place", "traffic", "route_info",
           "call", "message", "cancel", "repeat", "end", "greeting", "open_app", "yes", "no", "unknown"}
AVOID = {"tolls", "highways"}
MODES = {"two_wheeler", "driving", "walking", "transit"}

# Kept short on purpose: Groq's free tier allows 8,000 tokens per minute, so fewer prompt tokens = more riders.
SYSTEM = """DriveSafe: voice assistant for Indian bike riders, delivery partners and cab drivers.
Input: ONE spoken sentence in Hindi, Hinglish, Marathi or English (often mixed; English may even be written in Devanagari, e.g. "टेक मी टू शिवाजीनगर" = take me to Shivajinagar). Marathi joins endings to words: "शिवाजीनगरला जायचं आहे" = go to Shivajinagar (destination "शिवाजीनगर"), "राहुलला फोन लाव" = call Rahul, "आईला सांग जेवण ठेव" = message Aai "जेवण ठेव", "मला स्टेशनला सोडा" = drop me at the station (directions), हो/होय/चालेल = yes, नाही/नको = no. Kannada too: "ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು" = go to Koramangala (destination "ಕೋರಮಂಗಲ", without ಕ್ಕೆ/ಗೆ/ಇಂದ), "ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡು" = call Rahul, "ಅಮ್ಮನಿಗೆ ಮೆಸೇಜ್ ಕಳಿಸು ಬರ್ತಿದ್ದೀನಿ" = message Amma "ಬರ್ತಿದ್ದೀನಿ", ಹೌದು/ಸರಿ = yes, ಬೇಡ/ಇಲ್ಲ = no. "Orion" is the assistant's name: ignore it, but "Orion Mall" is a place in Bengaluru. Reply ONLY with JSON:
{"intent":"","destination":null,"origin":null,"mode":null,"query":null,"stops":[],"avoid":[],"contact":null,"message":null}
intent: directions (go somewhere, or a bare place when asked where) | change_destination ("nahi, Wakad chalo", "destination badlo") | show_place (see where a place is: "X kahan hai", "X dikhao") | traffic (a named place/road -> destination) | route_info (how far / how long; place -> destination) | open_maps (only open Maps) | search_nearby (a kind of place near me; query in English, e.g. "petrol pump") | call (phone someone) | message (send a text: "customer ko bolo 5 minute mein aa raha hoon") | cancel | repeat | end | greeting | open_app | yes | no | unknown
destination / origin: the place in the speaker's script without endings (ला, कडे, पर्यंत, पासून); drop filler (bhai, jaldi, please, chalo, jana hai, मला, आहे) and position words (saamne, paas) but keep place words ("FC road wale Starbucks" -> "Starbucks FC Road"). origin null for the current location. Order words: customer / drop -> "customer", pickup -> "pickup"; ghar -> "home".
mode: bike/scooty -> two_wheeler; car/cab/auto -> driving; walk/paidal -> walking; bus/metro/train -> transit; else null ("Swargate bus stand" is a place, not a mode).
stops: places on the way in order, max 3 ("via Baner" / "pehle Baner phir Hinjewadi" -> stops ["Baner"], destination "Hinjewadi"; "raste mein petrol pump" -> stop "petrol pump").
avoid: "tolls" (toll mat lena), "highways" (highway avoid).
contact: the person for call/message, in Latin letters, without endings ("रमेश" -> "Ramesh", "राहुलला" -> "Rahul"); "customer" for the order's customer. message: the text to send, in the speaker's words and script.
Several instructions = ONE request: "open maps and show route to X" -> directions X; "maps kholo aur ATM dikhao" -> search_nearby ATM. open_maps only if nothing else is asked."""

ASKED = {
    "request": "The assistant asked: what do you need?",
    "confirm": "The assistant asked a yes/no question. Yes/no words -> intent yes or no; a new place/request -> that request.",
    "who": "The assistant asked: whom? A bare name is the contact.",
    "message": "The assistant asked: what should I write? The whole sentence is the message (intent message).",
    "destination": "The assistant asked: where do you want to go? A bare place name is the destination.",
    "query": "The assistant asked: what should I find nearby? A bare word like 'petrol pump' is the query.",
}


class LlmNlu:
    def __init__(self, groq: GroqClient | None, usage: Usage, caches: Caches, events: Events, enabled: bool,
                 backups: tuple[str, ...] = ()):
        self.groq, self.usage, self.caches, self.events = groq, usage, caches, events
        self.enabled = enabled and groq is not None
        # the main model first, then the backups: each Groq model has its own per-minute limit, so when many
        # riders talk at once the next model answers instead of the rules
        self.models: list[str | None] = [None, *[m for m in backups if m]]
        self.busy_until: dict[str | None, float] = {}  # model -> monotonic time it is free again (after a 429)

    async def __call__(self, text: str, asked: str = "request") -> dict | None:
        """Understanding dict, or None when the model cannot be used (the caller then uses the free rules)."""
        words = normalize(text).split()
        if not self.enabled or not (1 <= len(words) <= 30):
            return None
        key = sha("llm-v11", asked, normalize(text))  # bump the version when the prompt changes
        cached = self.caches.get_llm(key)
        if cached is not None:
            return cached
        if not self.usage.try_consume("groq_llm_calls"):
            return None
        t0 = time.perf_counter()
        data = await self._ask(f"{ASKED.get(asked, ASKED['request'])}\nSentence: {text}")
        if data is None:
            self.events.log("llm", provider="groq", outcome="error", latency_ms=int((time.perf_counter() - t0) * 1000))
            return None
        result = validate(data)
        self.caches.put_llm(key, result)
        self.events.log("llm", provider="groq", intent=result["intent"], outcome="ok",
                        latency_ms=int((time.perf_counter() - t0) * 1000))
        return result

    async def selftest(self) -> dict[str, dict]:
        """One sentence through EACH model (main + backups), not stopping at the first: proves every model answers."""
        out: dict[str, dict] = {}
        if self.groq is not None:
            try:
                live = await self.groq.models()
                out["groq_models_available"] = {"ok": True, "detail": ", ".join(m for m in live if "whisper" not in m)}
            except ProviderError as e:
                out["groq_models_available"] = {"ok": False, "detail": f"{e.reason} {e.message}".strip()}
        for model in self.models:
            main = self.groq.llm_model if self.groq else "main"
            name = f"groq_ai:{model or main}"
            if not self.enabled:
                out[name] = {"ok": False, "detail": "key not set"}
                continue
            if not self.usage.try_consume("groq_llm_calls"):
                out[name] = {"ok": False, "detail": "daily budget used"}
                continue
            t0 = time.perf_counter()
            try:
                data = await self.groq.chat_json(SYSTEM, f"{ASKED['request']}\nSentence: Koramangala chalo", model)  # type: ignore[union-attr]
                out[name] = {"ok": True, "detail": validate(data)["intent"], "ms": int((time.perf_counter() - t0) * 1000)}
            except ProviderError as e:
                out[name] = {"ok": False, "detail": f"{e.reason} {e.status or ''} {e.message}".strip(),
                             "ms": int((time.perf_counter() - t0) * 1000)}
        return out

    async def _ask(self, user: str) -> dict | None:
        """The first model that answers; a rate-limited model is skipped until its wait is over."""
        now = time.monotonic()
        for model in self.models:
            if self.busy_until.get(model, 0) > now:
                continue
            try:
                return await self.groq.chat_json(SYSTEM, user, model)  # type: ignore[union-attr]
            except RateLimited as e:
                self.busy_until[model] = now + min(60.0, e.retry_after or 10.0)
                log.warning("understanding model %s busy for %.0f s", model or "main", self.busy_until[model] - now)
            except ProviderError as e:
                log.warning("understanding model %s failed: %s %s %s", model or "main", e.reason, e.status, e.message)
                if e.status in (400, 404):  # model retired / not on this account: stop trying it for a while
                    self.busy_until[model] = now + 600
        return None


def _place(v) -> str | None:
    if not isinstance(v, str) or not v.strip():
        return None
    n = normalize(v)
    if n in {"customer", "ग्राहक", "कस्टमर", "drop", "drop location", "ड्रॉप"}:
        return "customer"
    if n in {"pickup", "pick up", "pickup location", "पिकअप"}:
        return "pickup"
    if n in {"home", "ghar", "घर"}:
        return "home"
    return rules.extract_place(v)[:80] or None  # strip any filler the model left in


def validate(data: dict) -> dict:
    """Never trust model output blindly: unknown values become null / 'unknown'."""
    intent = str(data.get("intent", "")).strip().lower()
    mode = str(data.get("mode") or "").strip().lower()
    query = data.get("query")
    origin = _place(data.get("origin"))
    dest = _place(data.get("destination"))
    raw_stops = data.get("stops") if isinstance(data.get("stops"), list) else []
    stops = []
    for st in raw_stops:
        v = _place(st)
        if v and v != dest and v not in stops and not rules.is_current_location(v):
            stops.append(v)
    return {
        "intent": intent if intent in INTENTS else "unknown",
        "destination": dest,
        "origin": None if rules.is_current_location(origin) else origin,
        "mode": mode if mode in MODES else None,
        "query": query.strip()[:60] if isinstance(query, str) and query.strip() else None,
        "stops": stops[:3],  # Google Maps on phones supports up to 3 stops
        "avoid": sorted({a for a in (data.get("avoid") or []) if isinstance(a, str) and a in AVOID})
        if isinstance(data.get("avoid"), list) else [],
        "contact": _text(data.get("contact"), 40),
        "message": _text(data.get("message"), 200),
    }


def _text(v, limit: int) -> str | None:
    return v.strip()[:limit] if isinstance(v, str) and v.strip() else None
