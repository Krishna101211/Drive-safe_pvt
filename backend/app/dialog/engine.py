"""One conversation turn: what the rider said -> what DriveSafe does, says and shows. Stateless: context travels along.

The flow follows design/DESIGN_RULES.md and is decided by what the rider says, one step at a time:
  start                                 -> "बताइए, क्या करना है?"
  "mujhe bike se Shivajinagar jaana hai" -> yes/no card "Shivajinagar चलें?" -> "हाँ" -> Maps, turn-by-turn starts
  "customer ke paas le chalo" / "ghar"   -> known places act at once (no card)
  "maps kholo"                          -> Google Maps opens, keeps listening for a place
  "paas mein petrol pump" / "X kahan hai" / "traffic" / "kitna door" -> Maps search / pin / traffic / overview
  "customer ko call karo"               -> card "Ramesh को कॉल करूँ?" -> "हाँ" -> dialer with the number (rider taps Call)
  "customer ko bolo 5 minute mein aa raha hoon" -> card -> "हाँ" -> Telegram with the text typed (rider taps Send)

Understanding: instant controls by rules -> the AI model (understand) -> free rules if the model is unavailable
-> matching by meaning (nlu/semantic.py) if the rules do not know the words either.
Every response carries `ui`: what the website and the app show, so both always match.
"""
from __future__ import annotations

import asyncio
import re
from collections.abc import Awaitable, Callable
from difflib import SequenceMatcher
from typing import TYPE_CHECKING

from ..features import DEMO_CONTACTS
from ..languages import codes
from ..nlu import lexicon as L
from ..nlu import places, rules
from ..nlu.names import clean_message, match_names, sound_key
from ..nlu.settings_cmd import settings_command
from ..nlu.text import normalize
from ..schemas import Action, Card, Contact, Context, Handoff, Pending, TurnRequest, TurnResponse, Ui
from . import actions

if TYPE_CHECKING:
    from ..nlu.semantic import SemanticNlu
from .replies import (AND, CALL_HINT, CARD_WORDS, CRASH_HINT, HANDOFF, SOS_HINT, STATUS, STATUS_APP_HI, STATUS_LANG, TRY_SAYING, UNKNOWN_CALLER, YES_NO_HINT, ago, label,
                      render)

MAX_MISSES = 2  # "didn't understand" twice in a row -> stop asking (design: "Try 1 of 2")
MIN_YES_CONFIDENCE = 0.45  # a "हाँ" heard with less speech-to-text confidence is asked again, never acted on
MAX_EMERGENCY_CONTACTS = 3
_SAFETY_INTENTS = ("sos", "crash_check")
_VEHICLE_MODE = {"bike": "two_wheeler", "car": "driving"}
_ROUTE_INTENTS = ("directions", "change_destination")
_PLACE_INTENTS = ("directions", "change_destination", "show_place", "route_info", "traffic")
_MAPS_ACTIONS = ("directions", "route_preview", "open_maps", "search", "show_place", "traffic")

# understand(text, asked) -> understanding dict (see nlu/llm.py) or None when the model is not available
UnderstandFn = Callable[[str, str], Awaitable[dict | None]]


def _from_meaning(intent: str, text: str) -> dict:
    """The kind of request came from its meaning; the place / person / message come from the words, as always
    (never invented: no place in the sentence = DriveSafe asks for it)."""
    u: dict = {"intent": intent, "destination": None, "origin": None, "mode": rules.detect_mode(text), "query": None}
    if intent in _PLACE_INTENTS:
        u["destination"] = rules.extract_place(text) or None
    elif intent == "search_nearby":
        u["query"] = rules.extract_place(text) or None
    elif intent in ("call", "message"):
        contact, msg = rules.contact_and_message(text)
        u["contact"] = contact or (rules.extract_place(text) or None if intent == "call" else None)
        u["message"] = msg if intent == "message" else None
    return u


def _says_hindi(text: str) -> bool:
    """True when the sentence has a word only Hindi uses (है, मुझे, नहीं, करो...), not just a place or a name."""
    return any(w in rules._HI_ONLY for w in normalize(text).split())


async def run_turn(req: TurnRequest, *, features: dict[str, bool], job: dict,
                   understand: UnderstandFn | None = None, min_confidence: float = MIN_YES_CONFIDENCE,
                   meaning: "SemanticNlu | None" = None) -> TurnResponse:
    return await _Turn(req, features, job, understand, min_confidence, meaning).run()


class _Turn:
    def __init__(self, req: TurnRequest, features: dict[str, bool], job: dict, understand: UnderstandFn | None,
                 min_confidence: float = MIN_YES_CONFIDENCE, meaning: "SemanticNlu | None" = None):
        self.req, self.features, self.job, self.understand = req, features, job, understand
        self.meaning = meaning
        self.spoken = ""  # what the rider said, without "Orion" (their own words for the card)
        self.min_confidence = min_confidence
        self.lang = req.lang
        self.ctx = req.context or Context()
        self.prof = req.profile
        self.intent: dict = {"intent": "unknown"}
        self.by = "rules"
        self.highlight: str | None = None

    # =============== output ===============
    def out(self, text: str, *, pending: Pending | None = None, action: Action | None = None, end: bool = False,
            misses: int = 0, screen: str | None = None, card: Card | None = None, countdown: int | None = None,
            profile_update: dict | None = None) -> TurnResponse:
        if end:
            pending = None
        # no hand-off card for these: nothing to "open again" ("मैप बंद कर दिया" next to "Maps खोलें" was wrong)
        phone_ctl = bool(action and action.type in ("answer_call", "reject_call", "close_maps", "close_app", "open_app"))
        if screen is None:
            screen = "confirm" if pending and pending.ask == "confirm" else ("handoff" if action and not phone_ctl else "listening")
        if card and self.req.lock_lang:
            card = self._one_language(card)
        ui = Ui(screen=screen, highlight=self.highlight, status=self._status(screen, action, misses, pending), card=card,
                handoff=self._handoff(text, action) if action and not phone_ctl else None, countdown=countdown)
        if screen in ("unclear", "gave_up"):
            ui.try_saying = TRY_SAYING.get(self.lang, TRY_SAYING["en"])
            ui.tries = {"used": min(misses or MAX_MISSES, MAX_MISSES), "max": MAX_MISSES}
        return TurnResponse(
            intent=self.intent, reply=text, reply_lang=codes(self.lang)["tts"], action=action,
            context=Context(pending=pending, last_reply=text, misses=misses, lang=self.lang,  # type: ignore[arg-type]
                            navigating=self._navigating(action)),
            session="end" if end else "continue", expect=pending.ask if pending else None,
            understood_by=self.by,  # type: ignore[arg-type]
            ui=ui, profile_update=profile_update,
        )

    def _one_language(self, card: Card) -> Card:
        """The app: the card's hint, buttons and fixed titles in the rider's language only (English = English only)."""
        def w(text: str) -> str:
            return CARD_WORDS.get(text, {}).get(self.lang, text)
        sub = card.subtitle
        if card.title == "गिरने का झटका लगा · Hard fall detected":
            sub = {"en": f"Help in {actions.CRASH_SECONDS} s", "mr": f"{actions.CRASH_SECONDS} सेकंदात मदत बोलावेन",
                   "kn": f"{actions.CRASH_SECONDS} ಸೆಕೆಂಡಲ್ಲಿ ಸಹಾಯ ಕರೆಯುತ್ತೀನಿ"}.get(
                self.lang, f"{actions.CRASH_SECONDS} सेकंड में मदद बुलाऊँगा")
        return card.model_copy(update={"hint": w(card.hint), "yes": w(card.yes), "no": w(card.no), "title": w(card.title),
                                       "subtitle": sub})

    def say(self, key: str, values: dict[str, str] | None = None, **kw) -> TurnResponse:
        return self.out(render(key, self.lang, values), **kw)

    def ask(self, key: str, pending: Pending, values: dict[str, str] | None = None, misses: int = 0) -> TurnResponse:
        return self.say(key, values, pending=pending, misses=misses)

    def _status(self, screen: str, action: Action | None, misses: int, pending: Pending | None = None) -> str:
        # Marathi / English / Kannada riders see their own language; in the app (one language) Hindi riders too
        st = STATUS_LANG.get(self.lang) or (STATUS_APP_HI if self.req.lock_lang else STATUS)
        if screen == "confirm" and pending and pending.intent in _SAFETY_INTENTS:
            return st["sos_armed" if pending.intent == "sos" else "crash_check"]
        if screen == "handoff" and action:
            if action.type == "sos":
                return st["handoff_sos" if action.contacts else "handoff_112"]
            if action.type == "call":
                return st["handoff_calling" if action.auto else "handoff_call"]
            if action.type == "message":
                return st["handoff_sms" if action.auto else "handoff_message"]
            if action.type == "ride":
                return st["handoff_ride"]
            return st["handoff_maps"]
        if screen == "unclear":
            return st["unclear"].format(used=min(misses, MAX_MISSES), max=MAX_MISSES)
        return st.get(screen, st["listening"])

    def _handoff(self, text: str, action: Action) -> Handoff:
        if action.type == "sos":
            prefix, button, hint = HANDOFF["sos" if action.contacts else "sos112"].get(self.lang) or \
                HANDOFF["sos" if action.contacts else "sos112"]["en"]
            names = ", ".join(c.name for c in action.contacts) or action.label
            return Handoff(icon="call", title=text, subtitle=f"{prefix} · {names}", button=button, hint=hint)
        kind = ("calling" if action.auto else "call") if action.type == "call" else \
            ("sms" if action.auto else "telegram") if action.type == "message" else \
            "ride" if action.type == "ride" else "maps"
        prefix, button, hint = HANDOFF[kind].get(self.lang) or HANDOFF[kind]["en"]
        sub = prefix if action.type == "open_maps" else f"{prefix} · {action.label}"
        if action.type == "call" and action.phone:
            sub = f"{prefix} · {action.label} · {pretty_phone(action.phone)}"
        return Handoff(icon={"maps": "maps", "call": "call", "calling": "call", "telegram": "telegram", "sms": "telegram",
                             "ride": "ride"}[kind],
                       title=text, subtitle=sub,
                       button=button, hint=hint)

    # =============== main ===============
    async def run(self) -> TurnResponse:
        if self.req.event == "start":
            self.intent = {"intent": "start"}
            return self.ask("askWhat", Pending(ask="request"))
        if self.req.event == "incoming_call":
            return self.incoming(self.req.caller)
        if self.req.event == "call_info":
            return self.last_call(self.req.call_info)

        safety = bool(self.features.get("sos"))
        if safety and self.req.event == "crash":  # the phone felt a hard fall (its own countdown is already running)
            self.lang = self.kept_lang()
            return self.crash_check()
        if safety and self.req.event == "sos_fired":  # nobody answered: the phone has sent the SOS by itself
            self.lang = self.kept_lang()
            return self.sos_sent(act=False)

        text = self.req.text.strip()
        woke, rest, said = rules.strip_wake_full(text)
        if woke and not rest and self.ctx.pending and said:
            rest = said  # "Orion ok" / "Orion ji" while DriveSafe asks: that is the answer
        if woke and not rest and not self.ctx.pending:  # only "Orion": ask what to do
            self.lang = self.kept_lang()
            self.intent = {"intent": "wake"}
            return self.ask("askWhat", Pending(ask="request"))
        if woke and rest:
            text = rest  # "Orion, ghar chalo": the assistant's name is never part of the request ("Orion Mall" stays)
        self.spoken = text
        self.lang = self.reply_lang(text)
        p = self.ctx.pending
        # Checks before any AI (never while dictating a message, in an SOS / crash check, or while the phone rings):
        free = not (p and (p.ask == "message" or p.intent in _SAFETY_INTENTS or p.intent == "incoming_call"))
        if free and rules.is_negated(text):  # "मम्मी को कॉल मत करना", "मैप बंद मत करो": never do it
            self.intent = {"intent": "cancel"}
            return self.control("cancel")
        if free and rules.is_other_accident(text):  # "किसी का एक्सीडेंट हुआ है सामने": not the rider's own SOS
            return self.accident_ahead()
        if free and not (p and p.ask not in ("request", "confirm")):
            if rules.is_unwell(text):  # "मुझे चक्कर आ रहा है": stop and rest; help is one word away
                self.intent = {"intent": "unwell"}
                return self.say("unwell", end=True)
            if rules.out_of_scope(text):  # music, weather, reminders: say we can't, not "didn't understand"
                self.intent = {"intent": "out_of_scope"}
                return self.ask("cantDoYet", Pending(ask="request"))
        if free and rules.power_off(text):  # "Orion, band ho jao" / "DriveSafe band karo": switch DriveSafe OFF
            self.intent = {"intent": "end"}
            return self.control("end")
        if free and rules.come_back(text):  # "Orion, wapas aao" / "DriveSafe kholo": DriveSafe to the front
            self.intent = {"intent": "come_back"}
            act = Action(type="close_app", label="DriveSafe", web_url="", android_uri="", auto=True)
            return self.say("backHere", action=act, end=True)
        if free:  # "maps band karo" / "exit navigation" / "मैप बंद करो": close that feature
            target = rules.close_target(text, bool(self.ctx.navigating))
            if target:
                return self.close_feature(target)
        ctl = rules.control(text)  # stop / cancel / repeat never wait for the model
        if ctl:
            self.intent = {"intent": ctl}
            if ctl == "cancel" and p and p.intent in _SAFETY_INTENTS:  # "ruko" = I am fine / don't call anyone
                self.intent = {"intent": "sos_cancel" if p.intent == "sos" else "crash_ok"}
                return self.say("sosCancelled" if p.intent == "sos" else "crashOk", end=True)
            return self.control(ctl)

        if not (p and (p.ask == "message" or p.intent in _SAFETY_INTENTS)):  # never while dictating or in an SOS
            cmd = settings_command(text)
            if cmd:
                return self.change_setting(cmd)

        if self.req.platform == "android" and not (p and p.ask == "message") and rules.last_call_request(text):
            # "who called me?": the phone reads its own call log, then sends event "call_info" (one call, no log)
            self.intent = {"intent": "last_call"}
            act = Action(type="read_calls", label="calls", web_url="", android_uri="", auto=True)
            return self.out("", action=act, screen="listening")

        if safety and not (p and p.ask == "message"):  # safety is never left to the AI model, and never waits
            ec = rules.emergency_contact_request(text)
            if ec:
                self.intent = {"intent": "emergency_contact", **ec}
                return self.emergency_contact(ec["contact"])
            if rules.is_sos(text):  # said again while the countdown runs, or after a fall: send it now
                return self.sos(now=bool(p and p.intent in _SAFETY_INTENTS))
            if p and p.intent == "emergency_contact" and p.ask == "who":  # the answer to "whom?"
                self.intent = {"intent": "emergency_contact", "contact": text}
                return self.emergency_contact(rules.extract_place(text) or text)

        if p and p.ask == "confirm" and p.intent in _SAFETY_INTENTS:
            return await self.on_safety_confirm(p, text)
        if p and p.ask == "confirm":
            return await self.on_confirm(p, text)
        if p and p.ask == "pick":
            picked = self.pick(p, text)
            if picked:
                return picked

        ride = rules.ride_request(text) if self.features.get("rides") else None
        if ride:
            self.intent = {"intent": "ride", **ride}
            return self.ride(ride)

        u = await self.understand_text(text, p.ask if p else "request")
        if u["intent"] in ("cancel", "repeat", "end"):
            return self.control(u["intent"])
        return self.decide(self.merge(u, text))

    def kept_lang(self) -> str:
        """The conversation's language for events (a call, a fall): the locked one in the app, else the last reply's."""
        return self.req.lang if self.req.lock_lang else (self.ctx.lang or self.req.lang)

    def change_setting(self, cmd: dict) -> TurnResponse:
        """A setting changed by voice. The app saves it (profile_update.settings); the answer comes in the new language."""
        self.intent = {"intent": "settings", **cmd}
        if "lang" in cmd:
            self.lang = cmd["lang"]
            key = "setLang"
        elif "vehicle" in cmd:
            key = "setBike" if cmd["vehicle"] == "bike" else "setCar"
        elif "theme" in cmd:
            key = "setDark" if cmd["theme"] == "dark" else "setLight"
        else:
            key = "setWisprOn" if cmd.get("wispr") else "setWisprOff"
        return self.say(key, end=True, profile_update={"settings": cmd})

    def reply_lang(self, text: str) -> str:
        """Answer in the language the rider spoke: English -> English, Marathi -> Marathi, Hindi -> Hindi (or Hinglish).
        Short answers ('ok', 'हाँ') and bare place names keep the conversation's language."""
        if self.req.lock_lang:
            # the app's language lock: hear and answer only in the language picked after ON (a spoken command
            # changes it, see change_setting). Mixed English words still work; the reply language never flips.
            return self.req.lang
        if self.ctx.pending and self.ctx.pending.ask == "message":
            return self.kept_lang()  # a dictated message never changes the reply language
        words = rules.detect_lang(text)
        if words == "kn" or self.req.spoken_lang == "kn":  # Kannada has its own script: never mistaken
            return "kn"
        if words == "mr":  # Marathi words win: speech engines often label Marathi audio as Hindi (same script)
            return "mr"
        spoken = self.req.spoken_lang or words
        if spoken == "en":
            return "en"
        if spoken == "mr":
            return "mr"
        marathi_rider = "mr" in (self.req.lang, self.ctx.lang)
        if spoken == "hi":
            if words == "hi" and _says_hindi(text):
                return self.req.lang if self.req.lang in ("hi", "hinglish") else "hi"
            if marathi_rider:  # "शिवाजीनगर" / "हो": nothing Hindi about it, keep the rider's Marathi
                return "mr"
            return self.req.lang if self.req.lang in ("hi", "hinglish") else "hi"
        return self.kept_lang()

    async def understand_text(self, text: str, asked: str) -> dict:
        u = await self.understand(text, asked) if self.understand else None
        if u is not None and u["intent"] != "unknown":
            self.by = "llm"
        else:  # model unavailable, or it did not understand: the free rules get a look (no extra API call)
            r = rules.understand(text, asked)
            if r["intent"] == "unknown" and self.meaning is not None and asked in ("request", "confirm"):
                m = await asyncio.to_thread(self.meaning.classify, text)  # third look: by meaning
                if m:
                    r = _from_meaning(m[0], text)
                    self.by = "meaning"
            if u is None or r["intent"] != "unknown":
                u = r
        u = {"stops": [], "avoid": [], "contact": None, "message": None, **u}
        self.intent = u
        return u

    def open_app(self, app: str) -> TurnResponse:
        """'Orion, WhatsApp kholo': the phone opens it at once (opening an app changes nothing, so no yes / no card);
        not installed -> its Play Store page."""
        info = L.APPS[app]
        self.intent = {"intent": "open_app", "app": app}
        self.highlight = info["label"]
        store = f"https://play.google.com/store/apps/details?id={info['pkg']}"
        act = Action(type="open_app", label=info["label"], web_url=store, android_uri="", fallback_url=store,
                     app_package=info["pkg"], auto=True)
        return self.say("appOpening", {"app": info["label"]}, action=act, end=True)

    def accident_ahead(self) -> TurnResponse:
        """Someone else's accident: open the 112 dial screen for the rider to tap. Never dials by itself, never the
        rider's own SOS (that would alarm their family)."""
        self.intent = {"intent": "accident_ahead"}
        self.lang = self.kept_lang()
        act = Action(type="call", label="112", web_url="tel:112", android_uri="tel:112", phone="112", auto=False)
        return self.say("accidentAhead", action=act, end=True)

    def close_feature(self, target: str) -> TurnResponse:
        """Close Maps (ends the navigation) or the app DriveSafe opened, and come back to DriveSafe."""
        self.intent = {"intent": "close_maps" if target == "maps" else "close_app"}
        self.ctx = self.ctx.model_copy(update={"navigating": None})  # no route any more: the next place asks "चलें?"
        act = Action(type="close_maps" if target == "maps" else "close_app", label="Maps" if target == "maps" else "app",
                     web_url="", android_uri="", auto=True)
        key = "appClosed" if target != "maps" else ("mapsBack" if self.req.maps_helper is False else "mapsClosed")
        return self.say(key, action=act, end=True)

    def control(self, ctl: str) -> TurnResponse:
        if ctl == "end":
            return self.say("ending", end=True)
        if ctl == "cancel":
            return self.say("cancelled", end=True)
        if self.ctx.last_reply:  # repeat: same words, same open question
            return self.out(self.ctx.last_reply, pending=self.ctx.pending, misses=self.ctx.misses)
        return self.say("nothingToRepeat", pending=self.ctx.pending)

    def merge(self, u: dict, text: str) -> dict:
        """Combine this answer with what the rider said before ('bike se' earlier + 'Hinjewadi' now)."""
        p = self.ctx.pending
        if not p or not p.intent:
            return u
        u = dict(u)
        if p.intent in _PLACE_INTENTS and u["intent"] in ("directions", "unknown") and u.get("destination"):
            u["intent"] = p.intent
            u["mode"] = u.get("mode") or p.mode
            u["origin"] = u.get("origin") or p.origin
            u["stops"] = (p.stops or []) + [st for st in u.get("stops") or [] if st not in (p.stops or [])]
            u["avoid"] = sorted(set(u.get("avoid") or []) | set(p.avoid or []))
        elif p.intent == "search_nearby" and u["intent"] in ("search_nearby", "directions", "unknown") and (u["query"] or u["destination"]):
            u["intent"], u["query"] = "search_nearby", u["query"] or u["destination"]
        elif p.intent in ("call", "message") and p.ask == "who" and u["intent"] in ("call", "message", "unknown", "directions"):
            u["intent"] = p.intent  # "Ramesh" answers "whom?"
            u["contact"] = u.get("contact") or u.get("destination") or rules.extract_place(text) or None
            u["message"] = u.get("message") or p.message
        elif p.intent == "message" and p.ask == "message" and u["intent"] not in ("call",):
            u["intent"] = "message"  # the whole sentence answers "what should I write?"
            u["message"] = u.get("message") or text
            u["contact"] = p.contact.name if p.contact else u.get("contact")
            self._known_contact = p.contact
        elif p.intent in _ROUTE_INTENTS and u["intent"] == "directions":
            u["mode"] = u.get("mode") or p.mode
        return u

    def decide(self, u: dict) -> TurnResponse:
        u = combine_instructions(u)
        intent = u["intent"]
        if self.ctx.navigating and intent in ("search_nearby", "directions") and rules.on_the_way(self.spoken):
            stop = u.get("query") or next(iter(u.get("stops") or []), None)
            if stop and not (intent == "directions" and u.get("destination")):  # "रास्ते में पेट्रोल पंप": same route, one stop
                return self.route({**u, "intent": "directions", "destination": self.ctx.navigating, "stops": [stop],
                                   "query": None}, changed=True)
        if intent in _ROUTE_INTENTS:
            return self.route(u, changed=intent == "change_destination")
        if intent == "open_maps":  # open Maps, then keep listening: the rider can say a place next
            return self.say("mapsOpened", action=actions.open_maps(), pending=Pending(ask="destination", intent="directions"))
        spot = u.get("destination") or u.get("query")  # the AI puts "hospital" in either field
        if intent == "show_place" and spot and (rules.mentions_nearby(self.spoken) or places.kind_of(spot)):
            # "जवळ दवाखाना कुठे आहे", "ಹತ್ತಿರದ ಆಸ್ಪತ್ರೆ ಎಲ್ಲಿದೆ", "हॉस्पिटल कहाँ है": the nearest one, not one place by that name
            intent, u = "search_nearby", {**u, "intent": "search_nearby", "query": spot, "destination": None}
            self.intent = {**self.intent, "intent": "search_nearby", "query": u["query"], "destination": None}
        if intent == "search_nearby":
            if not u["query"]:
                return self.ask("askQuery", Pending(ask="query", intent="search_nearby"))
            name = places.spoken_kind(u["query"], self.spoken or u["query"], self.lang)  # "अस्पताल", never "hospital"
            self.highlight = name
            return self.say("searching", {"query": name},
                            action=actions.search_nearby(places.maps_query(u["query"], self.prof.city), name), end=True)
        if intent == "show_place":
            return self.show_place(u)
        if intent == "traffic":
            return self.traffic(u)
        if intent == "route_info":
            return self.route_info(u)
        if intent == "call":
            return self.call(u) if self.features.get("call") else self.ask("onlyMaps", Pending(ask="destination", intent="directions"))
        if intent == "message":
            return self.message(u) if self.features.get("telegram") else self.ask("onlyMaps", Pending(ask="destination", intent="directions"))
        if intent == "open_app":
            app = u.get("app") or rules.find_app(self.spoken)
            if app:
                return self.open_app(app)
            return self.ask("notYet" if self.features.get("call") else "onlyMaps", Pending(ask="request"))
        if intent in ("greeting", "yes"):
            return self.ask(self.question_key(), self.ctx.pending or Pending(ask="request"))
        if intent == "no":
            return self.say("cancelled", end=True)
        return self.miss()

    def question_key(self) -> str:
        p = self.ctx.pending
        if p and p.intent == "show_place":
            return "askPlace"
        if p and p.ask == "who":
            return "askWhoCall" if p.intent == "call" else "askWhoMsg"
        return {"request": "askWhat", "destination": "askDest", "query": "askQuery", "message": "askMessage"}.get(
            p.ask if p else "request", "askWhat")

    def miss(self, pending: Pending | None = None) -> TurnResponse:
        misses = self.ctx.misses + 1
        self.by = "none"
        if misses >= MAX_MISSES:
            return self.say("gaveUp", end=True, screen="gave_up", misses=misses)
        # in traffic "didn't understand" teaches nothing: tell the rider what will help
        key = "unclearNoisy" if self.req.noise != "quiet" else "unclear"
        return self.say(key, pending=pending or self.ctx.pending, misses=misses, screen="unclear")

    # =============== yes / no ===============
    async def on_confirm(self, p: Pending, text: str) -> TurnResponse:
        yn = rules.parse_yes_no(text)  # free and instant: yes/no never needs the model
        if p.intent == "incoming_call":  # the phone rings: "हॅलो" / "उठाओ" pick up, "काटो" / "बाद में" decline
            yn = rules.incoming_answer(text) or yn
        correction = rules.extract_place(rules.strip_yes_no(text)) if p.intent in _ROUTE_INTENTS else ""
        if p.intent in _ROUTE_INTENTS and correction and normalize(correction) == normalize(p.destination or ""):
            yn = "yes"  # repeating the place = yes
        if yn is None:
            u = await self.understand_text(text, "confirm")
            if u["intent"] in ("yes", "no"):
                yn = u["intent"]
            elif u["intent"] not in ("unknown", "greeting") and p.intent != "incoming_call":
                return self.decide(u)  # the rider asked for something else instead
            # (while the phone rings, anything else is never a new request: the call is asked about again)
            else:
                misses = self.ctx.misses + 1
                if misses >= MAX_MISSES:
                    return self.say("gaveUp", end=True, screen="gave_up", misses=misses)
                return self.out(self.ctx.last_reply or render("askWhat", self.lang), pending=p, misses=misses,
                                card=self._card_for(p))
        self.intent = {"intent": yn}
        conf = self.req.stt_confidence
        if yn == "yes" and conf is not None and 0 < conf < self.min_confidence:
            # Safety: noise can sound like "हाँ". Never call / send / book on an unsure hearing: ask the same question.
            self.intent = {"intent": "yes", "low_confidence": True}
            misses = self.ctx.misses + 1
            if misses >= MAX_MISSES:
                return self.say("gaveUp", end=True, screen="gave_up", misses=misses)
            return self.out(self.ctx.last_reply or render("askWhat", self.lang), pending=p, misses=misses,
                            card=self._card_for(p))
        if yn == "yes":
            return self.execute(p)
        if p.intent == "incoming_call":
            return self.answer_incoming(p.contact) if yn == "yes" else self.decline_incoming(p.contact)
        if p.intent in ("call", "message") and yn == "no":
            # "नहीं, आदित्य को call करो": a correction in the same breath -> do that instead of just cancelling
            rest = rules.strip_yes_no(text)
            if rest and len(normalize(rest).split()) >= 2:
                u = await self.understand_text(rest, "request")
                if u["intent"] in ("call", "message", "ride", "directions", "search_nearby"):
                    return self.decide(self.merge(u, rest))
        if p.intent in _ROUTE_INTENTS:
            if correction and normalize(correction) != normalize(p.destination or ""):  # "nahi, Koregaon Park"
                return self.route({"destination": correction, "mode": p.mode, "origin": p.origin, "stops": [],
                                   "avoid": p.avoid}, changed=True)
            return self.ask("askDest", Pending(ask="destination", intent="directions", mode=p.mode))
        return self.say("cancelled", end=True)

    def execute(self, p: Pending) -> TurnResponse:
        if p.intent in _ROUTE_INTENTS:
            return self.route({"destination": p.destination, "origin": p.origin, "mode": p.mode, "stops": p.stops,
                               "avoid": p.avoid}, changed=p.intent == "change_destination", confirmed=True)
        if p.intent == "call" and p.contact:
            return self.call_now(p.contact)
        if p.intent == "message" and p.contact and p.message:
            return self.message_now(p.contact, p.message)
        if p.intent == "ride":
            return self.ride_now(p.app or "uber", p.destination, p.origin)
        if p.intent == "incoming_call":
            return self.answer_incoming(p.contact)
        if p.intent == "emergency_contact" and p.contact:
            return self.emergency_save(p.contact)
        return self.miss()

    def _card_for(self, p: Pending) -> Card | None:
        if p.intent in _ROUTE_INTENTS and p.destination:
            place, said, _ = self.resolve(p.destination)
            return self._route_card(said, p.mode or "two_wheeler", self.ctx.last_reply or "")
        if p.intent in ("call", "incoming_call", "emergency_contact") and p.contact:
            return Card(icon="call", title=p.contact.name or pretty_phone(p.contact.phone), subtitle=pretty_phone(p.contact.phone),
                        question=self.ctx.last_reply or "", hint=YES_NO_HINT)
        if p.intent == "message" and p.contact:
            return Card(icon="telegram", title=p.contact.name, subtitle=f"“{p.message}”", question=self.ctx.last_reply or "",
                        hint=YES_NO_HINT)
        if p.intent == "ride" and p.destination:
            return Card(icon="ride", title=p.origin or p.destination, subtitle=actions.RIDE_APPS[p.app or "uber"][0],
                        question=self.ctx.last_reply or "", hint=YES_NO_HINT)
        return None

    def _navigating(self, action: Action | None) -> str | None:
        """Remember the place Maps is guiding to (a new route replaces it); kept across turns until DriveSafe stops."""
        if action and action.type == "directions":
            return (action.label or "")[:120] or "route"
        return self.ctx.navigating

    def _route_card(self, said: str, mode: str, question: str) -> Card:
        sub = " · ".join(x for x in (self.prof.city, label(mode, self.lang)) if x)
        return Card(icon="maps", title=said, subtitle=sub, question=question, hint=YES_NO_HINT)

    # =============== routes (also: change the destination mid-ride) ===============
    def _mode(self, u: dict) -> str:
        return u.get("mode") or _VEHICLE_MODE.get(self.prof.vehicle, "two_wheeler")

    def _ask_place(self, key: str, u: dict, intent: str) -> TurnResponse:
        return self.ask(key, Pending(ask="destination", intent=intent, origin=u.get("origin"), mode=u.get("mode"),
                                     stops=list(u.get("stops") or [])[:3], avoid=list(u.get("avoid") or [])))

    def route(self, u: dict, changed: bool = False, confirmed: bool = False) -> TurnResponse:
        mode = self._mode(u)
        origin = u.get("origin")
        dest = u.get("destination")
        stops = list(u.get("stops") or [])[:3]
        avoid = list(u.get("avoid") or [])
        intent = "change_destination" if changed else "directions"
        if not dest:  # ask only for what is missing, remember the rest
            return self._ask_place("askNewDest" if changed else "askDest", {**u, "mode": mode}, intent)
        place, said, kind = self.resolve(dest)
        if place is None:  # e.g. "ghar" without a saved home
            return self._ask_place(said, {**u, "mode": mode}, intent)
        origin_q = None if rules.is_current_location(origin) else actions.with_city(origin, self.prof.city)
        resolved = [self.resolve(st) for st in stops]
        stop_q = [q for q, _, _ in resolved if q]
        stop_said = [lbl for q, lbl, _ in resolved if q]
        spoken = kind == "spoken" or any(k == "spoken" for _, _, k in resolved)
        self.highlight = said

        # Maps is already guiding the rider and they name a new place ("Orion, Wakad chalo instead"): they have decided,
        # so the route changes at once (no yes / no card while riding). The first route still asks "चलें?".
        if self.ctx.navigating and not confirmed:
            changed, confirmed, intent = True, True, "change_destination"
        if spoken and not confirmed:  # design rule 6: never act without a हाँ for a spoken place
            if changed:
                key, values = "confirmChange", {"place": said}
            elif stop_q:
                key, values = "confirmRouteVia", {"stops": ", ".join(stop_said), "place": said}
            elif origin_q:
                key, values = "confirmRouteFrom", {"origin": origin or "", "place": said}
            else:
                key, values = "confirmRoute", {"place": said}
            question = render(key, self.lang, values)
            pending = Pending(ask="confirm", intent=intent, destination=dest, origin=origin, mode=mode, stops=stops,
                              avoid=avoid)
            return self.out(question, pending=pending, card=self._route_card(said, mode, question))

        action = actions.directions(place, said, mode, origin_q, stop_q, avoid)
        if avoid:  # only the Android Maps intent can avoid; the website must say so honestly
            avoid_said = AND[self.lang].join(label(a, self.lang) for a in avoid)
            key = "routeAvoid" if self.req.platform == "android" and action.android_uri.startswith("google.navigation") \
                else "routeAvoidWeb"
            return self.say(key, {"avoid": avoid_said, "place": said}, action=action, end=True)
        if changed:
            return self.say("routeChanged", {"place": said}, action=action, end=True)
        if stop_q:
            return self.say("routeVia", {"stops": ", ".join(stop_said), "place": said}, action=action, end=True)
        if origin_q:
            return self.say("routeFrom", {"origin": origin or "", "place": said}, action=action, end=True)
        return self.say("routeStart", {"place": said}, action=action, end=True)

    # =============== show a place / traffic / how far (no navigation, no card needed) ===============
    def show_place(self, u: dict) -> TurnResponse:
        u = {**u, "destination": u.get("destination") or u.get("query")}  # the AI sometimes puts the place in query
        if not u.get("destination"):
            return self._ask_place("askPlace", u, "show_place")
        place, said, _ = self.resolve(u["destination"])
        if place is None:
            return self._ask_place(said, u, "show_place")
        self.highlight = said
        return self.say("showPlace", {"place": said}, action=actions.show_place(place, said), end=True)

    def traffic(self, u: dict) -> TurnResponse:
        if not u.get("destination"):  # "aage traffic kaisa hai": live traffic around the rider
            return self.say("trafficHere", action=actions.traffic_map(), end=True)
        place, said, _ = self.resolve(u["destination"])
        if place is None:
            return self._ask_place(said, u, "traffic")
        self.highlight = said  # route overview: Google Maps colours the route by live traffic
        return self.say("trafficTo", {"place": said},
                        action=actions.directions(place, said, self._mode(u), navigate=False), end=True)

    def route_info(self, u: dict) -> TurnResponse:
        if not u.get("destination"):
            return self._ask_place("askDest", u, "route_info")
        place, said, _ = self.resolve(u["destination"])
        if place is None:
            return self._ask_place(said, u, "route_info")
        self.highlight = said  # free and easy to show: Maps' route overview displays distance and time
        return self.say("routeInfo", {"place": said},
                        action=actions.directions(place, said, self._mode(u), navigate=False), end=True)

    def _riders_words(self, said: str) -> str:
        """The card shows the place as the rider said it ("कोरामंगला", "Silk Board"), not the AI's own spelling
        ("कौरमंगला", "silk board"), when both sound the same. Maps still gets the AI's form via resolve()."""
        mine = rules.extract_place(self.spoken) if self.spoken else ""
        at = self.req.text.lower().find(mine.lower()) if mine else -1
        if at >= 0:  # the "Orion" step lower-cases the text: take the rider's own capitals ("Silk Board")
            mine = self.req.text[at:at + len(mine)]
        if not mine or mine == said:
            return said
        a, b = "".join(sound_key(w) for w in normalize(mine).split()), "".join(sound_key(w) for w in normalize(said).split())
        return mine if a and b and SequenceMatcher(None, a, b).ratio() >= 0.75 else said

    def resolve(self, dest: str) -> tuple[str | None, str, str]:
        """(what Maps should search, how we say it, kind). kind: spoken | customer | pickup | home | saved.
        When it cannot be resolved: (None, reply_key, kind)."""
        n = normalize(dest)
        if n == "pickup" or (rules.mentions_pickup(dest) and len(n.split()) <= 2):
            if not self.job.get("pickup_address"):
                return None, "noAddress", "pickup"
            return self.job["pickup_address"], label("pickup", self.lang), "pickup"
        if n == "customer" or rules.mentions_customer(dest):
            if not self.job.get("address"):
                return None, "noAddress", "customer"
            return self.job["address"], label("customer", self.lang), "customer"
        if n == "home" or rules.is_home(dest):
            if not self.prof.home:
                return None, "noHome", "home"
            return self.prof.home, label("home", self.lang), "home"
        for saved in self.prof.places:
            if normalize(saved.name) == n:
                return saved.address, saved.name, "saved"
        # Maps gets kinds in English and known places in Latin letters ("कोरमंगला" -> "Koramangala"); we say it as heard
        said = self._riders_words(dest) if self.by == "llm" else dest
        return actions.with_city(places.maps_query(dest, self.prof.city), self.prof.city), said, "spoken"

    # =============== v2: calls ===============
    def contacts(self) -> list[Contact]:
        return list(self.prof.contacts) or [Contact(**c) for c in DEMO_CONTACTS]

    def find_contacts(self, name: str) -> list[Contact]:
        n = normalize(name)
        if not n:
            return []
        if n == "customer" or rules.mentions_customer(name):
            phone = self.job.get("customer_phone")
            return [Contact(name=self.job.get("customer_name") or "Customer", phone=phone)] if phone else []
        # by sound, not spelling: "राहुल" finds "Rahul Sharma", "Shrayas" finds "Shreyas" (nlu/names.py)
        contacts = self.contacts()
        return [contacts[i] for i in match_names(name, [[c.name, *c.aliases] for c in contacts])]

    def _contact_step(self, intent: str, name: str | None, message: str | None = None) -> TurnResponse | Contact:
        """Who? -> 0 found / several (which one?) / exactly one (returned)."""
        ask_key = {"call": "askWhoCall", "emergency_contact": "askWhoEmergency"}.get(intent, "askWhoMsg")
        if not name:
            return self.ask(ask_key, Pending(ask="who", intent=intent, message=message))  # type: ignore[arg-type]
        self.highlight = name
        found = self.find_contacts(name)
        if not found:
            if normalize(name) == "customer" or rules.mentions_customer(name):
                return self.say("noPhone", end=True)
            return self.ask("notFound", Pending(ask="who", intent=intent, message=message),  # type: ignore[arg-type]
                            {"name": name}, misses=self.ctx.misses + 1)
        if len(found) > 1:
            names = AND[self.lang].join(last_name(c) for c in found[:3])
            return self.ask("askWhich", Pending(ask="pick", intent=intent, options=found[:3], message=message),  # type: ignore[arg-type]
                            {"names": names})
        return found[0]

    def pick(self, p: Pending, text: str) -> TurnResponse | None:
        """Answer to 'कौन से: Kumar या Patil?'. None = not a pick, understand it normally."""
        words = rules.extract_place(text) or text
        hits = [p.options[i] for i in match_names(words, [[c.name, *c.aliases] for c in p.options])]
        if len(hits) != 1:
            return None
        self.intent = {"intent": p.intent, "contact": hits[0].name}
        return self._confirm_contact(p.intent or "call", hits[0], p.message)

    def _confirm_contact(self, intent: str, c: Contact, message: str | None) -> TurnResponse:
        self.highlight = c.name
        if intent == "emergency_contact":
            saved = list(self.prof.emergency_contacts)
            if any(digits(e.phone) == digits(c.phone) for e in saved):
                return self.say("emergencyAlready", {"name": c.name}, end=True)
            if len(saved) >= MAX_EMERGENCY_CONTACTS:
                return self.say("emergencyFull", end=True)
            q = render("confirmEmergency", self.lang, {"name": c.name})
            return self.out(q, pending=Pending(ask="confirm", intent="emergency_contact", contact=c),
                            card=Card(icon="call", title=c.name, subtitle=pretty_phone(c.phone), question=q, hint=YES_NO_HINT))
        if intent == "call":
            q = render("confirmCall", self.lang, {"name": c.name})
            return self.out(q, pending=Pending(ask="confirm", intent="call", contact=c),
                            card=Card(icon="call", title=c.name, subtitle=pretty_phone(c.phone), question=q, hint=YES_NO_HINT))
        if not message:
            return self.ask("askMessage", Pending(ask="message", intent="message", contact=c))
        q = render("confirmMessage", self.lang, {"name": c.name, "message": message})
        return self.out(q, pending=Pending(ask="confirm", intent="message", contact=c, message=message),
                        card=Card(icon="telegram", title=c.name, subtitle=f"“{message}”", question=q, hint=YES_NO_HINT))

    def call(self, u: dict) -> TurnResponse:
        digits = re.sub(r"\D", "", u.get("contact") or "")
        if re.fullmatch(r"(91)?[6-9]\d{9}", digits):  # "9876543210 पर कॉल करो": that number (still asks हाँ first)
            phone = "+91" + digits[-10:]
            return self._confirm_contact("call", Contact(name=pretty_phone(phone), phone=phone), None)
        step = self._contact_step("call", u.get("contact"))
        return step if isinstance(step, TurnResponse) else self._confirm_contact("call", step, None)

    # =============== incoming call (Android): ask, then answer or decline with an SMS ===============
    def incoming(self, caller: Contact | None) -> TurnResponse:
        """The phone rings. Unknown numbers are named as such (a cue against scam calls). Nothing happens without
        a clear हाँ / ना; if the rider says nothing, the phone just keeps ringing as usual."""
        c = caller or Contact(name="", phone="")
        self.intent = {"intent": "incoming_call", "contact": c.name or None}
        self.lang = self.kept_lang()
        q = render("incomingCall", self.lang, {"name": c.name}) if c.name else render("incomingUnknown", self.lang)
        if c.name:
            self.highlight = c.name
        return self.out(q, pending=Pending(ask="confirm", intent="incoming_call", contact=c),
                        card=Card(icon="call", title=c.name or pretty_phone(c.phone) or "?", subtitle=pretty_phone(c.phone),
                                  question=q, hint=CALL_HINT, yes="उठाओ", no="काटो"))

    def answer_incoming(self, c: Contact | None) -> TurnResponse:
        name = c.name if c else ""
        act = Action(type="answer_call", label=name or "call", web_url="", android_uri="", phone=c.phone if c else None, auto=True)
        return self.say("answeringCall", action=act, end=True)

    def decline_incoming(self, c: Contact | None) -> TurnResponse:
        phone = c.phone if c and c.phone else None
        sms = render("callbackSms", self.lang) if phone else None
        act = Action(type="reject_call", label=(c.name if c else "") or "call", web_url="", android_uri="",
                     phone=phone, message=sms, auto=True)
        return self.say("callDeclined" if phone else "callDeclinedNoSms", action=act, end=True)

    # =============== "who called me?" ===============
    def last_call(self, info) -> TurnResponse:
        self.lang = self.kept_lang()
        if info is None:
            return self.say("noRecentCalls", end=True)
        name = info.name or UNKNOWN_CALLER.get(self.lang, UNKNOWN_CALLER["en"])
        key = "lastMissedCall" if info.kind == "missed" else "lastIncomingCall"
        q = render(key, self.lang, {"name": name, "ago": ago(info.minutes_ago, self.lang)})
        self.intent = {"intent": "last_call", "contact": info.name or None}
        if not info.phone:  # a private number: nothing to call back, so no question
            return self.out(q[: max(q.rfind("।"), q.rfind("."), 0) + 1] or q, end=True)
        c = Contact(name=info.name or pretty_phone(info.phone), phone=info.phone)
        if info.name:
            self.highlight = info.name
        return self.out(q, pending=Pending(ask="confirm", intent="call", contact=c),
                        card=Card(icon="call", title=c.name, subtitle=pretty_phone(c.phone), question=q, hint=YES_NO_HINT))

    def call_now(self, c: Contact) -> TurnResponse:
        """After हाँ. Android: the app places the call itself. Website: the dialer opens with the number."""
        self.highlight = c.name
        if self.req.platform == "android":
            return self.say("callingNow", {"name": c.name}, action=actions.call(c.phone, c.name, auto=True), end=True)
        return self.say("callOpening", action=actions.call(c.phone, c.name), end=True)

    # =============== safety: SOS, crash check, emergency contacts ===============
    def emergency_contact(self, name: str | None) -> TurnResponse:
        """'Mummy ko emergency contact banao' -> who? / which one? / yes-no card -> saved on the phone."""
        step = self._contact_step("emergency_contact", name)
        return step if isinstance(step, TurnResponse) else self._confirm_contact("emergency_contact", step, None)

    def emergency_save(self, c: Contact) -> TurnResponse:
        self.highlight = c.name
        saved = [e for e in self.prof.emergency_contacts if digits(e.phone) != digits(c.phone)] + [c]
        update = {"emergency_contacts": [e.model_dump() for e in saved[:MAX_EMERGENCY_CONTACTS]]}
        return self.say("emergencySaved", {"name": c.name}, end=True, profile_update=update)

    def crash_check(self) -> TurnResponse:
        """The phone felt a hard fall and started its own countdown. Silence = the phone sends the SOS by itself."""
        self.intent = {"intent": "crash_check"}
        q = render("crashCheck", self.lang)
        return self.out(q, pending=Pending(ask="confirm", intent="crash_check"), countdown=actions.CRASH_SECONDS,
                        card=Card(icon="call", title="गिरने का झटका लगा · Hard fall detected",
                                  subtitle=f"{actions.CRASH_SECONDS} सेकंड में मदद बुलाऊँगा · Help in {actions.CRASH_SECONDS} s",
                                  question=q, hint=CRASH_HINT, yes="ठीक हूँ", no="मदद"))

    def sos(self, now: bool) -> TurnResponse:
        """'emergency' / 'bachao'. First time: the phone waits a few seconds (ना stops it). now=True: no waiting."""
        self.intent = {"intent": "sos"}
        ec = list(self.prof.emergency_contacts)[:MAX_EMERGENCY_CONTACTS]
        if self.req.platform != "android":  # a website can't text or call: one yes/no card, then the dialer opens
            c = ec[0] if ec else Contact(name=actions.EMERGENCY_NUMBER, phone=actions.EMERGENCY_NUMBER)
            q = render("sosWebCall", self.lang, {"name": c.name})
            return self.out(q, pending=Pending(ask="confirm", intent="call", contact=c),
                            card=Card(icon="call", title=c.name, subtitle=pretty_phone(c.phone), question=q, hint=YES_NO_HINT))
        if not ec:
            return self.say("sosNoContacts", action=actions.sos([]), end=True)
        if now:
            return self.sos_sent(act=True)
        names = AND[self.lang].join(c.name for c in ec)
        q = render("sosArmed", self.lang, {"names": names})
        return self.out(q, pending=Pending(ask="confirm", intent="sos"), action=actions.sos(ec, actions.SOS_SECONDS),
                        countdown=actions.SOS_SECONDS,
                        card=Card(icon="call", title="Emergency SOS", subtitle=names, question=q, hint=SOS_HINT))

    def sos_sent(self, act: bool) -> TurnResponse:
        """act=True: tell the phone to send it now. act=False: the phone already did (its countdown ran out)."""
        self.intent = {"intent": "sos"}
        ec = list(self.prof.emergency_contacts)[:MAX_EMERGENCY_CONTACTS]
        if not ec:
            return self.say("sosNoContacts", action=actions.sos([]) if act else None, end=True)
        if len(ec) > 1 and self.req.platform == "android":  # the phone calls the next one when nobody picks up
            return self.say("sosSentNext", {"name": ec[0].name, "next": ec[1].name},
                            action=actions.sos(ec) if act else None, end=True)
        return self.say("sosSent", {"name": ec[0].name}, action=actions.sos(ec) if act else None, end=True)

    async def on_safety_confirm(self, p: Pending, text: str) -> TurnResponse:
        """Answers while a countdown runs. crash check: 'ठीक हूँ' stops it, 'नहीं' sends now.
        spoken SOS: 'ना' stops it, 'हाँ' sends now. Anything unclear: ask again, the phone keeps counting."""
        if p.intent == "crash_check":
            ans = rules.parse_okay(text)
        else:
            ans = {"yes": "help", "no": "ok", None: None}[rules.parse_yes_no(text)]
        if ans is None:
            u = await self.understand_text(text, "confirm")
            if u["intent"] in ("yes", "no"):
                ans = ("ok" if u["intent"] == "yes" else "help") if p.intent == "crash_check" else \
                    ("help" if u["intent"] == "yes" else "ok")
            elif u["intent"] not in ("unknown", "greeting"):
                return self.decide(self.merge(u, text))  # the rider is fine and asked for something else
        if ans == "help":
            return self.sos(now=True)
        if ans == "ok":
            self.intent = {"intent": "sos_cancel" if p.intent == "sos" else "crash_ok"}
            return self.say("sosCancelled" if p.intent == "sos" else "crashOk", end=True)
        self.intent = {"intent": p.intent}
        if p.intent == "crash_check":
            return self.crash_check()
        return self.out(self.ctx.last_reply or render("crashCheck", self.lang), pending=p,
                        card=Card(icon="call", title="Emergency SOS",
                                  subtitle=AND[self.lang].join(c.name for c in self.prof.emergency_contacts[:MAX_EMERGENCY_CONTACTS]),
                                  question=self.ctx.last_reply or "", hint=SOS_HINT))

    # =============== v3: book a ride (the rider taps Confirm in the cab app) ===============
    def ride(self, r: dict) -> TurnResponse:
        app = r.get("app") or "uber"
        name = actions.RIDE_APPS[app][0]
        if not r.get("destination"):  # "Uber kholo": just open it
            return self.say("rideOpenApp", {"app": name}, action=actions.ride(app, None, None), end=True)
        place, said, _ = self.resolve(r["destination"])
        if place is None:  # e.g. "ghar" without a saved home: say why, ask where to go
            return self.ask(said, Pending(ask="destination", intent="directions"))
        self.highlight = said
        q = render("confirmRide", self.lang, {"place": said, "app": name})
        # origin carries the spoken name for the card; destination the full place sent to the app
        return self.out(q, pending=Pending(ask="confirm", intent="ride", destination=place, origin=said, app=app),
                        card=Card(icon="ride", title=said, subtitle=name, question=q, hint=YES_NO_HINT))

    def ride_now(self, app: str, place: str | None, said: str | None) -> TurnResponse:
        name = actions.RIDE_APPS.get(app, actions.RIDE_APPS["uber"])[0]
        self.highlight = said or place
        return self.say("rideOpening", {"app": name}, action=actions.ride(app, place, said), end=True)

    # =============== v2: messages (Telegram, SMS fallback) ===============
    def message(self, u: dict) -> TurnResponse:
        known = getattr(self, "_known_contact", None)
        # the message must not repeat the person or the command ("मम्मी को बोलो खाना रख देना" -> "खाना रख देना");
        # "message Rahul" leaves nothing to send, so DriveSafe asks what to write
        text = clean_message(u.get("message"), known.name if known else u.get("contact"))
        if known:
            return self._confirm_contact("message", known, text)
        step = self._contact_step("message", u.get("contact"), text)
        if isinstance(step, TurnResponse):
            return step
        return self._confirm_contact("message", step, clean_message(text, step.name))

    def message_now(self, c: Contact, text: str) -> TurnResponse:
        """After हाँ. Android: the app sends an SMS itself. Website: Telegram opens with the text typed (tap Send)."""
        self.highlight = c.name
        if self.req.platform == "android":
            return self.say("smsSending", {"name": c.name}, action=actions.message(c.phone, c.name, text, auto_sms=True),
                            end=True)
        return self.say("messageOpening", action=actions.message(c.phone, c.name, text), end=True)


def last_name(c: Contact) -> str:
    parts = c.name.split()
    return parts[-1] if len(parts) > 1 else c.name


def digits(phone: str) -> str:
    """Last 10 digits: '+91 98765 43210' and '09876543210' are the same person."""
    return "".join(ch for ch in phone if ch.isdigit())[-10:]


def pretty_phone(phone: str) -> str:
    """+919999900001 -> +91 99999 00001"""
    d = "".join(ch for ch in phone if ch.isdigit())
    if len(d) == 12 and d.startswith("91"):
        return f"+91 {d[2:7]} {d[7:]}"
    return phone


def combine_instructions(u: dict) -> dict:
    """Several instructions in one sentence -> ONE action (the most complete one).

    open maps + a place   -> route ("maps kholo aur Hinjewadi chalo")
    open maps + a search  -> search ("maps kholo aur ATM dikhao")
    search + a place      -> route with the searched kind as a stop ("petrol pump ke baad Hinjewadi")
    stops but no place    -> the last stop is where the rider is going
    """
    u = dict(u)
    u.setdefault("stops", [])
    u.setdefault("avoid", [])
    if u["intent"] == "open_maps" and u.get("destination"):
        u["intent"] = "directions"
    elif u["intent"] == "open_maps" and u.get("query"):
        u["intent"] = "search_nearby"
    if u["intent"] == "search_nearby" and u.get("destination"):
        u["intent"], u["stops"] = "directions", [u["query"]] + list(u["stops"]) if u.get("query") else list(u["stops"])
    if u["intent"] in _ROUTE_INTENTS and not u.get("destination") and u["stops"]:
        u["destination"], u["stops"] = u["stops"][-1], u["stops"][:-1]
    return u
