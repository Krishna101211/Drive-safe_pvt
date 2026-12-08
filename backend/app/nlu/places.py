"""What Google Maps should search for, whatever way the rider said it.

The rider's own words stay on the screen and in DriveSafe's voice ("आस-पास अस्पताल दिखा रहा हूँ"); only the query
sent to Google Maps is made reliable:
  1. kinds of places in every pronunciation and language -> one English word Maps understands everywhere:
     "अस्पताल" / "हॉस्पिटल" / "हस्पताल" / "aspatal" / "दवाखाना" / "ಆಸ್ಪತ್ರೆ" -> "hospital"
  2. the city's localities and landmarks, matched BY SOUND, in Latin letters:
     "कोरमंगला" -> "Koramangala", "सिल्क बोर्ड" -> "Silk Board", "मणिपाल हॉस्पिटल" -> "Manipal hospital"
"""
from __future__ import annotations

from . import vocab
from .text import clean, normalize

# English kind -> how riders say it (Hindi, Hinglish incl. common mispronunciations, Marathi, Kannada)
PLACE_KINDS: dict[str, list[str]] = {
    "hospital": ["hospital", "hospitel", "haspital", "hospitall", "aspatal", "aspataal", "haspatal", "hospitol",
                 "अस्पताल", "हस्पताल", "असपताल", "हॉस्पिटल", "होस्पिटल", "हास्पिटल", "हॉस्पीटल", "दवाखाना", "दवाख़ाना",
                 "रुग्णालय", "इस्पितळ", "ಆಸ್ಪತ್ರೆ", "ಹಾಸ್ಪಿಟಲ್", "ದವಾಖಾನೆ"],
    "clinic": ["clinic", "klinik", "क्लिनिक", "क्लीनिक", "ಕ್ಲಿನಿಕ್"],
    "school": ["school", "skool", "iskool", "ischool", "स्कूल", "इस्कूल", "स्कुल", "विद्यालय", "शाला", "शाळा",
               "ಶಾಲೆ", "ಸ್ಕೂಲ್", "ಸ್ಕೂಲು"],
    "college": ["college", "collage", "kalej", "कॉलेज", "कालेज", "कॉलेज़", "महाविद्यालय", "ಕಾಲೇಜು", "ಕಾಲೇಜ್"],
    "petrol pump": ["petrol pump", "petrol bunk", "petrol station", "petrol pamp", "पेट्रोल पंप", "पेट्रोल पम्प",
                    "पेट्रोल बंक", "ಪೆಟ್ರೋಲ್ ಬಂಕ್", "ಪೆಟ್ರೋಲ್ ಪಂಪ್", "ಬಂಕ್"],
    "ATM": ["atm", "a t m", "एटीएम", "ए टी एम", "ಎಟಿಎಂ", "ಎ ಟಿ ಎಂ"],
    "pharmacy": ["medical store", "medical shop", "medical", "chemist", "pharmacy", "dawai ki dukan", "dawai dukan",
                 "dawa ki dukan", "मेडिकल स्टोर", "मेडिकल शॉप", "मेडिकल", "केमिस्ट", "दवाई की दुकान", "दवाई दुकान",
                 "दवा की दुकान", "दवा दुकान", "फार्मेसी", "औषध दुकान", "ಮೆಡಿಕಲ್ ಶಾಪ್", "ಮೆಡಿಕಲ್ ಸ್ಟೋರ್", "ಮೆಡಿಕಲ್",
                 "ಔಷಧಿ ಅಂಗಡಿ"],
    "police station": ["police station", "police thana", "thana", "पुलिस स्टेशन", "पुलिस थाना", "थाना", "पोलीस स्टेशन",
                       "पोलिस स्टेशन", "ಪೊಲೀಸ್ ಸ್ಟೇಷನ್", "ಪೊಲೀಸ್ ಠಾಣೆ"],
    "bus stand": ["bus stand", "bus stop", "bus adda", "बस स्टैंड", "बस स्टेंड", "बस अड्डा", "बस स्टॉप", "बस स्थानक",
                  "बस स्टँड", "ಬಸ್ ಸ್ಟ್ಯಾಂಡ್", "ಬಸ್ ನಿಲ್ದಾಣ", "ಬಸ್ ಸ್ಟಾಪ್"],
    "railway station": ["railway station", "train station", "रेलवे स्टेशन", "रेल्वे स्टेशन", "ट्रेन स्टेशन",
                        "ರೈಲ್ವೆ ಸ್ಟೇಷನ್", "ರೈಲು ನಿಲ್ದಾಣ"],
    "metro station": ["metro station", "metro", "मेट्रो स्टेशन", "मेट्रो", "ಮೆಟ್ರೋ ಸ್ಟೇಷನ್", "ಮೆಟ್ರೋ"],
    "airport": ["airport", "aeroport", "एयरपोर्ट", "एअरपोर्ट", "हवाई अड्डा", "विमानतळ", "ಏರ್‌ಪೋರ್ಟ್", "ಏರ್ಪೋರ್ಟ್",
                "ವಿಮಾನ ನಿಲ್ದಾಣ"],
    "temple": ["temple", "mandir", "मंदिर", "देऊळ", "ಮಂದಿರ", "ದೇವಸ್ಥಾನ", "ಗುಡಿ"],
    "mosque": ["mosque", "masjid", "मस्जिद", "मशीद", "ಮಸೀದಿ"],
    "church": ["church", "चर्च", "ಚರ್ಚ್"],
    "bank": ["bank", "बैंक", "बँक", "ಬ್ಯಾಂಕ್"],
    "restaurant": ["restaurant", "dhaba", "khana", "रेस्टोरेंट", "रेस्टॉरेंट", "ढाबा", "होटल", "हॉटेल", "ಹೋಟೆಲ್",
                   "ರೆಸ್ಟೋರೆಂಟ್"],
    "public toilet": ["toilet", "washroom", "bathroom", "शौचालय", "टॉयलेट", "ಶೌಚಾಲಯ", "ಟಾಯ್ಲೆಟ್"],
    "puncture repair shop": ["puncture", "puncher", "puncture shop", "पंक्चर", "पंचर", "पंक्चर की दुकान", "पंचर की दुकान",
                             "ಪಂಕ್ಚರ್", "ಪಂಚರ್"],
    "bike repair shop": ["mechanic", "garage", "bike repair", "मैकेनिक", "मेकैनिक", "गैराज", "गॅरेज", "ಮೆಕಾನಿಕ್",
                         "ಗ್ಯಾರೇಜ್"],
    "parking": ["parking", "पार्किंग", "ಪಾರ್ಕಿಂಗ್"],
    "mall": ["mall", "मॉल", "माल", "ಮಾಲ್"],
    "park": ["park", "garden", "पार्क", "बगीचा", "उद्यान", "ಪಾರ್ಕ್", "ಉದ್ಯಾನ"],
}

# Exact spellings of the places riders (and the demo script, docs/DEMO_SCRIPT_BENGALURU.md) name most, so these never
# depend on matching by sound. Canonical = what Google Maps finds best.
PLACE_ALIASES: dict[str, dict[str, list[str]]] = {
    "bengaluru": {
        "Koramangala": ["कोरमंगला", "कोरामंगला", "कोरमंगल", "koramangla", "ಕೋರಮಂಗಲ"],
        "Indiranagar": ["इंदिरानगर", "इंदिरा नगर", "indira nagar", "ಇಂದಿರಾನಗರ"],
        "Whitefield": ["व्हाइटफील्ड", "वाइटफील्ड", "व्हाईटफील्ड", "white field", "ವೈಟ್‌ಫೀಲ್ಡ್", "ವೈಟ್ ಫೀಲ್ಡ್"],
        "Majestic": ["मेजेस्टिक", "मैजेस्टिक", "मजेस्टिक", "majestik", "ಮೆಜೆಸ್ಟಿಕ್"],
        "Silk Board": ["सिल्क बोर्ड", "सिल्कबोर्ड", "silkboard", "ಸಿಲ್ಕ್ ಬೋರ್ಡ್"],
        "Orion Mall": ["ओरायन मॉल", "ओरियन मॉल", "ओरायन माल", "ओरियन माल", "oriyan mall", "ಓರಿಯನ್ ಮಾಲ್"],
        "Lalbagh": ["लालबाग", "लाल बाग", "lal bagh", "ಲಾಲ್‌ಬಾಗ್", "ಲಾಲ್ ಬಾಗ್"],
        "Cubbon Park": ["कब्बन पार्क", "कबन पार्क", "cubban park", "ಕಬ್ಬನ್ ಪಾರ್ಕ್"],
        "Manipal Hospital Old Airport Road": ["मणिपाल हॉस्पिटल", "मनिपाल हॉस्पिटल", "मणिपाल अस्पताल", "manipal hospital",
                                              "ಮಣಿಪಾಲ್ ಆಸ್ಪತ್ರೆ", "ಮಣಿಪಾಲ್ ಹಾಸ್ಪಿಟಲ್"],
        "Kempegowda International Airport": ["बेंगलुरु एयरपोर्ट", "बैंगलोर एयरपोर्ट", "केम्पेगौड़ा एयरपोर्ट",
                                             "bangalore airport", "ಕೆಂಪೇಗೌಡ ಏರ್‌ಪೋರ್ಟ್"],
        "MG Road": ["एमजी रोड", "एम जी रोड", "एमजी रोड", "ಎಂಜಿ ರೋಡ್", "ಎಂ ಜಿ ರೋಡ್"],
        "Electronic City": ["इलेक्ट्रॉनिक सिटी", "इलेक्ट्रोनिक सिटी", "ಎಲೆಕ್ಟ್ರಾನಿಕ್ ಸಿಟಿ"],
        "Hebbal": ["हेब्बल", "हेबल", "ಹೆಬ್ಬಾಳ"],
        "Jayanagar": ["जयनगर", "ಜಯನಗರ"],
        "HSR Layout": ["एचएसआर लेआउट", "एच एस आर लेआउट", "ಎಚ್‌ಎಸ್‌ಆರ್ ಲೇಔಟ್"],
        "Marathahalli": ["मराठाहल्ली", "मारथहल्ली", "ಮಾರತ್ತಹಳ್ಳಿ"],
        "Malleshwaram": ["मल्लेश्वरम", "ಮಲ್ಲೇಶ್ವರಂ"],
    },
}
_ALIASES = {city: sorted(((tuple(normalize(v).split()), canon) for canon, vs in table.items() for v in [canon, *vs]
                          if normalize(v)), key=lambda kv: len(kv[0]), reverse=True)
            for city, table in PLACE_ALIASES.items()}


def _replace(words: list[str], table: list[tuple[tuple[str, ...], str]]) -> list[str]:
    low = [normalize(w) for w in words]
    first = {k[0] for k, _ in table}
    out: list[str] = []
    i = 0
    while i < len(words):
        hit = next(((k, v) for k, v in table if low[i] in first and tuple(low[i:i + len(k)]) == k), None) \
            if low[i] in first else None
        if hit:
            out.append(hit[1])
            i += len(hit[0])
        else:
            out.append(words[i])
            i += 1
    return out


# word tuples, longest first: "पेट्रोल पंप" before "पंप"
_KINDS = sorted(((tuple(normalize(v).split()), k) for k, vs in PLACE_KINDS.items() for v in vs if normalize(v)),
                key=lambda kv: len(kv[0]), reverse=True)


def english_kinds(text: str) -> str:
    """'पास में अस्पताल' -> 'पास में hospital'; other words unchanged (case kept)."""
    return " ".join(_replace(clean(text).split(), _KINDS))


def kind_of(text: str) -> str | None:
    """The English kind when the whole text is just a kind of place ('हॉस्पिटल' -> 'hospital'), else None."""
    e = english_kinds(text)
    return e if e in PLACE_KINDS else None


def maps_query(text: str, city: str | None) -> str:
    """What Google Maps should search: the city's known places in their Latin spelling (exact spellings first, then
    by sound), kinds in English."""
    key = vocab.city_key(city) or ""
    words = _replace(clean(text).split(), _ALIASES.get(key, []))
    fixed, _ = vocab.correct_places(" ".join(words), vocab.CITY_PLACES.get(key, []), keep_script=False)
    return english_kinds(fixed)


# How DriveSafe SAYS each kind in a reply, per language (the rider's own word wins when it is in the reply's script):
# never "आस-पास hospital दिखा रहा हूँ" or "hospital ಮ್ಯಾಪ್‌ನಲ್ಲಿ" in a Hindi / Marathi / Kannada sentence.
LOCAL_NAME: dict[str, dict[str, str]] = {
    "hospital": {"hi": "अस्पताल", "mr": "दवाखाना", "kn": "ಆಸ್ಪತ್ರೆ"},
    "clinic": {"hi": "क्लिनिक", "mr": "क्लिनिक", "kn": "ಕ್ಲಿನಿಕ್"},
    "school": {"hi": "स्कूल", "mr": "शाळा", "kn": "ಶಾಲೆ"},
    "college": {"hi": "कॉलेज", "mr": "कॉलेज", "kn": "ಕಾಲೇಜು"},
    "petrol pump": {"hi": "पेट्रोल पंप", "mr": "पेट्रोल पंप", "kn": "ಪೆಟ್ರೋಲ್ ಬಂಕ್"},
    "ATM": {"hi": "एटीएम", "mr": "एटीएम", "kn": "ಎಟಿಎಂ"},
    "pharmacy": {"hi": "दवाई की दुकान", "mr": "मेडिकल", "kn": "ಮೆಡಿಕಲ್ ಶಾಪ್"},
    "police station": {"hi": "पुलिस स्टेशन", "mr": "पोलीस स्टेशन", "kn": "ಪೊಲೀಸ್ ಸ್ಟೇಷನ್"},
    "bus stand": {"hi": "बस स्टैंड", "mr": "बस स्थानक", "kn": "ಬಸ್ ನಿಲ್ದಾಣ"},
    "railway station": {"hi": "रेलवे स्टेशन", "mr": "रेल्वे स्टेशन", "kn": "ರೈಲು ನಿಲ್ದಾಣ"},
    "metro station": {"hi": "मेट्रो स्टेशन", "mr": "मेट्रो स्टेशन", "kn": "ಮೆಟ್ರೋ ನಿಲ್ದಾಣ"},
    "airport": {"hi": "एयरपोर्ट", "mr": "विमानतळ", "kn": "ಏರ್‌ಪೋರ್ಟ್"},
    "temple": {"hi": "मंदिर", "mr": "मंदिर", "kn": "ದೇವಸ್ಥಾನ"},
    "mosque": {"hi": "मस्जिद", "mr": "मशीद", "kn": "ಮಸೀದಿ"},
    "church": {"hi": "चर्च", "mr": "चर्च", "kn": "ಚರ್ಚ್"},
    "bank": {"hi": "बैंक", "mr": "बँक", "kn": "ಬ್ಯಾಂಕ್"},
    "restaurant": {"hi": "रेस्टोरेंट", "mr": "हॉटेल", "kn": "ಹೋಟೆಲ್"},
    "public toilet": {"hi": "शौचालय", "mr": "शौचालय", "kn": "ಶೌಚಾಲಯ"},
    "puncture repair shop": {"hi": "पंक्चर की दुकान", "mr": "पंक्चरचं दुकान", "kn": "ಪಂಕ್ಚರ್ ಅಂಗಡಿ"},
    "bike repair shop": {"hi": "मैकेनिक", "mr": "मेकॅनिक", "kn": "ಮೆಕಾನಿಕ್"},
    "parking": {"hi": "पार्किंग", "mr": "पार्किंग", "kn": "ಪಾರ್ಕಿಂಗ್"},
    "mall": {"hi": "मॉल", "mr": "मॉल", "kn": "ಮಾಲ್"},
    "park": {"hi": "पार्क", "mr": "उद्यान", "kn": "ಪಾರ್ಕ್"},
}


def _script(text: str) -> str:
    if any("\u0c80" <= ch <= "\u0cff" for ch in text):
        return "kn"
    if any("\u0900" <= ch <= "\u097f" for ch in text):
        return "deva"
    return "latin"


def spoken_kind(query: str, said: str, lang: str) -> str:
    """How a reply in `lang` names what is searched. The rider's own word if it is in the reply's script
    ("हॉस्पिटल" stays "हॉस्पिटल"), else the everyday name ("Hospital" in a Hindi reply -> "अस्पताल"). Not a kind of
    place (a brand, a name): unchanged."""
    kind = kind_of(query) or (query if query in PLACE_KINDS else None)
    if not kind:
        return query
    want = {"en": "latin", "kn": "kn"}.get(lang, "deva")
    if _script(query) == want:  # already in the reply's script ("पंक्चर की दुकान"): keep it as it is
        return query
    words = clean(said).split()
    low = [normalize(w) for w in words]
    for variant in sorted(PLACE_KINDS[kind], key=len, reverse=True):  # the rider's own word, longest first
        v = tuple(normalize(variant).split())
        for i in range(len(low) - len(v) + 1):
            if tuple(low[i:i + len(v)]) == v and _script(variant) == want:
                return " ".join(words[i:i + len(v)])
    if lang == "en":
        return kind
    return LOCAL_NAME.get(kind, {}).get("mr" if lang == "mr" else "kn" if lang == "kn" else "hi", kind)
