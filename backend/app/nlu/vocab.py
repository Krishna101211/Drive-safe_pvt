"""The words DriveSafe expects to hear, used twice for accuracy:

1. keyterms(): before speech-to-text. Sarvam (saaras:v4 "keyterms", max 50) and Whisper (prompt) spell names much
   better when told which words to expect: the rider's saved places, contact names, the city's localities and the
   ride apps. Most-specific first, because the list is capped.
2. correct_places(): after speech-to-text. Indian place names still come back mis-spelled ("सिवाजी नगर",
   "Hinjawadi", "Kothrood"). Each 1-3 word window of the transcript is compared BY SOUND (nlu.names.sound_key, the
   same matcher used for contact names) with the known places and replaced by the canonical spelling, so Google Maps
   gets "Shivajinagar". Only close, long matches are replaced; command words are never touched.
"""
from __future__ import annotations

import re
from difflib import SequenceMatcher

from ..schemas import Profile
from .names import sound_key
from .text import normalize

MAX_TERMS = 50          # Sarvam saaras:v4 limit
MAX_CONTACT_TERMS = 15
MIN_KEY_LEN = 5         # never "correct" short words: too many false matches
MIN_RATIO = 0.84

# Localities riders say most, per city (canonical spelling = what Google Maps searches best).
CITY_PLACES: dict[str, list[str]] = {
    "pune": ["Shivajinagar", "Hinjewadi", "Wakad", "Kothrud", "Baner", "Aundh", "Viman Nagar", "Koregaon Park",
             "Hadapsar", "Kharadi", "Magarpatta", "Swargate", "Deccan", "FC Road", "JM Road", "Pimpri", "Chinchwad",
             "Katraj", "Kondhwa", "Wagholi", "Balewadi", "Pashan", "Bavdhan", "Warje", "Yerawada", "Sinhagad Road",
             "Camp", "Kalyani Nagar", "Pune Station", "Nigdi"],
    "mumbai": ["Andheri", "Bandra", "Dadar", "Borivali", "Powai", "Thane", "Kurla", "Ghatkopar", "Malad", "Goregaon",
               "Juhu", "Colaba", "Lower Parel", "Worli", "Chembur", "Vashi", "Mulund", "Santacruz", "Vile Parle",
               "Kandivali", "Byculla", "Churchgate", "Sion", "Matunga", "Navi Mumbai"],
    "bengaluru": ["Koramangala", "Indiranagar", "Whitefield", "HSR Layout", "Electronic City", "Marathahalli",
                  "Jayanagar", "BTM Layout", "Hebbal", "Yelahanka", "MG Road", "Malleshwaram", "Rajajinagar",
                  "JP Nagar", "Bellandur", "Sarjapur Road", "Banashankari", "Basavanagudi", "Majestic", "KR Puram",
                  "Bannerghatta Road", "Domlur", "Ulsoor", "Hennur", "Yeshwanthpur",
                  # landmarks the demo and riders name
                  "Silk Board", "Orion Mall", "Lalbagh", "Cubbon Park", "Manipal", "Brigade Road", "Commercial Street",
                  "Vidhana Soudha", "Bangalore Palace", "UB City", "Kempegowda", "Phoenix Marketcity", "Tin Factory"],
    "delhi": ["Connaught Place", "Karol Bagh", "Lajpat Nagar", "Saket", "Dwarka", "Rohini", "Chandni Chowk",
              "Nehru Place", "Vasant Kunj", "Hauz Khas", "Noida", "Gurgaon", "Janakpuri", "Laxmi Nagar", "Mayur Vihar",
              "Rajouri Garden", "Pitampura", "Okhla"],
    "hyderabad": ["HITEC City", "Gachibowli", "Madhapur", "Banjara Hills", "Jubilee Hills", "Secunderabad",
                  "Kukatpally", "Ameerpet", "Begumpet", "Charminar", "Kondapur", "Miyapur", "LB Nagar",
                  "Dilsukhnagar", "Mehdipatnam"],
    "nagpur": ["Sitabuldi", "Dharampeth", "Sadar", "Manish Nagar", "Pratap Nagar", "Wardha Road", "Itwari",
               "Mahal", "Civil Lines", "Hingna"],
    "nashik": ["College Road", "Gangapur Road", "Panchavati", "Nashik Road", "Cidco", "Satpur", "Indira Nagar"],
}
CITY_ALIASES: dict[str, str] = {
    "pune": "pune", "पुणे": "pune", "poona": "pune",
    "mumbai": "mumbai", "bombay": "mumbai", "मुंबई": "mumbai", "navi mumbai": "mumbai", "thane": "mumbai",
    "bengaluru": "bengaluru", "bangalore": "bengaluru", "बेंगलुरु": "bengaluru", "बंगलौर": "bengaluru",
    "ಬೆಂಗಳೂರು": "bengaluru",
    "delhi": "delhi", "new delhi": "delhi", "दिल्ली": "delhi", "नई दिल्ली": "delhi",
    "hyderabad": "hyderabad", "हैदराबाद": "hyderabad",
    "nagpur": "nagpur", "नागपुर": "nagpur", "नागपूर": "nagpur",
    "nashik": "nashik", "नाशिक": "nashik", "nasik": "nashik",
}
APPS = ["Uber", "Ola", "Rapido", "Google Maps"]
_DEVANAGARI = re.compile(r"[ऀ-ॿ]")

# Words that are never part of a place name (Hindi, Hinglish, English, Marathi command words and particles).
_STOP = {
    "chalo", "chalna", "jana", "jaana", "hai", "ko", "se", "me", "mein", "par", "pe", "ka", "ki", "ke", "le", "lo",
    "call", "karo", "kar", "message", "bhejo", "bolo", "phone", "lagao", "maps", "kholo", "bike", "car", "nahi",
    "haan", "ha", "go", "to", "take", "the", "a", "via", "and", "please", "near", "nearby", "road",
    "चलो", "चलना", "जाना", "है", "को", "से", "में", "पर", "का", "की", "के", "ले", "लो", "कॉल", "करो", "कर", "मैसेज",
    "भेजो", "बोलो", "फोन", "लगाओ", "नहीं", "हाँ", "मुझे", "बाइक", "कार", "जायचं", "जायचे", "आहे", "ला", "मला", "चल",
    "घेऊन", "नाही", "हो", "पाठव", "लाव", "जवळ", "पास",
}


def city_key(city: str | None) -> str | None:
    c = normalize(city or "")
    return CITY_ALIASES.get(c) or next((v for k, v in CITY_ALIASES.items() if k in c.split() or c.startswith(k)), None)


def known_places(profile: Profile | None) -> list[str]:
    """Saved places + the rider's city localities (all cities if the city is unknown)."""
    saved = [p.name for p in (profile.places if profile else [])]
    ck = city_key(profile.city if profile else None)
    city = CITY_PLACES.get(ck, []) if ck else [p for ps in CITY_PLACES.values() for p in ps]
    return _dedup(saved + city)


def keyterms(profile: Profile | None, extra: list[str] | None = None) -> list[str]:
    """At most 50 expected words for speech-to-text, most specific first."""
    terms: list[str] = list(extra or [])
    if profile:
        terms += [p.name for p in profile.places]
        for c in profile.contacts[:MAX_CONTACT_TERMS]:
            terms.append(c.name)
            terms += c.aliases[:1]
        if profile.city:
            terms.append(profile.city)
        ck = city_key(profile.city)
        terms += CITY_PLACES.get(ck, []) if ck else []
    terms += APPS
    return [t[:64] for t in _dedup(terms)][:MAX_TERMS]


def _dedup(items: list[str]) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for t in items:
        t = (t or "").strip()
        k = normalize(t)
        if t and k not in seen:
            seen.add(k)
            out.append(t)
    return out


def _key(words: list[str]) -> str:
    return "".join(sound_key(w) for w in words)


def correct_places(text: str, places: list[str], keep_script: bool = True) -> tuple[str, list[tuple[str, str]]]:
    """Replace mis-heard place names by their canonical spelling. Returns (text, [(heard, corrected), ...]).
    keep_script=False: a name heard right in Devanagari is also given in Latin letters (the query for Maps)."""
    words = (text or "").split()
    if not words or not places:
        return text, []
    cands = [(p, _key(normalize(p).split())) for p in places]
    cands = [(p, k) for p, k in cands if len(k) >= MIN_KEY_LEN]
    out: list[str] = []
    fixes: list[tuple[str, str]] = []
    i = 0
    while i < len(words):
        done = False
        for w in (3, 2, 1):
            win = words[i:i + w]
            if len(win) < w:
                continue
            norm = [normalize(x) for x in win]
            if any(x in _STOP or not x for x in norm):
                continue
            k = _key(norm)
            if len(k) < MIN_KEY_LEN:
                continue
            best, score = None, 0.0
            for name, ck in cands:
                if abs(len(ck) - len(k)) > 3:
                    continue
                r = 1.0 if ck == k else SequenceMatcher(None, k, ck).ratio()
                if r > score:
                    best, score = name, r
            if keep_script and best and score >= 1.0 and w == 1 and _DEVANAGARI.search(win[0]):
                break  # "शिवाजीनगर" is already right, just in Devanagari: keep the rider's own script
            if best and score >= MIN_RATIO:
                heard = " ".join(win)
                if normalize(heard) != normalize(best):
                    fixes.append((heard, best))
                out.append(best)
                i += w
                done = True
                break
        if not done:
            out.append(words[i])
            i += 1
    return " ".join(out), fixes
