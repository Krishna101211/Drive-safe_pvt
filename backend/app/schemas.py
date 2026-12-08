"""Request / response shapes. These are the contract for the website AND the Android app.

Open http://localhost:3000/api/docs to try every endpoint in the browser.
"""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

Lang = Literal["hi", "en", "hinglish", "mr", "kn"]
# What DriveSafe just asked: request = "what do you need?", destination = "where to?", query = "what to find?",
# confirm = a yes/no card, who = "whom?", message = "what should I write?", pick = "which Ramesh?"
Asked = Literal["request", "destination", "query", "confirm", "who", "message", "pick"]
Mode = Literal["two_wheeler", "driving", "walking", "transit"]
Screen = Literal["listening", "confirm", "handoff", "unclear", "gave_up"]
Icon = Literal["maps", "call", "telegram", "delivery", "search", "traffic", "ride"]


class SavedPlace(BaseModel):
    name: str = Field(max_length=40, description='What the rider says, e.g. "dukaan"')
    address: str = Field(max_length=200, description="What Google Maps should search for")


class Contact(BaseModel):
    name: str = Field(max_length=60)
    phone: str = Field(max_length=20, description="With country code, e.g. +919999900001")
    aliases: list[str] = Field(default_factory=list, max_length=5, description="Other spellings, e.g. Hindi")


class CallInfo(BaseModel):
    """One call from the phone's call log (read on the phone; only this one call is sent, for the reply)."""
    name: str = Field(default="", max_length=60, description='"" = not in contacts (said as "unknown number")')
    phone: str = Field(default="", max_length=20)
    kind: Literal["missed", "incoming", "outgoing"] = "missed"
    minutes_ago: int = Field(default=0, ge=0)


class Profile(BaseModel):
    city: str | None = Field(default=None, max_length=60, description='Added to spoken places: "FC Road" -> "FC Road, Pune"')
    vehicle: Literal["bike", "car"] = "bike"
    home: str | None = Field(default=None, max_length=200, description='Address used for "ghar chalo"')
    places: list[SavedPlace] = Field(default_factory=list, max_length=20)
    contacts: list[Contact] = Field(default_factory=list, max_length=200,
                                    description="The rider's contacts (Android app). Empty = demo contacts")
    emergency_contacts: list[Contact] = Field(default_factory=list, max_length=5,
                                              description="People SOS calls and texts, in order. Kept on the phone; "
                                                          "sent with each request, never stored on the server")


class Pending(BaseModel):
    """What DriveSafe just asked, plus what the rider already told us (kept while we ask for the missing part)."""
    ask: Asked
    intent: Literal["directions", "change_destination", "search_nearby", "show_place", "route_info", "traffic",
                    "call", "message", "ride", "incoming_call", "sos", "crash_check", "emergency_contact"] | None = None
    destination: str | None = None
    origin: str | None = None
    mode: Mode | None = None
    stops: list[str] = Field(default_factory=list, max_length=3)
    avoid: list[Literal["tolls", "highways"]] = Field(default_factory=list)
    contact: Contact | None = None
    message: str | None = Field(default=None, max_length=200)
    options: list[Contact] = Field(default_factory=list, max_length=5, description="choices for 'which Ramesh?'")
    app: Literal["uber", "ola", "rapido"] | None = Field(default=None, description="v3 ride: which cab app")


class Context(BaseModel):
    """Conversation memory. The server is stateless: send back exactly what you received."""
    pending: Pending | None = None
    last_reply: str | None = Field(default=None, max_length=300)
    misses: int = 0
    lang: Lang | None = Field(default=None, description="Language of the last reply (kept for short answers like 'ok')")
    navigating: str | None = Field(default=None, max_length=120, description="The place Maps is guiding to (set when a "
                                    "route starts). A new place while navigating is a change of route: no yes / no card")


class TurnRequest(BaseModel):
    event: Literal["utterance", "start", "incoming_call", "crash", "sos_fired", "call_info"] = Field(
        default="utterance", description='"start" = the app opens the conversation; "incoming_call" = the phone rings '
                                         '(Android): DriveSafe asks whether to answer; "crash" = the phone felt a hard '
                                         'fall (DriveSafe asks "are you okay?"); "sos_fired" = the phone sent the SOS '
                                         'by itself because nobody answered')
    caller: Contact | None = Field(default=None, description='event "incoming_call": who is calling (name "" = unknown)')
    call_info: CallInfo | None = Field(default=None, description='event "call_info": the call the phone found after '
                                                                 '"who called me?" (null = no recent call)')
    text: str = Field(default="", max_length=500)
    lang: Lang = "hi"
    context: Context | None = None
    profile: Profile = Field(default_factory=Profile)
    platform: Literal["web", "android"] = Field(default="web", description='"android": places calls / sends SMS after हाँ, avoids tolls')
    spoken_lang: Literal["en", "hi", "mr", "kn"] | None = Field(default=None, description="Language detected by speech-to-text; DriveSafe replies in it")
    lock_lang: bool = Field(default=False, description="The app: the rider picked `lang` after ON. DriveSafe hears and "
                                                       "answers only in it; a spoken command ('मराठीत बोल') changes it")
    stt_confidence: float | None = Field(default=None, ge=0, le=1, description="Speech-to-text confidence (0 = none given). A low-confidence 'हाँ' is never trusted")
    noise: Literal["quiet", "noisy", "loud"] = Field(
        default="quiet", description="How far the voice stood above the road, measured by the recorder. In noise "
                                     'DriveSafe asks the rider to speak up instead of only saying "didn\'t understand"')
    maps_helper: bool | None = Field(default=None, description="The app: is the Maps helper (accessibility) switched on? "
                                     "Off = 'maps band karo' can bring DriveSafe forward but not stop Google's navigation")


class Action(BaseModel):
    type: Literal["directions", "route_preview", "open_maps", "search", "show_place", "traffic", "call", "message", "ride",
                  "answer_call", "reject_call", "sos", "read_calls", "close_maps", "close_app", "open_app"]
    label: str
    web_url: str = Field(description="Open this on the website (Maps URL, tel:, t.me link)")
    android_uri: str = Field(description="Android Intent.ACTION_VIEW: google.navigation: / geo: / tel: / t.me / Maps URL")
    fallback_url: str | None = Field(default=None, description="If the first app is missing, e.g. sms: when Telegram is not installed")
    app_package: str | None = Field(default=None, description="v3 ride: Android package of the cab app (open it; Play Store if missing)")
    mode: Mode | None = None
    origin: str | None = Field(default=None, description="null = from the current location")
    stops: list[str] = Field(default_factory=list, description="places to pass on the way (max 3)")
    avoid: list[str] = Field(default_factory=list, description="tolls / highways (applied by the Android Maps intent)")
    phone: str | None = None
    message: str | None = None
    auto: bool = Field(default=False, description="Android: the rider already said हाँ, so the app places the call "
                                                  "(ACTION_CALL) / sends the SMS itself. Website: never (browsers can't)")
    channel: Literal["sms", "telegram"] | None = Field(default=None, description="for messages: sms (sent by the app) or telegram (typed)")
    contacts: list[Contact] = Field(default_factory=list, description="sos: who gets the location SMS (all) and the call (first)")
    delay_s: int = Field(default=0, description="sos: seconds the phone waits before sending, so the rider can say ना. "
                                                "0 = now. Empty contacts = the 112 dial screen opens (never dialled by itself)")


class Card(BaseModel):
    """The yes/no card (bottom sheet in the app, card on the website)."""
    icon: Icon
    title: str = Field(description="The place or person, e.g. 'Shivajinagar'")
    subtitle: str = Field(description="e.g. 'Pune · bike route' or the message text")
    question: str = Field(description="e.g. 'शिवाजीनगर चलें?'")
    hint: str = Field(description="'हाँ या ना बोलिए · Say yes or no'")
    yes: str = "हाँ"
    no: str = "ना"


class Handoff(BaseModel):
    """The green 'done' state after an app was opened."""
    icon: Icon
    title: str = Field(description="What DriveSafe said, e.g. 'रास्ता शुरू कर रहा हूँ'")
    subtitle: str = Field(description="e.g. 'Opening Google Maps · Shivajinagar'")
    button: str = Field(description="Fallback button text, e.g. 'Open Google Maps'")
    hint: str = Field(description="e.g. 'Tap if Maps didn't open' or 'Tap the green button to call'")


class Ui(BaseModel):
    """Everything the website and the app show for this turn, so both always look and say the same."""
    screen: Screen
    highlight: str | None = Field(default=None, description="Word(s) of the transcript to highlight in indigo")
    status: str = Field(description="Line under the ON/OFF switch, Hindi · English")
    card: Card | None = None
    handoff: Handoff | None = None
    try_saying: list[str] = Field(default_factory=list, description="Example phrases ('Try saying' chips)")
    tries: dict[str, int] | None = Field(default=None, description='{"used": 1, "max": 2} after a miss')
    countdown: int | None = Field(default=None, description="Seconds until the phone sends the SOS by itself (show it on the card)")


class TurnResponse(BaseModel):
    intent: dict
    reply: str = Field(description="Say this out loud (one short sentence)")
    reply_lang: str = Field(description="Language code for text-to-speech, e.g. hi-IN")
    action: Action | None = None
    context: Context
    session: Literal["continue", "end"] = Field(description='"end" = this request is finished; keep listening while ON')
    expect: Asked | None = Field(default=None, description="what DriveSafe asked; null = nothing open")
    understood_by: Literal["rules", "llm", "meaning", "none"] = "rules"
    ui: Ui
    profile_update: dict | None = Field(default=None, description='Save this on the device, e.g. {"emergency_contacts": [...]}. '
                                                                  "The server keeps nothing")


class TranscribeResponse(BaseModel):
    text: str
    provider: str
    confidence: float = Field(description="0..1, 0 = provider gives none")
    language: str | None = None
    noisy: bool = Field(default=False, description="Loud background noise: suggest the headset mic or push-to-talk")
    corrections: list[str] = Field(default_factory=list, description='Place names fixed after speech-to-text, "heard → fixed"')


class VoiceTurnResponse(TurnResponse):
    transcript: str
    provider: str
    confidence: float
    noisy: bool = False
    corrections: list[str] = Field(default_factory=list)


class SpeakRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)
    lang: Lang = "hi"


# ---------- voice-led setup (app first run) ----------
class SetupAnswer(BaseModel):
    step: Literal["language", "vehicle", "city"]
    text: str = Field(default="", max_length=120, description="What the rider said or the chip they tapped")
    lang: Lang = "hi"


class SetupResult(BaseModel):
    step: str
    ok: bool
    value: str | None = Field(default=None, description="hi / en, bike / car, or the city name in English")
    label: str | None = Field(default=None, description="What to show in the rider's bubble, e.g. 'बाइक ✓'")
    reply: str = Field(description="What DriveSafe says next (the next question, or 'say it again')")
    next_step: str | None = None
