"""Voice-led first-time setup (design O2): language (tap) -> mic -> bike or car (voice) -> city (voice)
-> stay on top (app only) -> "सब तैयार!". Free rules only: no API call is needed to understand these answers.
"""
from __future__ import annotations

from ..nlu import rules
from ..nlu.text import normalize
from ..schemas import SetupAnswer, SetupResult

STEPS = [
    {"id": "language", "input": "tap", "question": {"hi": "नमस्ते! मैं DriveSafe हूँ। हिन्दी, मराठी, ಕನ್ನಡ या English?",
                                                    "en": "Hello! I'm DriveSafe. Hindi, Marathi, Kannada or English?",
                                                    "mr": "नमस्कार! मी DriveSafe. हिंदी, मराठी, ಕನ್ನಡ की English?",
                                                    "kn": "ನಮಸ್ಕಾರ! ನಾನು DriveSafe. ಕನ್ನಡ, ಹಿಂದಿ, ಮರಾಠಿ ಅಥವಾ English?"},
     "chips": [{"value": "hi", "label": "हिन्दी"}, {"value": "mr", "label": "मराठी"}, {"value": "kn", "label": "ಕನ್ನಡ"},
               {"value": "en", "label": "English"}]},
    {"id": "mic", "input": "permission", "question": {"hi": "बोलकर बात करने के लिए माइक चालू कीजिए।",
                                                      "en": "Allow the mic so you can talk to me.",
                                                      "mr": "माझ्याशी बोलण्यासाठी माइक चालू करा.",
                                                      "kn": "ನನ್ನ ಜೊತೆ ಮಾತಾಡೋಕೆ ಮೈಕ್ ಆನ್ ಮಾಡಿ."}},
    {"id": "vehicle", "input": "voice", "question": {"hi": "आप क्या चलाते हैं? बाइक या कार?", "en": "Bike or car?",
                                                     "mr": "तुम्ही काय चालवता? बाईक की कार?",
                                                     "kn": "ನೀವು ಏನು ಓಡಿಸ್ತೀರಾ? ಬೈಕ್ ಅಥವಾ ಕಾರ್?"},
     "chips": [{"value": "bike", "label": "बाइक"}, {"value": "car", "label": "कार"}]},
    {"id": "city", "input": "voice", "question": {"hi": "आप किस शहर में हैं?", "en": "Which city are you in?",
                                                  "mr": "तुम्ही कोणत्या शहरात आहात?", "kn": "ನೀವು ಯಾವ ಊರಲ್ಲಿ ಇದ್ದೀರಾ?"},
     # design A05: seven big cities as buttons, then "दूसरा" (say any other city's name)
     "chips": [{"value": "Pune", "label": "पुणे"}, {"value": "Mumbai", "label": "मुंबई"}, {"value": "Bengaluru", "label": "बेंगलुरु"},
               {"value": "Delhi", "label": "दिल्ली"}, {"value": "Nagpur", "label": "नागपुर"}, {"value": "Hyderabad", "label": "हैदराबाद"},
               {"value": "Nashik", "label": "नाशिक"}, {"value": "other", "label": "दूसरा"}]},
    {"id": "overlay", "input": "permission", "platform": "android",
     "question": {"hi": "Maps और कॉल में भी आपके साथ रहूँ?", "en": "Stay with you on top of Maps and calls?",
                  "mr": "मॅप्स आणि कॉल चालू असतानाही तुमच्यासोबत राहू का?",
                  "kn": "ಮ್ಯಾಪ್ಸ್ ಮತ್ತು ಕಾಲ್ ಮೇಲೂ ನಿಮ್ಮ ಜೊತೆ ಇರಲಾ?"}},
    {"id": "done", "input": "none", "question": {"hi": "सब तैयार! स्विच ऑन कीजिए और 'Orion' बोलकर बात कीजिए।",
                                                 "en": "All set! Switch on and start with 'Orion'.",
                                                 "mr": "सगळं तयार! स्विच चालू करा आणि 'Orion' म्हणून बोला.",
                                                 "kn": "ಎಲ್ಲಾ ರೆಡಿ! ಸ್ವಿಚ್ ಆನ್ ಮಾಡಿ, 'Orion' ಅಂತ ಹೇಳಿ ಮಾತಾಡಿ."}},
]

_LANG = {"hi": ["hi", "hindi", "हिन्दी", "हिंदी"], "mr": ["mr", "marathi", "मराठी", "marathit", "मराठीत"],
         "en": ["en", "english", "इंग्लिश", "अंग्रेज़ी", "अंग्रेजी", "angrezi", "इंग्रजी", "ಇಂಗ್ಲಿಷ್"],
         "kn": ["kn", "kannada", "ಕನ್ನಡ", "कन्नड", "कन्नड़", "ಕನ್ನಡದಲ್ಲಿ"]}
_LANG_LABEL = {"hi": "हिन्दी", "mr": "मराठी", "en": "English", "kn": "ಕನ್ನಡ"}
_VEHICLE = {
    "bike": ["bike", "motorbike", "motorcycle", "scooter", "scooty", "two wheeler", "activa", "बाइक", "स्कूटर", "स्कूटी",
             "मोटरसाइकिल", "दोपहिया", "बाईक", "दुचाकी", "स्कूटर चालवतो", "dupahiya", "duchaki", "ಬೈಕ್", "ಸ್ಕೂಟರ್", "ಸ್ಕೂಟಿ"],
    "car": ["car", "cab", "taxi", "auto", "कार", "कैब", "टैक्सी", "ऑटो", "चारचाकी", "कॅब", "रिक्षा", "charchaki", "ಕಾರ್", "ಕಾರು",
            "ಕ್ಯಾಬ್", "ಆಟೋ"],
}
_VEHICLE_LABEL = {"bike": {"hi": "बाइक", "en": "Bike", "mr": "बाईक", "kn": "ಬೈಕ್"},
                  "car": {"hi": "कार", "en": "Car", "mr": "कार", "kn": "ಕಾರ್"}}
# city -> (Hindi label, other ways people say it)
CITIES: dict[str, tuple[str, list[str]]] = {
    "Pune": ("पुणे", ["pune", "poona", "puna", "पुणे", "पूना"]),
    "Mumbai": ("मुंबई", ["mumbai", "bombay", "मुंबई", "मुम्बई", "बॉम्बे"]),
    "Bengaluru": ("बेंगलुरु", ["bengaluru", "bangalore", "bengalore", "बेंगलुरु", "बैंगलोर", "बेंगलूरु", "ಬೆಂಗಳೂರು", "ಬೆಂಗಳೂರ್"]),
    "Mysuru": ("मैसूर", ["mysuru", "mysore", "मैसूर", "ಮೈಸೂರು"]),
    "Mangaluru": ("मंगलुरु", ["mangaluru", "mangalore", "मंगलौर", "ಮಂಗಳೂರು"]),
    "Hubballi": ("हुबली", ["hubballi", "hubli", "हुबली", "ಹುಬ್ಬಳ್ಳಿ"]),
    "Delhi": ("दिल्ली", ["delhi", "new delhi", "dilli", "दिल्ली", "नई दिल्ली"]),
    "Hyderabad": ("हैदराबाद", ["hyderabad", "हैदराबाद"]),
    "Chennai": ("चेन्नई", ["chennai", "madras", "चेन्नई", "मद्रास"]),
    "Kolkata": ("कोलकाता", ["kolkata", "calcutta", "कोलकाता", "कलकत्ता"]),
    "Ahmedabad": ("अहमदाबाद", ["ahmedabad", "अहमदाबाद"]),
    "Jaipur": ("जयपुर", ["jaipur", "जयपुर"]),
    "Lucknow": ("लखनऊ", ["lucknow", "लखनऊ"]),
    "Nagpur": ("नागपुर", ["nagpur", "नागपुर", "नागपूर"]),
    "Nashik": ("नाशिक", ["nashik", "nasik", "नाशिक"]),
    "Indore": ("इंदौर", ["indore", "इंदौर"]),
    "Patna": ("पटना", ["patna", "पटना"]),
    "Madurai": ("मदुरै", ["madurai", "मदुरै"]),
    "Thane": ("ठाणे", ["thane", "ठाणे"]),
    "Kolhapur": ("कोल्हापुर", ["kolhapur", "कोल्हापुर", "कोल्हापूर"]),
    "Aurangabad": ("छत्रपति संभाजीनगर", ["aurangabad", "औरंगाबाद", "sambhajinagar", "संभाजीनगर", "छत्रपती संभाजीनगर"]),
    "Solapur": ("सोलापुर", ["solapur", "सोलापुर", "सोलापूर"]),
    "Noida": ("नोएडा", ["noida", "नोएडा"]),
    "Gurugram": ("गुरुग्राम", ["gurugram", "gurgaon", "गुरुग्राम", "गुड़गांव"]),
    "Chandigarh": ("चंडीगढ़", ["chandigarh", "चंडीगढ़"]),
    "Surat": ("सूरत", ["surat", "सूरत"]),
}
_OTHER = {"other", "anya", "अन्य", "dusra", "दूसरा", "दुसरं", "इतर", "ಬೇರೆ"}
_RETRY = {"vehicle": {"hi": "बाइक या कार बोलिए।", "en": "Please say bike or car.", "mr": "बाईक की कार, ते सांगा.",
                      "kn": "ಬೈಕ್ ಅಥವಾ ಕಾರ್ ಅಂತ ಹೇಳಿ."},
          "city": {"hi": "शहर का नाम बोलिए।", "en": "Please say the name of your city.", "mr": "शहराचं नाव सांगा.",
                   "kn": "ಊರಿನ ಹೆಸರು ಹೇಳಿ."},
          "language": {"hi": "हिन्दी, मराठी, ಕನ್ನಡ या English चुनिए।", "en": "Please choose Hindi, Marathi, Kannada or English.",
                       "mr": "हिंदी, मराठी, ಕನ್ನಡ की English निवडा.", "kn": "ಕನ್ನಡ, ಹಿಂದಿ, ಮರಾಠಿ ಅಥವಾ English ಆಯ್ಕೆ ಮಾಡಿ."}}


def script(lang: str = "hi", platform: str = "android") -> list[dict]:
    """The setup chat, ready to render: one question per step in the rider's language, plus tap chips."""
    lang = lang if lang in ("en", "mr", "kn") else "hi"
    out = []
    for s in STEPS:
        if s.get("platform") and s["platform"] != platform:
            continue
        out.append({"id": s["id"], "input": s["input"], "question": s["question"][lang],
                    "question_en": s["question"]["en"], "chips": s.get("chips", [])})
    return out


def _has(text: str, words: list[str]) -> bool:
    p = f" {normalize(text)} "
    return any(f" {normalize(w)} " in p for w in words)


def answer(req: SetupAnswer, platform: str = "android") -> SetupResult:
    lang = req.lang if req.lang in ("en", "mr", "kn") else "hi"
    order = [s["id"] for s in script(lang, platform)]
    nxt = lambda step: order[order.index(step) + 1] if step in order and order.index(step) + 1 < len(order) else None  # noqa: E731
    question = {s["id"]: s["question"] for s in script(lang, platform)}
    text = req.text.strip()

    if req.step == "language":
        for code, words in _LANG.items():
            if _has(text, words):  # the next question is asked in the language just chosen
                q_next = {s["id"]: s["question"] for s in script(code, platform)}
                return SetupResult(step="language", ok=True, value=code, label=_LANG_LABEL[code],
                                   reply=q_next.get(nxt("language") or "", ""), next_step=nxt("language"))
    elif req.step == "vehicle":
        for v, words in _VEHICLE.items():
            if _has(text, words):
                return SetupResult(step="vehicle", ok=True, value=v, label=f"{_VEHICLE_LABEL[v][lang]} ✓",
                                   reply=question.get(nxt("vehicle") or "", ""), next_step=nxt("vehicle"))
    elif req.step == "city":
        if normalize(text) not in _OTHER:
            for city, (hi_label, words) in CITIES.items():
                if _has(text, words):
                    return SetupResult(step="city", ok=True, value=city,
                                       label=f"{city if lang in ('en', 'kn') else hi_label} ✓",
                                       reply=question.get(nxt("city") or "", ""), next_step=nxt("city"))
            place = rules.extract_place(text)  # any other town the rider names ("Satara")
            if place and 1 <= len(place.split()) <= 3 and not _has(place, sum((w for w in _VEHICLE.values()), [])):
                name = place.title() if place.isascii() else place
                return SetupResult(step="city", ok=True, value=name, label=f"{name} ✓",
                                   reply=question.get(nxt("city") or "", ""), next_step=nxt("city"))
    return SetupResult(step=req.step, ok=False, reply=_RETRY[req.step][lang], next_step=req.step)
