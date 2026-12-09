"""Rule-based understanding: free, instant, no API call.

Two jobs:
  1. control(): instant stop / cancel / repeat, before anything else (never waits for the AI model)
  2. understand(): a BACKUP for when the AI model is not available (no key, budget used, offline).
     It returns the same shape as the model (see nlu/llm.py):
     {"intent": ..., "destination": str|None, "origin": str|None, "mode": str|None, "query": str|None}
"""
from __future__ import annotations

from . import lexicon as L
from . import places
from .text import clean, contains, normalize, pad

_END, _DRIVE, _CANCEL, _REPEAT = (L.norm_list(x) for x in (L.END, L.DRIVE, L.CANCEL, L.REPEAT))
_NAV, _CALL, _OPEN = (L.norm_list(x) for x in (L.NAV, L.CALL, L.OPEN))
_CUSTOMER, _WORK_APP, _HOME = (L.norm_list(x) for x in (L.CUSTOMER, L.WORK_APP, L.HOME))
_MAPS, _NEARBY, _SEARCH, _ON_WAY = (L.norm_list(x) for x in (L.MAPS, L.NEARBY, L.SEARCH, L.ON_THE_WAY))
_VIA = L.norm_list(L.VIA)
_PICKUP, _CHANGE, _SHOW, _TRAFFIC, _ETA = (L.norm_list(x) for x in (L.PICKUP, L.CHANGE, L.SHOW, L.TRAFFIC, L.ETA))
_AVOID_TOLLS, _AVOID_HIGHWAYS = L.norm_list(L.AVOID_TOLLS), L.norm_list(L.AVOID_HIGHWAYS)
_MESSAGE = L.norm_list(L.MESSAGE)
_TO_WORDS = {"ko", "को", "to", "ला", "la"}
_CURRENT, _GREETING = L.norm_list(L.CURRENT_LOCATION), set(L.norm_list(L.GREETING))
_CONNECTORS = [tuple(c.split(" ")) for c in L.norm_list(L.CONNECTORS)]  # longest first
_VIA_AFTER = {"via", "through"}  # "Hinjewadi via Baner": stop comes AFTER
_VIA_BEFORE = [tuple(v.split(" ")) for v in L.norm_list(["hote hue", "hokar", "होते हुए", "होकर"])]  # stop comes BEFORE
# mode is detected from PHRASES only ("bike se", "by car", "पैदल"), so "Swargate bus stand" is not a bus ride
_MODES = {mode: L.norm_list([f"{pre} {w}" for w in words for pre in ("by", "on", "in")]
                            + [f"{w} {post}" for w in words for post in ("se", "से", "par", "pe", "पर")]
                            + (["paidal", "पैदल", "walking", "on foot"] if mode == "walking" else []))
          for mode, words in L.MODE_WORDS.items()}
for _mode, _words in L.MR_MODE_PHRASES.items():
    _MODES[_mode] = sorted(set(_MODES[_mode]) | set(L.norm_list(_words)), key=len, reverse=True)
_APPS = {app: L.norm_list(words) for app, words in L.APP_NAMES.items()}
_YES, _NO_STRONG, _NO_WEAK = (set(L.norm_list(x)) for x in (L.YES, L.NO_STRONG, L.NO_WEAK))
_WAKE = L.norm_list(L.WAKE)
_ORION_PLACE_NEXT = set(L.norm_list(L.ORION_PLACE_NEXT))
_ORION_PLACE_START = tuple(L.norm_list(L.ORION_PLACE_NEXT_START))
_ORION_PLACE_BEFORE = set(L.norm_list(L.ORION_PLACE_BEFORE))
_WAKE_FILLERS = set(L.norm_list(L.WAKE_FILLERS))
_WAKE_WORDS = [w.split() for w in _WAKE]  # longest first
_HALLUCINATIONS = {normalize(h) for h in L.HALLUCINATIONS}
_SOS, _EMERGENCY_CONTACT = L.norm_list(L.SOS), L.norm_list(L.EMERGENCY_CONTACT)
_EMERGENCY_GLUE = {w for phrase in L.EMERGENCY_CONTACT_GLUE for w in normalize(phrase).split()}

# Everything that is NOT part of a place name. yes/no too: "haan, Shivajinagar chalo" -> "Shivajinagar".
_YES_NO_DROP = [w for w in L.YES + L.NO_STRONG + L.NO_WEAK if w not in {"right", "correct", "sure"}]
_DROP_PHRASES = L.norm_list(L.NAV + L.CALL + L.OPEN + L.CANCEL + L.CUSTOMER + L.WORK_APP + L.FILLERS + _YES_NO_DROP
                            + L.MAPS + L.NEARBY + L.SEARCH + L.MODE_PHRASES + L.CURRENT_LOCATION
                            + L.CONNECTORS + L.VIA + L.DISPLAY + L.ON_THE_WAY + L.CHANGE + L.SHOW + L.TRAFFIC
                            + L.ETA + L.AVOID_TOLLS + L.AVOID_HIGHWAYS)
# + the close words: "रास्ता बंद है" must never become a route to a place called "बंद"
_DROP_WORDS = {w for w in _DROP_PHRASES if " " not in w} | {"बंद", "band", "ಬಂದ್", "क्लोज", "exit", "एग्जिट", "एक्जिट"}     | {normalize(w) for a in L.MESSAGE_APPS for w in L.APPS[a]["names"] if " " not in w}  # never part of a name
_MULTI = [tuple(p.split(" ")) for p in _DROP_PHRASES if " " in p]


def _any(padded: str, words) -> bool:
    return any(contains(padded, w) for w in words)


def is_hallucination(text: str) -> bool:
    return normalize(text) in _HALLUCINATIONS


def strip_wake(text: str) -> tuple[bool, str]:
    woke, rest, _ = strip_wake_full(text)
    return woke, rest


def strip_wake_full(text: str) -> tuple[bool, str, str]:
    """'Orion, navigate home' -> (True, 'navigate home'). 'Orion Mall chalo' / 'Brigade Orion' -> (False, ...): places.
    Every mention counts ('Orion! Orion! bachao' -> 'bachao'), and words said only to call it go too ('arre Orion suno').
    Same rules as the app (src/core/wake.ts); both are tested with src/core/orion_cases.json."""
    n = normalize(text)
    words = n.split()
    keep: list[str] = []
    woke, i = False, 0
    while i < len(words):
        hit = next((ww for ww in _WAKE_WORDS if words[i:i + len(ww)] == ww), None)
        if hit:
            after = words[i + len(hit)] if i + len(hit) < len(words) else ""
            place = after in _ORION_PLACE_NEXT or (after and after.startswith(_ORION_PLACE_START)) or                 (i > 0 and words[i - 1] in _ORION_PLACE_BEFORE)
            if not place:
                woke, i = True, i + len(hit)
                continue
        keep.append(words[i])
        i += 1
    if not woke:
        return False, n, n
    said = " ".join(keep)  # everything but the name: "Orion ok" -> "ok" (an answer may be a filler word)
    while keep and keep[0] in _WAKE_FILLERS:
        keep.pop(0)
    while keep and keep[-1] in _WAKE_FILLERS:
        keep.pop()
    return True, " ".join(keep), said


# Marathi joins these endings to the place: "शिवाजीनगरपर्यंत", "स्टेशनकडे", "बाणेरला". Longest first.
_MR_SAFE_ENDINGS = ("पर्यंत", "पासून", "मध्ये", "कडे")  # never the end of an Indian place name
_MR_ENDING_LA = ("ला",)                                # only stripped in Marathi sentences: "कमला" is a name


def strip_mr_ending(word: str, marathi: bool) -> str:
    """'शिवाजीनगरला' -> 'शिवाजीनगर' (Marathi sentence), 'स्टेशनकडे' -> 'स्टेशन'. Short words are left alone."""
    if not word or not _DEVANAGARI_RE(word):
        if marathi and len(word) > 5 and word.lower().endswith("la") and word.isascii():
            return word[:-2]  # Roman Marathi: "Hinjewadila" -> "Hinjewadi"
        return word
    for end in _MR_SAFE_ENDINGS + (_MR_ENDING_LA if marathi else ()):
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[: -len(end)]
    return word


# Kannada joins these endings to the place: "ಕೋರಮಂಗಲಕ್ಕೆ", "ಸ್ಟೇಷನ್ಗೆ", "ಮೆಜೆಸ್ಟಿಕ್ ವರೆಗೆ", "ಇಂದಿರಾನಗರದಿಂದ". Longest first.
_KN_ENDINGS = ("ಕಡೆಗೆ", "ವರೆಗೆ", "ದಿಂದ", "ನಿಂದ", "ಇಂದ", "ದಲ್ಲಿ", "ನಲ್ಲಿ", "ಕ್ಕೆ", "ಗೆ")


def _kannada(w: str) -> bool:
    return any("\u0c80" <= ch <= "\u0cff" for ch in w)


def strip_kn_ending(word: str) -> str:
    """'ಕೋರಮಂಗಲಕ್ಕೆ' -> 'ಕೋರಮಂಗಲ', 'ಸ್ಟೇಷನ್ಗೆ' -> 'ಸ್ಟೇಷನ್'. Short words are left alone."""
    if not _kannada(word):
        return word
    for end in _KN_ENDINGS:
        if word.endswith(end) and len(word) - len(end) >= 3:
            return word[: -len(end)]
    return word


def _DEVANAGARI_RE(w: str) -> bool:
    return any("\u0900" <= ch <= "\u097f" for ch in w)


# lexicon.PHRASES as word tuples, longest first: (source words) -> target words
_PHRASES = sorted(((tuple(normalize(k).split()), normalize(v).split()) for k, v in L.PHRASES.items() if normalize(k)),
                  key=lambda kv: len(kv[0]), reverse=True)
_PHRASE_FIRST = {k[0] for k, _ in _PHRASES}


def canon(text: str) -> str:
    """Two passes: "टेल मी रूट टू X" -> "tell me route to X" -> "route to X"."""
    return _canon_once(_canon_once(text))


def _canon_once(text: str) -> str:
    """Many ways to say it -> the one plain form the rules know (lexicon.PHRASES). Case of other words is kept:
    'शो मी रूट टू पुणे स्टेशन' -> 'show me route to पुणे स्टेशन'; 'how do I get to FC Road' -> 'route to FC Road';
    'ಟೇಕ್ ಮೀ ಟು ಮೆಜೆಸ್ಟಿಕ್' -> 'take me to ಮೆಜೆಸ್ಟಿಕ್'."""
    orig = clean(text).split(" ") if clean(text) else []
    low = [normalize(t) for t in orig]
    out: list[str] = []
    i = 0
    while i < len(orig):
        hit = None
        if low[i] in _PHRASE_FIRST:
            hit = next(((k, v) for k, v in _PHRASES if tuple(low[i:i + len(k)]) == k), None)
        if hit:
            out.extend(hit[1])
            i += len(hit[0])
        else:
            out.append(orig[i])
            i += 1
    return " ".join(out)


def extract_place(text: str) -> str:
    """Leftover words after removing command words, fillers, travel mode and 'from here'. Original case kept.

    'mujhe bike se FC Road jana hai' -> 'FC Road'; 'शिवाजीनगर तक नेविगेट करो' -> 'शिवाजीनगर';
    'मला शिवाजीनगरला जायचं आहे' -> 'शिवाजीनगर'
    """
    text = canon(text)
    orig = clean(text).split(" ") if clean(text) else []
    low = [t.lower() for t in orig]
    drop = _multi_mask(low)
    words = [o for o, lw, d in zip(orig, low, drop) if not d and lw not in _DROP_WORDS]
    if words:
        marathi = detect_lang(text) == "mr"
        words[-1] = strip_kn_ending(strip_mr_ending(words[-1], marathi))
        words = [w for w in words if normalize(w) not in _DROP_WORDS]
    return " ".join(words).strip()


def _multi_mask(low: list[str]) -> list[bool]:
    """Marks words that belong to a multi-word command/filler phrase ('jana hai', 'bike se', 'from here')."""
    drop = [False] * len(low)
    for phrase in _MULTI:  # longest phrases first
        n = len(phrase)
        for i in range(len(low) - n + 1):
            if tuple(low[i:i + n]) == phrase:
                for j in range(i, i + n):
                    drop[j] = True
    return drop


def split_origin(text: str) -> tuple[str | None, str]:
    """'from Shivajinagar to Hinjewadi' / 'Shivajinagar से हिंजवडी' -> ('Shivajinagar', '<rest>').

    No origin (None) means: start from the current location. 'bike se', 'jaldi se', 'yahan se' are not origins.
    """
    orig = clean(text).split(" ") if clean(text) else []
    low = [t.lower() for t in orig]
    kept = [(o, lw) for o, lw, d in zip(orig, low, _multi_mask(low)) if not d]
    words = [lw for _, lw in kept]
    joined = lambda part: " ".join(o for o, _ in part)  # noqa: E731
    if "from" in words:
        i = words.index("from")
        j = next((k for k in range(i + 1, len(words)) if words[k] == "to"), None)
        if j is not None and extract_place(joined(kept[i + 1:j])):
            return extract_place(joined(kept[i + 1:j])), joined(kept[:i] + kept[j + 1:])
    mask = _multi_mask(low)
    for i, w in enumerate(low):
        if mask[i] or i == 0 and w in ("se", "से", "पासून", "pasun", "pasoon"):
            continue
        # the right side keeps every original word ("हिंजवडीला जायचं आहे"): its verbs tell the language
        if w in ("se", "से", "पासून", "pasun", "pasoon"):
            left, right = extract_place(" ".join(orig[:i])), " ".join(orig[i + 1:])
            if left and extract_place(right):
                return left, right
        if w.endswith("पासून") and len(w) > len("पासून") + 2:  # joined: "शिवाजीनगरपासून"
            left = extract_place(" ".join(orig[:i] + [orig[i][: -len("पासून")]]))
            right = " ".join(orig[i + 1:])
            if left and extract_place(right):
                return left, right
    return None, text


def mentions_customer(text: str) -> bool:
    return _any(pad(normalize(text)), _CUSTOMER)


def mentions_pickup(text: str) -> bool:
    return _any(pad(normalize(text)), _PICKUP)


def avoid_list(text: str) -> list[str]:
    p = pad(normalize(text))
    return [name for name, words in (("tolls", _AVOID_TOLLS), ("highways", _AVOID_HIGHWAYS)) if _any(p, words)]


def is_home(place: str) -> bool:
    n = normalize(place)
    return bool(n) and n in _HOME


def is_current_location(place: str | None) -> bool:
    n = normalize(place or "")
    return not n or n in _CURRENT or n in {"current", "here", "yahan", "यहाँ", "यहां", "meri location", "मेरी लोकेशन"}


def detect_mode(text: str) -> str | None:
    p = pad(normalize(text))
    for mode, words in _MODES.items():
        if _any(p, words):
            return mode
    return None


def strip_yes_no(text: str) -> str:
    """'nahi, Koregaon Park' -> 'Koregaon Park' (so a correction after 'no' is not lost)."""
    keep = [w for w in clean(text).split(" ") if normalize(w) not in (_YES | _NO_STRONG | _NO_WEAK)]
    return " ".join(keep).strip()


def contact_and_message(text: str) -> tuple[str | None, str | None]:
    """'customer ko bolo 5 minute mein aa raha hoon' -> ('customer', '5 minute mein aa raha hoon').
    'रमेश को कॉल करो' -> ('रमेश', None)."""
    orig = clean(text).split(" ") if clean(text) else []
    low = [t.lower() for t in orig]
    if _any(pad(" ".join(low)), _CUSTOMER):
        contact = "customer"
    else:
        k = next((i for i, w in enumerate(low) if w in _TO_WORDS), None)
        contact = extract_place(" ".join(orig[:k])) if k else None
        if not contact:  # Marathi joins "ला" to the person: "राहुलला फोन लाव" -> "राहुलला" (names.py drops the ending)
            k = next((i for i, w in enumerate(low) if _DEVANAGARI_RE(w) and w.endswith("ला") and len(w) > 3
                      and w not in _DROP_WORDS), None)
            if k is not None:
                contact = orig[k]
    # the message: words after the message verb (or after "ki"/"कि"), without the person and verbs
    verb_at = next((i for i, w in enumerate(low) if w in {"bolo", "बोलो", "bol", "बोल", "bata", "बता", "keh", "kah", "कह", "likho",
                                                          "लिखो", "bhejo", "भेजो", "tell", "inform",
                                                          "सांग", "सांगा", "कळव", "कळवा", "पाठव", "पाठवा", "लिही",
                                                          "sang", "sanga", "kalav", "pathav"}), None)
    ki_at = next((i for i, w in enumerate(low) if w in {"ki", "कि", "की", "that"}), None)
    k_to = max((i for i, w in enumerate(low) if w in _TO_WORDS), default=None)
    start = (ki_at + 1) if ki_at is not None else ((verb_at + 1) if verb_at is not None else None)
    msg_words = orig[start:] if start is not None else []
    if (ki_at is None and verb_at is not None and k_to is not None and k_to >= 2 and verb_at > k_to
            and len(low) - k_to <= 4):  # "मैं पाँच मिनट में पहुँचूँगा, राहुल को बोल दो": person last, message first
        contact = orig[k_to - 1]
        msg_words = orig[:k_to - 1]
    if not msg_words and verb_at is not None:  # "Ramesh ko 5 minute mein aa raha hoon bolo"
        k = next((i for i, w in enumerate(low) if w in _TO_WORDS), -1)
        msg_words = orig[k + 1:verb_at]
    drop = {"do", "दो", "ko", "को", "message", "msg", "telegram", "मैसेज", "टेलीग्राम", "bhejo", "भेजो", "karo", "करो",
            "ला", "पाठव", "पाठवा", "कर", "करा", "मेसेज"}
    msg = " ".join(w for w in msg_words if w.lower() not in drop).strip()
    return contact or None, msg or None


# "जी" alone is a polite yes; inside a sentence ("Rahul ji ko call karo") it is only respect, never an answer
_YES_ALONE = {"ji", "jee", "जी", "ji haan", "जी हाँ", "जी हां", "ji ha"}


_AUX_AFTER_HO = {"गया", "गई", "गयी", "गए", "रहा", "रही", "रहे", "जाएगा", "जाएगी", "गा", "gaya", "gayi", "gai", "gaye", "raha",
                 "rahi", "jayega", "जाता", "जाती", "सकता", "सकती", "sakta", "sakti"}


def parse_yes_no(text: str) -> str | None:
    if normalize(text) in _YES_ALONE:
        return "yes"
    toks = normalize(text).split(" ") if normalize(text) else []
    padded = pad(" ".join(toks))
    if any(contains(padded, w) for w in _NO_STRONG):
        return "no"
    # "पंक्चर हो गया", "खराब हो गई": "हो" + गया/गई/रहा is Hindi grammar, not the Marathi "हो" (= yes)
    yes_toks = [t for i, t in enumerate(toks) if not (t in ("हो", "ho") and i + 1 < len(toks) and toks[i + 1] in _AUX_AFTER_HO)]
    head = pad(" ".join(yes_toks if len(yes_toks) <= 3 else yes_toks[:2]))  # a long sentence: the answer comes first
    if any(contains(head, w) for w in _YES):
        return "yes"
    if toks and toks[0] in _NO_WEAK:
        return "no"
    return None


def control(text: str) -> str | None:
    """Instant commands that never wait for the AI model: 'end' | 'repeat' | 'cancel' | None."""
    p = pad(normalize(text))
    if _any(p, _DRIVE) and _any(p, _END):
        return "end"
    if _any(p, _REPEAT):
        return "repeat"
    if _any(p, _CANCEL):
        return "cancel"
    return None


def _u(intent: str, **slots) -> dict:
    return {"intent": intent, "destination": slots.get("destination"), "origin": slots.get("origin"),
            "mode": slots.get("mode"), "query": slots.get("query"), "stops": list(slots.get("stops") or []),
            "avoid": list(slots.get("avoid") or []), "contact": slots.get("contact"), "message": slots.get("message")}


def split_clauses(text: str) -> list[str]:
    """'open maps and show route to Hinjewadi' -> ['open maps', 'show route to Hinjewadi']."""
    orig = clean(text).split(" ") if clean(text) else []
    low = [t.lower() for t in orig]
    clauses, cur, i = [], [], 0
    while i < len(low):
        hit = next((c for c in _CONNECTORS if tuple(low[i:i + len(c)]) == c), None)
        if hit:
            if cur:
                clauses.append(" ".join(cur))
            cur, i = [], i + len(hit)
            continue
        cur.append(orig[i])
        i += 1
    if cur:
        clauses.append(" ".join(cur))
    return clauses


def split_via(text: str) -> tuple[list[str], str]:
    """'Hinjewadi via Baner' / 'Baner hote hue Hinjewadi' -> (['Baner'], 'Hinjewadi')."""
    orig = clean(text).split(" ") if clean(text) else []
    low = [t.lower() for t in orig]
    for k, w in enumerate(low):
        if w in _VIA_AFTER:
            stop = extract_place(" ".join(orig[k + 1:]))
            return ([stop] if stop else []), " ".join(orig[:k])
    for k in range(len(low)):
        for v in _VIA_BEFORE:
            if tuple(low[k:k + len(v)]) == v:
                stop = extract_place(" ".join(orig[:k]))
                return ([stop] if stop else []), " ".join(orig[k + len(v):])
    return [], text


def understand(text: str, asked: str = "request") -> dict:
    """Backup understanding (no AI model). asked = what DriveSafe just asked: request | destination | query.

    Several instructions in one sentence are understood one by one and combined into ONE Maps action:
    'maps kholo aur Hinjewadi ka rasta dikhao' -> route to Hinjewadi;
    'pehle petrol pump phir Hinjewadi' -> route to Hinjewadi with a petrol pump stop on the way.
    """
    if not normalize(text) or is_hallucination(normalize(text)):
        return _u("unknown")
    text = canon(text)
    s = normalize(text)
    if not s:
        return _u("unknown")
    ctl = control(text)
    if ctl:
        return _u(ctl)
    clauses = split_clauses(text)
    if _any(pad(normalize(text)), _CALL + _MESSAGE):  # "राहुल को बोलो कि … और कल आता हूँ": the whole text is ONE message
        clauses = [text]
    if len(clauses) <= 1:
        return _one(text, asked)
    each = asked if asked == "query" else "destination"  # inside a list, a bare place is a place to go
    return combine([_one(c, each) for c in clauses])


def combine(parts: list[dict]) -> dict:
    """Many understood instructions -> the single most complete request."""
    points: list[tuple[str, str]] = []  # (value, "place" | "kind") in the order they were said
    origin = mode = None
    avoid: list[str] = sorted({a for u in parts for a in u.get("avoid") or []})
    special = next((u for u in parts if u["intent"] in ("show_place", "traffic", "route_info", "change_destination")), None)
    if special and not any(u["intent"] == "directions" for u in parts):
        return special  # "Swargate kahan hai aur kitna door hai" -> the first special request
    has_route = has_open = False
    others = []
    for u in parts:
        origin, mode = origin or u.get("origin"), mode or u.get("mode")
        if u["intent"] in ("directions", "change_destination"):
            has_route = True
            points += [(st, "place") for st in u.get("stops", [])]
            if u.get("destination"):
                points.append((u["destination"], "place"))
        elif u["intent"] == "search_nearby" and u.get("query"):
            points.append((u["query"], "kind"))
        elif u["intent"] == "open_maps":
            has_open = True
        elif u["intent"] not in ("unknown", "greeting", "yes", "no"):
            others.append(u)
    places = [v for v, k in points if k == "place"]
    if has_route or len(places) > 0:
        if not places:  # "petrol pump bhi dikhao aur chalo" -> still need where to
            return _u("directions", origin=origin, mode=mode, stops=[v for v, _ in points][:3], avoid=avoid)
        dest = places[-1]  # the last named place is where the rider is going
        stops = [v for v, k in points if not (k == "place" and v == dest)]
        intent = "change_destination" if any(u["intent"] == "change_destination" for u in parts) else "directions"
        return _u(intent, destination=dest, origin=origin, mode=mode, stops=stops[:3], avoid=avoid)
    kinds = [v for v, k in points if k == "kind"]
    if kinds:
        return _u("search_nearby", query=kinds[0])
    if has_open:
        return _u("open_maps")
    return others[0] if others else _u("unknown")


def _one(text: str, asked: str) -> dict:
    """One instruction."""
    s = normalize(text)
    if not s:
        return _u("unknown")
    p = pad(s)
    ctl = control(text)
    if ctl:
        return _u(ctl)
    if is_negated(text):  # "मम्मी को कॉल मत करना", "कोरमंगला मत जाना": the rider says NOT to do it
        return _u("cancel")
    toks = s.split()
    if len(toks) >= 2 and toks[-1] == "ने" and toks[-2].endswith("ला") and len(toks[-2]) > 3:
        # Marathi "इंदिरानगरला ने" (take me to Indiranagar). Only after a "-ला" word: Hindi "राहुल ने कहा" stays as it is
        return _u("directions", destination=strip_mr_ending(clean(text).split(" ")[-2], True), mode=detect_mode(text))
    help_kind = breakdown_help(text) if asked != "query" else None  # an answer to "what to find?" stays as said
    if help_kind:  # "पंक्चर हो गया" / "गाड़ी खराब हो गई" / "पेट्रोल खत्म": the nearest help
        return _u("search_nearby", query=help_kind)
    mode = detect_mode(text)
    place = extract_place(text)
    avoid = avoid_list(text)

    if _any(p, _TRAFFIC):  # "aage traffic kaisa hai", "Hinjewadi road pe traffic hai kya"
        return _u("traffic", destination=place or None)
    if _any(p, _ETA):  # "Hinjewadi kitna door hai", "kitna time lagega"
        return _u("route_info", destination=place or None, mode=mode)
    if _any(p, _CHANGE):  # "destination badlo, Wakad chalo"
        return _u("change_destination", destination=place or None, mode=mode, avoid=avoid)
    words = s.split()
    for k, w in enumerate(words):  # "Hinjewadi nahi, Wakad chalo" / "nahi, Wakad": the place after "no" is the new one
        if _any(p, _CALL + _MESSAGE):  # "राहुल को मैसेज करो कि आज नहीं आ पाऊँगा": the नहीं belongs to the message
            break
        if w in _NO_STRONG and k < len(words) - 1:
            new_place = extract_place(" ".join(clean(text).split(" ")[k + 1:]))
            if new_place:
                return _u("change_destination", destination=new_place, mode=mode, avoid=avoid)

    # "paas mein petrol pump dikhao" / "nearest hospital" / "raste mein petrol pump" / answer to "what to find?"
    # "Rahul ko bolo raaste mein hoon" / "tell Rahul I am on the way": a message, not a search on the way
    on_way = _any(p, _ON_WAY) and not _any(p, _MESSAGE)
    if _any(p, _NEARBY) or _any(p, _SEARCH) or on_way or asked == "query":
        return _u("search_nearby", query=place or None) if place or asked != "query" else _u("unknown")

    app = find_app(text)  # "WhatsApp kholo", "YouTube खोलो", "ಸ್ವಿಗ್ಗಿ ತೆರೆ"
    if app and (_any(p, _OPEN) or (app not in L.MESSAGE_APPS and not _any(p, _CALL + _NAV + _MESSAGE))):
        return _u("open_app", app=app)
    if _any(p, _CALL) or asked == "who":  # "रमेश को कॉल करो", "customer ko phone karo" (v2)
        contact, _ = contact_and_message(text)
        if not contact:
            name = extract_place(text)
            contact = name or None
        if _any(p, _MESSAGE) and not _any(p, _CALL):
            pass
        else:
            return _u("call", contact=contact)
    if _any(p, _MESSAGE) or asked == "message":  # "customer ko bolo 5 minute mein aa raha hoon" (v2)
        contact, msg = contact_and_message(text)
        if asked == "message" and not msg:
            msg = text.strip()
        return _u("message", contact=contact, message=msg)

    if _any(p, _MAPS) and not place and not _any(p, _NAV):  # "maps kholo"
        return _u("open_maps")
    if _any(p, _SHOW) and not _any(p, _NAV) and place:  # "Phoenix Mall dikhao", "Swargate kahan hai"
        return _u("show_place", destination=place)
    if _any(p, _PICKUP) and (_any(p, _NAV) or asked == "destination" or not place.replace("pickup", "").strip()):
        return _u("directions", destination="pickup", mode=mode, avoid=avoid)
    if _any(p, _CUSTOMER) and (_any(p, _NAV) or asked == "destination"):
        return _u("directions", destination="customer", mode=mode, avoid=avoid)
    origin, rest = split_origin(text)  # "Shivajinagar se Swargate" / "from A to B" needs no command word
    if origin and extract_place(rest):
        return _u("directions", destination=extract_place(rest), origin=origin, mode=mode, avoid=avoid)
    if _any(p, _NAV) or _any(p, _VIA) or (_any(p, _MAPS) and place) or asked == "destination" or is_home(s):
        if not place and not _any(p, _NAV + _VIA):
            return _u("unknown")
        origin, rest = split_origin(text)
        stops, rest = split_via(rest)
        return _u("directions", destination=extract_place(rest) or None, origin=origin, mode=mode, stops=stops,
                  avoid=avoid)
    if _any(p, _MAPS):  # "maps kholo" with no place
        return _u("open_maps")
    if _any(p, _OPEN) and _any(p, _WORK_APP):
        return _u("open_app")

    yn = parse_yes_no(text)
    if yn:
        return _u(yn)
    if places.kind_of(text):  # "अस्पताल" / "मेट्रो" alone: the nearest one
        return _u("search_nearby", query=clean(text))
    if set(s.split()) <= (_GREETING | {"drive", "safe", "ड्राइव", "सेफ", "ji", "जी"}):
        return _u("greeting")
    return _u("unknown")


_EN = {"the", "to", "me", "take", "go", "call", "open", "show", "where", "is", "my", "near", "please", "want", "i", "and",
       "how", "far", "what", "find", "route", "send", "tell", "that", "am", "minutes", "minute", "away", "navigate", "via",
       "from", "by", "bike", "car", "nearest", "traffic", "ahead", "home", "customer", "maps", "message", "directions",
       "can", "you", "will", "it", "take", "much", "time", "long", "for", "a", "an", "of", "on", "in", "with", "drive"}
_HINGLISH = {"ko", "ka", "ki", "ke", "hai", "hain", "jana", "jaana", "chalo", "karo", "kar", "mujhe", "muze", "kya", "se",
             "mein", "me", "bhai", "aur", "nahi", "haan", "le", "batao", "dikhao", "bolo", "kholo", "tak", "wala", "wale",
             "kahan", "kitna", "door", "raasta", "rasta", "phir", "pehle", "jaldi", "hoon", "raha", "rahi", "gaya", "do"}


# Words only Marathi uses (Hindi says है / मुझे / नहीं / को / करो / क्या ...)
_MR_ONLY = {"आहे", "आहेत", "नाही", "मला", "जायचं", "जायचंय", "जायचे", "जायचय", "जायचा", "सांग", "सांगा", "लाव",
            "लावा", "पाठव", "पाठवा", "कुठे", "कुठंय", "होय", "हो", "नको", "आणि", "मग", "इथे", "तिथे", "घेऊन", "उघड",
            "उघडा", "दाखव", "दाखवा", "कळव", "किती", "लांब", "आम्हाला", "तुम्ही", "माझ्या", "माझा", "माझी", "चालेल",
            "बरोबर", "थांब", "थांबा", "पुन्हा", "परत", "जवळ", "शोध", "काय", "करू", "करा", "घरी", "इथून", "सोड", "सोडा",
            "जाऊया", "चला", "नंतर", "पर्यंत", "पासून", "मध्ये", "कडे", "आता", "बघ", "राहू", "म्हणालास", "रस्ता",
            "aahe", "ahe", "mala", "jaycha", "jaaycha", "jaychay", "sang", "kuthe", "nako", "chalel", "hoy", "kay",
            "kiti", "ghari", "lav", "pathav", "kalav", "aani", "barobar", "jauya", "dakhav", "ughad"}
_HI_ONLY = {"है", "हैं", "नहीं", "मुझे", "को", "करो", "जाना", "चलो", "क्या", "कहाँ", "कहां", "बोलो", "दो", "हाँ", "हां",
            "चलिए", "दीजिए", "कीजिए", "में", "से", "का", "की", "के", "भेजो", "लगाओ", "खोलो", "बताओ", "दिखाओ", "रहा",
            "गया", "रास्ता", "हूँ", "हूं", "मत", "पर", "तक", "वाला"}


def detect_lang(text: str) -> str | None:
    """'en' / 'hi' / 'mr' / 'kn' from the words themselves, or None when unsure (short answers like 'ok', 'हाँ' -> None).
    Used when the speech engine did not tell us the language, and to tell Marathi from Hindi (same script)."""
    words = normalize(text).split()
    if not words:
        return None
    mr = sum(w in _MR_ONLY for w in words) + sum(1 for w in words if w.endswith(("ायचं", "ायचंय", "णार", "तोय", "तेय")))
    if _kannada(text):
        return "kn"  # Kannada has its own script
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        hi = sum(w in _HI_ONLY for w in words)
        return "mr" if mr > hi else "hi"
    en = sum(w in _EN for w in words)
    hi = sum(w in _HINGLISH for w in words)
    if mr >= 1 and mr >= hi:
        return "mr"
    if hi >= 1 and hi >= en:
        return "hi"
    if en >= 2 and en > hi:
        return "en"
    return None


# ---------------- v3: book a ride ("Uber se Shivajinagar chalo", "cab book karo Hinjewadi ke liye") ----------------
_RIDE = L.norm_list(L.RIDE)
_RIDE_APPS = {app: L.norm_list(words) for app, words in L.RIDE_APPS.items()}
_RIDE_WORDS = {w for phrase in L.RIDE + [x for ws in L.RIDE_APPS.values() for x in ws] for w in normalize(phrase).split()}
_RIDE_GLUE = {"se", "से", "ke", "के", "liye", "लिए", "par", "पर", "tak", "तक", "karo", "करो", "kar", "कर", "do", "दो",
              "bulao", "बुलाओ", "book", "बुक", "kholo", "खोलो", "open", "with", "by", "on", "in", "me", "mein", "में",
              # verb forms speech-to-text keeps: "शिवाजी नगर जाने के लिए" -> "शिवाजी नगर"
              "jaane", "jane", "jaana", "jana", "jaa", "ja", "जाने", "जाना", "जा", "hai", "है", "chalo", "चलो",
              "chaliye", "चलिए", "pahunchna", "पहुँचना", "पहुंचना", "want", "go", "going", "need", "chahiye", "चाहिए"}


def ride_request(text: str) -> dict | None:
    """{'app': 'uber' | 'ola' | 'rapido' | None, 'destination': str | None} when the rider wants a cab, else None.

    Only explicit cab words count ("cab", "taxi", "Uber", "ride book karo"), so "bike se Hinjewadi" stays a route.
    """
    p = pad(normalize(text))
    if not _any(p, _RIDE):
        return None
    app = next((a for a, words in _RIDE_APPS.items() if _any(p, words)), None)
    rest = " ".join(w for w in clean(text).split() if w.lower() not in _RIDE_WORDS | _RIDE_GLUE)
    dest = extract_place(rest) if rest else ""
    return {"app": app, "destination": dest or None}


# ---------------- safety: SOS and emergency contacts (never wait for the AI model) ----------------
def emergency_contact_request(text: str) -> dict | None:
    """'Mummy ko emergency contact banao' -> {'contact': 'Mummy'}; 'emergency contact add karo' -> {'contact': None}.
    None when the sentence is not about emergency contacts."""
    if not _any(pad(normalize(text)), _EMERGENCY_CONTACT):
        return None
    rest = " ".join(w for w in clean(text).split() if normalize(w) not in _EMERGENCY_GLUE)
    name = extract_place(rest) if rest else ""
    return {"contact": name or None}


_SOS_STRONG = L.norm_list(L.SOS_STRONG)
_SOS_WORDS = {w for phrase in _SOS for w in phrase.split()}
_SOS_FILL = {w for phrase in L.norm_list(L.FILLERS + L.WAKE_FILLERS + ["jaldi", "जल्दी", "please", "koi", "कोई", "chahiye",
                                                                         "चाहिए", "karo", "करो", "kar", "do", "दो"])
             for w in phrase.split()}


_SOS_REQUEST = L.norm_list(L.NAV + L.NEARBY + L.SEARCH + L.CALL + L.MESSAGE + L.OPEN + L.MAPS + ["find", "show", "dikhao",
                                                                                                  "batao", "दिखाओ", "बताओ"])


_NEGATION = set(L.norm_list(L.NEGATION))
_NEG_START = [tuple(n.split()) for n in L.norm_list(L.NEGATION_START)]
_NEG_TAIL = set(L.norm_list(L.NEG_TAIL))
_OTHER = L.norm_list(L.OTHER_PERSON)
_FIRST = set(L.norm_list(L.FIRST_PERSON))
_PUNCTURE, _MECHANIC, _FUEL = (L.norm_list(x) for x in (L.BREAKDOWN_PUNCTURE, L.BREAKDOWN_MECHANIC, L.BREAKDOWN_FUEL))


_OUT_OF_SCOPE, _UNWELL = L.norm_list(L.OUT_OF_SCOPE), L.norm_list(L.UNWELL)
_ON_WAY_WORDS = L.norm_list(L.ON_THE_WAY)


def mentions_nearby(text: str) -> bool:
    """'paas mein', 'जवळ', 'ಹತ್ತಿರ', 'near me', 'nearest'."""
    return _any(pad(normalize(text)), _NEARBY)


def find_app(text: str) -> str | None:
    """'WhatsApp kholo' -> 'whatsapp' (lexicon.APPS), else None."""
    p = pad(normalize(text))
    return next((app for app, words in _APPS.items() if _any(p, words)), None)


_COME_BACK, _POWER_OFF = L.norm_list(L.COME_BACK), L.norm_list(L.POWER_OFF)


def come_back(text: str) -> bool:
    """'wapas aao', 'DriveSafe kholo', 'इधर आओ': bring DriveSafe to the front."""
    return _any(pad(normalize(text)), _COME_BACK)


def power_off(text: str) -> bool:
    """'band ho jao', 'so jao', 'DriveSafe band karo': switch DriveSafe OFF."""
    return _any(pad(normalize(text)), _POWER_OFF)


def out_of_scope(text: str) -> bool:
    """Music, weather, reminders, news, prices: things DriveSafe does not do (yet). Never when a request is also there."""
    p = pad(normalize(text))
    return _any(p, _OUT_OF_SCOPE) and not _any(p, _NAV + _CALL + _MESSAGE + _NEARBY + _SEARCH + _MAPS)


def is_unwell(text: str) -> bool:
    """'मुझे चक्कर आ रहा है', 'नींद आ रही है', 'feeling dizzy': the rider should stop and rest."""
    return _any(pad(normalize(text)), _UNWELL)


def on_the_way(text: str) -> bool:
    """'रास्ते में पेट्रोल पंप', 'on the way': a stop on the current route."""
    return _any(pad(normalize(text)), _ON_WAY_WORDS)


def is_negated(text: str) -> bool:
    """'मम्मी को कॉल मत करना', 'कोरमंगला मत जाना', "don't call mummy", 'आईला फोन करू नको', 'ಕಾಲ್ ಮಾಡಬೇಡ'.
    Only a request that ENDS in a 'don't' word (after verb endings), or starts with "don't": 'Koramangala nahi,
    Wakad chalo' is a correction (it ends in a new place), and a bare 'nahi' is an answer, not this."""
    toks = normalize(text).replace("’", "'").split()
    if len(toks) < 2:
        return False
    if any(tuple(toks[:len(n)]) == n for n in _NEG_START):
        return True
    while toks and toks[-1] in _NEG_TAIL:
        toks.pop()
    return bool(toks) and len(toks) >= 2 and (toks[-1] in _NEGATION or toks[-1].endswith("ಬೇಡ"))


def breakdown_help(text: str) -> str | None:
    """The bike broke down: what to look for nearby, in the rider's script (Maps gets English via places.py)."""
    p = pad(normalize(text))
    kn, dev = any("\u0c80" <= ch <= "\u0cff" for ch in text), any("\u0900" <= ch <= "\u097f" for ch in text)
    if _any(p, _FUEL):
        return "ಪೆಟ್ರೋಲ್ ಬಂಕ್" if kn else "पेट्रोल पंप" if dev else "petrol pump"
    if _any(p, _PUNCTURE):
        return "ಪಂಕ್ಚರ್" if kn else "पंक्चर की दुकान" if dev else "puncture shop"
    if _any(p, _MECHANIC):
        return "ಮೆಕಾನಿಕ್" if kn else "मैकेनिक" if dev else "mechanic"
    return None


def is_other_accident(text: str) -> bool:
    """'किसी का एक्सीडेंट हुआ है सामने', 'there is an accident ahead': someone else needs help, not the rider."""
    p = pad(normalize(text))
    return ((_any(p, _SOS) or _any(p, _SOS_STRONG)) and _any(p, _OTHER)
            and not any(w in _FIRST for w in normalize(text).split()))


def is_sos(text: str) -> bool:
    """'bachao', 'मदद करो', 'accident ho gaya', 'help me!': the rider needs help now.
    An explicit phrase (lexicon.SOS_STRONG) is enough anywhere; other SOS words only in a short sentence, so
    'help me find a petrol pump' or 'phone gir gaya' are not emergencies."""
    p = pad(normalize(text))
    if _any(p, _EMERGENCY_CONTACT) or is_other_accident(text):
        return False
    if _any(p, _SOS_STRONG):  # explicit distress, even when the general list below does not have it
        return True
    if not _any(p, _SOS):
        return False
    if _any(p, _SOS_REQUEST):  # "help me FIND a petrol pump", "madad karo, ROUTE batao": a request, not an emergency
        return False
    other = [w for w in normalize(text).split() if w not in _SOS_WORDS and w not in _SOS_FILL]
    return len(other) <= L.SOS_SHORT_WORDS


_MSG_VERBS = [w for w in _CALL + _MESSAGE if w not in set(L.norm_list(L.CLOSE_APP_OBJ))]  # "whatsapp" is also an app
_STATEMENT_END = {"है", "hai", "हैं", "hain", "आहे", "ಇದೆ", "था", "थी", "tha", "thi", "is", "was"}
_CLOSE = L.norm_list(L.CLOSE)
_CLOSE_MAPS = L.norm_list(L.CLOSE_MAPS_OBJ)
_CLOSE_APP = L.norm_list(L.CLOSE_APP_OBJ)
_CLOSE_Q = L.norm_list(L.CLOSE_QUESTION)


def close_target(text: str, navigating: bool = False) -> str | None:
    """'maps band karo' / 'exit navigation' / 'मैप बंद करो' -> 'maps'; 'whatsapp band karo' -> 'app'; None otherwise.
    While Maps is guiding, a bare 'band karo' / 'exit' also means Maps. A question ('road band hai kya') never closes."""
    s = normalize(text)
    p = pad(s)
    if not _any(p, _CLOSE) or _any(p, _CLOSE_Q) or "?" in text:
        return None
    if _any(p, _MSG_VERBS):  # "राहुल को बोलो दुकान बंद है": a message, not a command to DriveSafe
        return None
    if s.split()[-1] in _STATEMENT_END:  # "रास्ता बंद है" (the road is closed): a statement, not "close it"
        return None
    if _any(p, _CLOSE_MAPS):
        return "maps"
    if _any(p, _CLOSE_APP):
        return "app"
    if navigating and len(s.split()) <= 3:
        return "maps"
    return None


_NOT_OKAY = L.norm_list(["theek nahi", "thik nahi", "theek nahin", "ठीक नहीं", "ठीक नही", "not ok", "not okay",
                         "not fine", "not alright", "chot lagi", "chot lag gayi", "चोट लगी", "चोट लग गई", "dard",
                         "दर्द", "hurt", "injured", "ಚೆನ್ನಾಗಿಲ್ಲ", "ಸರಿ ಇಲ್ಲ", "ನೋವು", "ನೋವಾಗಿದೆ", "ಗಾಯ", "ಗಾಯ ಆಗಿದೆ"])
_OKAY = L.norm_list(["theek", "thik", "ठीक", "fine", "ok", "okay", "alright", "all good", "sahi", "सही", "bach gaya",
                     "bach gayi", "बच गया", "बच गई", "kuch nahi hua", "kuchh nahi hua", "कुछ नहीं हुआ", "safe",
                     "ಚೆನ್ನಾಗಿದ್ದೀನಿ", "ಚೆನ್ನಾಗಿದ್ದೇನೆ", "ಪರವಾಗಿಲ್ಲ", "ಏನೂ ಆಗಿಲ್ಲ", "ಸರಿ ಇದ್ದೀನಿ", "ಓಕೆ", "chennagiddini",
                     "paravagilla"])


def parse_okay(text: str) -> str | None:
    """Answer to 'आप ठीक हैं?': 'ok' | 'help' | None. 'नहीं, ठीक हूँ' and 'kuch nahi hua' mean OK even though they
    contain a no-word; 'ठीक नहीं हूँ' means help."""
    p = pad(normalize(text))
    if _any(p, _NOT_OKAY):
        return "help"
    if _any(p, _OKAY):
        return "ok"
    yn = parse_yes_no(text)
    return {"yes": "ok", "no": "help", None: None}[yn]


# ---------------- incoming call answers and "who called me?" ----------------
_ANSWER_CALL, _DECLINE_CALL, _LAST_CALL = (L.norm_list(x) for x in (L.ANSWER_CALL, L.DECLINE_CALL, L.LAST_CALL))
_LAST_WHO, _CALL_WORDS = L.norm_list(L.LAST_CALL_WHO), L.norm_list(L.CALL_WORDS)
# speech-to-text writes these in English letters inside Hindi / Marathi ("शेवटचा call कोणाचा होता"): match both
_LOANWORDS = {"call": "कॉल", "calls": "कॉल", "phone": "फोन", "cut": "कट", "missed": "मिस्ड", "miss": "मिस्ड",
              "last": "लास्ट", "kar": "कर", "karo": "करो", "kara": "करा", "hello": "हॅलो"}


def _forms(text: str) -> list[str]:
    """The sentence as heard, and with English loanwords in Devanagari (each padded for whole-word matching)."""
    n = normalize(text)
    mixed = " ".join(_LOANWORDS.get(w, w) for w in n.split())
    return [pad(n)] + ([pad(mixed)] if mixed != n else [])


def incoming_answer(text: str) -> str | None:
    """While the phone rings: 'हॅलो' / 'उठाओ' / 'pick up' = 'yes'; 'काटो' / 'बाद में' / 'cut' = 'no'; else None."""
    forms = _forms(text)
    if any(_any(p, _DECLINE_CALL) for p in forms):
        return "no"
    if any(_any(p, _ANSWER_CALL) for p in forms):
        return "yes"
    return None


def last_call_request(text: str) -> bool:
    """'किसने कॉल किया?', 'missed call kiska tha', 'कोणाचा कॉल आला होता?'"""
    forms = _forms(text)
    if any(_any(p, _LAST_CALL) for p in forms):
        return True
    # "मला शेवटचा call कोणाचा होता?", "call kisne kiya tha": a who / last word together with a call word
    return any(_any(p, _LAST_WHO) and _any(p, _CALL_WORDS) for p in forms)

