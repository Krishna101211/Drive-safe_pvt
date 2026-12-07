"""Word lists for Hindi (Devanagari), Hinglish (Roman Hindi) and English.

Adding a way of saying something = adding words here. All lists are merged across languages,
because riders mix them freely ("customer ke paas le chalo", "कस्टमर तक navigate करो").
"""
from __future__ import annotations

from .text import normalize

END = ["end", "stop", "finish", "exit", "quit", "band", "band karo", "khatam", "khatm",
       "बंद", "खत्म", "ख़त्म", "समाप्त"]
DRIVE = ["drive", "driving", "drive mode", "ड्राइव", "ड्राईव", "draiv"]

CANCEL = ["cancel", "never mind", "nevermind", "stop", "rehne do", "rehne de", "chhodo", "chodo",
          "ruko", "radd", "radd karo", "cancel karo", "रद्द", "कैंसल", "रुको", "छोड़ो", "छोडो", "रहने दो"]

REPEAT = ["repeat", "say again", "once more", "again", "dobara", "dubara", "phir se", "fir se",
          "kya kaha", "kya bola", "दोबारा", "फिर से", "फिरसे", "रिपीट", "क्या कहा", "क्या बोला"]

NAV = ["navigate", "navigation", "navigating", "directions", "direction", "route", "take me",
       "drive to", "go to", "go", "le chalo", "le chalna", "chalo", "chaliye", "chalna", "chalna hai",
       "jana hai", "jaana hai", "jana", "jaana", "jao", "jaao", "pahunchna", "pahuchna", "pahunchao",
       "pahuchao", "rasta", "raasta", "rasta batao", "raasta batao", "raasta dikhao", "rasta dikhao",
       "नेविगेट", "नेविगेशन", "रास्ता", "रूट", "ले चलो", "चलो", "चलिए", "चलें", "चलना", "चलना है",
       "जाना है", "जाना", "जाओ", "पहुँचना", "पहुंचना", "पहुँचाओ", "पहुंचाओ", "लोकेशन", "location"]

CALL = ["call", "phone", "dial", "ring", "कॉल", "काल", "फोन", "फ़ोन", "baat karao", "baat karni",
        "बात करा", "बात कर"]

OPEN = ["open", "launch", "start", "kholo", "khol", "khol do", "chalu", "chalu karo", "shuru karo",
        "खोलो", "खोलिए", "खोल", "ओपन", "चालू", "शुरू करो"]

CUSTOMER = ["customer", "client", "grahak", "custmer", "costumer", "customer ke", "कस्टमर", "ग्राहक",
            "क्लाइंट", "drop", "drop location", "drop point", "delivery location", "delivery address", "ड्रॉप",
            "डिलीवरी लोकेशन"]

WORK_APP = ["delivery app", "work app", "my app", "delivery wala app", "kaam wala app", "डिलीवरी ऐप",
            "डिलीवरी एप", "मेरा ऐप", "मेरा एप", "काम वाला ऐप"]

APP_NAMES: dict[str, list[str]] = {
    "swiggy": ["swiggy", "स्विगी"],
    "zomato": ["zomato", "ज़ोमैटो", "जोमैटो"],
    "uber": ["uber", "उबर"],
    "ola": ["ola", "ओला"],
    "rapido": ["rapido", "रैपिडो", "रेपिडो"],
}

HOME = ["home", "ghar", "gharr", "apne ghar", "mere ghar", "घर", "अपने घर", "मेरे घर"]

# Words that carry no place information. Removed when extracting a destination.
FILLERS = ["to", "the", "a", "an", "my", "me", "please", "plz", "for", "towards", "at", "is", "of", "and",
           # common spellings of "mujhe/hume" in Roman Hindi ("muze swargate jana")
           "instead", "please do", "muze", "muje", "mujhko", "mereko", "humko", "hamko", "hame", "hamein", "lena", "लेना", "kya", "क्या", "lagega", "lagegi", "lagta", "hoga", "hogi", "लगेगा", "लगेगी", "होगा",
           "kaisa", "kaisi", "कैसा", "कैसी", "aage", "आगे", "rasta", "raasta", "रास्ता",
           "now", "near", "want", "i", "i want", "we", "let's", "lets", "can", "you", "drive", "safe",
           "ko", "tak", "ka", "ki", "ke", "se", "mujhe", "hume", "humein", "karo", "kar", "do", "dijiye",
           "kijiye", "hai", "hain", "ab", "abhi", "ji", "jee", "hey", "arre", "are", "bhai", "bhaiya",
           "yaar", "jaldi", "jaldi se", "zara", "jara", "woh", "wo", "vo", "yeh", "ye", "wala", "wale",
           "wali", "paas", "pe", "par", "mein", "me", "hoon", "hu", "na", "location",
           "को", "तक", "का", "की", "के", "से", "मुझे", "हमें", "करो", "कर", "दो", "दीजिए", "कीजिए", "है",
           "हैं", "अब", "अभी", "जी", "हे", "अरे", "भाई", "भैया", "यार", "जल्दी", "ज़रा", "जरा", "वो", "वह",
           "ये", "यह", "वाला", "वाले", "वाली", "पास", "पे", "पर", "में", "हूँ", "हूं", "ना", "लोकेशन",
           "ड्राइव", "सेफ", "batao", "bataiye", "dikhao", "बताओ", "बताइए", "बताना", "दिखाओ", "दिखाइए",
           # position words: "Starbucks ke saamne" -> "Starbucks" is what Maps needs
           "saamne", "samne", "सामने", "peeche", "pichhe", "piche", "पीछे", "opposite", "behind", "next", "beside",
           # thinking noises: never a place
           "hmm", "hm", "umm", "um", "uh", "ah", "oh", "acha", "accha", "achha", "अच्छा", "हम्म", "उम्म"]

# Yes / no for confirmations. "ना" is weak: "चलो ना" means "come on", so it only counts at the start.
YES = ["हाँ", "हां", "हा", "हाँजी", "हांजी", "जी हाँ", "haan", "haa", "han", "ha", "haanji", "hanji",
       "yes", "yeah", "yep", "yup", "sure", "correct", "right", "ok", "okay", "theek", "thik",
       "ठीक", "सही", "sahi", "चलो", "chalo", "बिल्कुल", "bilkul", "jee haan"]
NO_STRONG = ["नहीं", "नही", "nahi", "nahin", "nai", "no", "nope", "galat", "गलत", "mat", "मत", "wrong"]
NO_WEAK = ["ना", "na"]

# ---------- v1 voice search ----------
MAPS = ["maps", "map", "google maps", "google map", "gmaps", "naksha", "मैप", "मैप्स", "गूगल मैप", "गूगल मैप्स",
        "नक्शा"]

# "near me": the rider wants a KIND of place around them (petrol pump, hospital...)
NEARBY = ["near me", "nearby", "nearest", "around me", "close to me", "paas mein", "paas me", "aas paas", "aaspaas",
          "najdeek", "nazdeek", "najdeeki", "sabse paas", "आस पास", "आसपास", "पास में", "नजदीक", "नजदीकी", "सबसे पास"]
SEARCH = ["search", "find", "look for", "dhundo", "dhoondo", "dhundho", "dhoondho", "khojo", "ढूँढो", "ढूंढो",
          "खोजो", "सर्च"]

# How the rider travels. Only these PHRASES are removed from a place ("Swargate bus stand" keeps "bus").
MODE_WORDS: dict[str, list[str]] = {
    "two_wheeler": ["bike", "motorbike", "motorcycle", "scooter", "scooty", "two wheeler", "activa", "बाइक",
                    "मोटरसाइकिल", "स्कूटर", "स्कूटी"],
    "driving": ["car", "cab", "taxi", "auto", "कार", "कैब", "टैक्सी", "ऑटो"],
    "walking": ["walk", "walking", "paidal", "on foot", "पैदल"],
    "transit": ["bus", "metro", "train", "local", "बस", "मेट्रो", "ट्रेन"],
}
MODE_PHRASES = [f"{pre} {w}" for ws in MODE_WORDS.values() for w in ws for pre in ("by", "on", "in")] + \
               [f"{w} {post}" for ws in MODE_WORDS.values() for w in ws for post in ("se", "से", "par", "pe", "पर")] + \
               ["paidal", "पैदल", "walking", "on foot"]

# "from where I am": origin = current location (Google Maps' default)
CURRENT_LOCATION = ["from current location", "from my location", "from here", "current location se",
                    "current location", "my current location", "my location", "yahan se", "yahin se", "idhar se",
                    "meri location se", "यहाँ से", "यहां से", "यहीं से", "मेरी लोकेशन से", "करंट लोकेशन से",
                    "करंट लोकेशन"]

GREETING = ["hello", "hi", "hey", "namaste", "namaskar", "helo", "हेलो", "हाय", "नमस्ते", "नमस्कार"]

# ---------- several instructions in one sentence ----------
# Split points between instructions: "open maps AND show route to Hinjewadi", "pehle Baner PHIR Hinjewadi"
CONNECTORS = ["and then", "and", "then", "after that", "aur", "aur phir", "phir", "fir", "uske baad", "iske baad",
              "और", "और फिर", "फिर", "उसके बाद", "इसके बाद", "pehle", "पहले", "first"]
# "Hinjewadi via Baner" / "Baner hote hue Hinjewadi": the part after VIA / before HOTE HUE is a stop on the way
VIA = ["via", "through", "hote hue", "hokar", "होते हुए", "होकर"]
# ---------- v2: messages (Telegram, SMS fallback) ----------
MESSAGE = ["message", "msg", "text", "telegram", "whatsapp", "tell", "inform", "bolo", "bol do", "bata do", "batao ki", "keh do",
           "kah do", "message bhejo", "message karo", "msg karo", "मैसेज", "टेलीग्राम", "बोलो", "बोल दो", "बता दो",
           "कह दो", "मैसेज भेजो", "मैसेज करो"]

# ---------- the order (demo now; real orders in v3) ----------
PICKUP = ["pickup", "pick up", "pickup location", "pickup point", "restaurant", "store", "पिकअप", "रेस्टोरेंट"]
# "drop" = the customer of the current order (see CUSTOMER)
DROP = ["drop", "drop location", "drop point", "delivery location", "delivery address", "ड्रॉप", "डिलीवरी लोकेशन"]

# ---------- change the route mid-ride ----------
CHANGE = ["destination badlo", "destination change", "change destination", "change the destination", "change route",
          "route badlo", "route change karo", "rasta badlo", "raasta badlo", "jagah badlo", "dusri jagah",
          "new destination", "मंजिल बदलो", "रास्ता बदलो", "जगह बदलो", "दूसरी जगह", "डेस्टिनेशन बदलो"]

# ---------- show a place on the map (no navigation) ----------
SHOW = ["kahan hai", "kaha hai", "kidhar hai", "where is", "show me", "dikhao", "dikhaao", "map pe dikhao",
        "map par dikhao", "कहाँ है", "कहां है", "किधर है", "दिखाओ", "दिखाइए", "मैप पर दिखाओ"]

# ---------- traffic / how far / avoid ----------
TRAFFIC = ["traffic", "jam", "traffic jam", "ट्रैफिक", "ट्रैफ़िक", "जाम"]
ETA = ["kitna door", "kitni door", "kitna dur", "kitni dur", "kitna time", "kitni der", "kitna samay", "kitne minute",
       "how far", "how long", "distance", "kab tak pahunch", "कितना दूर", "कितनी दूर", "कितना टाइम", "कितना समय",
       "कितनी देर", "कितने मिनट"]
AVOID_TOLLS = ["toll mat lena", "toll mat lo", "toll avoid karo", "toll avoid", "avoid toll", "avoid tolls",
               "without toll", "bina toll", "no toll", "no tolls", "toll free", "toll nahi", "toll wala nahi",
               "टोल मत लेना", "टोल मत लो", "बिना टोल", "टोल नहीं", "टोल अवॉइड"]
AVOID_HIGHWAYS = ["highway mat lena", "highway mat lo", "highway avoid karo", "highway avoid", "avoid highway",
                  "avoid highways", "without highway", "bina highway", "no highway", "highway nahi",
                  "हाईवे मत लेना", "हाईवे मत लो", "बिना हाईवे", "हाईवे नहीं"]

# "raste mein petrol pump": a KIND of place to stop at on the way (becomes a stop, not the destination)
ON_THE_WAY = ["raste mein", "raste me", "raste main", "on the way", "on my way", "beech mein", "रास्ते में", "बीच में"]
# Words that only describe what to show, never part of a place
DISPLAY = ["show", "show me", "the route", "route to", "towards", "toward", "ki taraf", "ki or", "की तरफ", "की ओर",
           "dikha", "dikha do", "दिखा", "दिखा दो", "raste mein", "raste me", "on the way", "रास्ते में", "beech mein",
           "बीच में", "ruk", "rukna", "रुकना"]

# The assistant's name: "Orion, Aai ko call karo". Every way speech-to-text writes it in Latin, Devanagari and Kannada
# letters ("O Ryan", "ओरायन", "ಓರಿಯನ್"), longest first in use. "Orion Mall" (Bengaluru) is a PLACE: see rules.strip_wake.
ORION = ["orion", "oriyan", "oriyon", "orian", "orien", "oreon", "orean", "oraiyan", "orayan", "o ryan", "oh ryan", "o rion", "o rayan",
         "ऑरियन", "ऑरायन", "ಆರಿಯನ್",
         "orions", "ओरायन", "ओरियन", "ओरिओन", "ओरीयन", "ओरिअन", "ओरियॉन", "ओरायॅन", "ओरीऑन", "ओ रायन", "ओ रियन",
         "ओरॉयन", "ओराईन", "ಓರಿಯನ್", "ಒರಿಯನ್", "ಓರಾಯನ್", "ಒರಾಯನ್", "ಓರಿಯಾನ್", "ಓರಿಯೋನ್", "ಓ ರಾಯನ್", "ಓರಾಯ್ನ್"]
WAKE = [f"{pre} {o}" for pre in ("hey", "hi", "ok", "okay", "हे", "हाय", "ओके", "ಹೇ", "ಹಾಯ್", "ಓಕೆ") for o in ORION] + ORION + [
    "hey drive safe", "hey drivesafe", "hi drive safe", "हे ड्राइव सेफ", "हे ड्राइवसेफ", "हे ड्राईव सेफ", "हे ड्राइव सेव",
    "hey drive save"]
# right after the name these make it a place: "Orion Mall", "Orion Avenue", "ओरायन मॉलला", "ಓರಿಯನ್ ಮಾಲ್‌ಗೆ" (a word that
# STARTS with mall / मॉल / ಮಾಲ್, so Marathi and Kannada endings still count); before it: "Brigade Orion"
ORION_PLACE_NEXT = ["avenue", "east", "एवेन्यू", "ಅವೆನ್ಯೂ"]
ORION_PLACE_NEXT_START = ["mall", "maal", "मॉल", "माल", "मोल", "ಮಾಲ್", "ಮಾಲ"]
ORION_PLACE_BEFORE = ["brigade", "ब्रिगेड", "ಬ್ರಿಗೇಡ್"]
# said around the name, never a command: "arre Orion suno", "Orion ji", "ಓರಿಯನ್ ಗುರು"
WAKE_FILLERS = ["ji", "jee", "जी", "bhai", "भाई", "please", "plz", "sun", "suno", "सुन", "सुनो", "arre", "are", "अरे", "ऐ", "oye",
                "ओए", "yaar", "यार", "hey", "हे", "ಹೇ", "ok", "okay", "ओके", "ಗುರು", "ಅಣ್ಣ", "ಕೇಳು", "ಕೇಳಿ", "ರೀ", "ऐका", "ऐक"]

# Transcripts that speech models invent from noise or silence. Treated as "heard nothing".
HALLUCINATIONS = {"thank you", "thanks for watching", "thank you for watching", "you", "bye", "subscribe",
                  "धन्यवाद", "शुक्रिया", "सब्सक्राइब", "please subscribe", "music"}


def norm_list(words: list[str]) -> list[str]:
    return sorted({normalize(w) for w in words if normalize(w)}, key=len, reverse=True)

# v3: book a ride. The cab app opens with the drop filled in; the rider taps Confirm in that app.
RIDE = ["cab", "cabs", "taxi", "कैब", "टैक्सी", "ride book", "book a ride", "book ride", "book a cab", "book cab",
        "cab book", "cab bulao", "cab bula do", "taxi bulao", "auto book", "auto bulao", "auto bula do", "ऑटो बुक",
        "ऑटो बुलाओ", "कैब बुक", "कैब बुलाओ", "गाड़ी बुक", "गाड़ी बुलाओ", "gaadi book", "gadi book", "ride",
        "uber", "उबर", "ola", "ओला", "rapido", "रैपिडो", "रेपिडो", "book karo", "बुक करो", "book kar do", "बुक कर दो"]
RIDE_APPS = {"uber": ["uber", "उबर"], "ola": ["ola", "ओला"], "rapido": ["rapido", "रैपिडो", "रेपिडो"]}

# ---------- safety: SOS, crash check, emergency contacts ----------
# Said in a panic, so short and many spellings. "help"/"accident" alone are NOT here: "mujhe help chahiye" and
# "aage accident hai kya" are ordinary sentences. A wrong match is still safe: the rider can say "ना" to stop it.
SOS = ["emergency", "sos", "s o s", "bachao", "bachao mujhe", "mujhe bachao", "help me", "help karo", "madad",
       "madad karo", "meri madad", "accident ho gaya", "accident hua", "mera accident", "gir gaya", "gir gayi",
       "ambulance", "इमरजेंसी", "एमरजेंसी", "आपातकाल", "बचाओ", "मदद", "मदद करो", "हेल्प मी", "हेल्प करो",
       "एक्सीडेंट हो गया", "एक्सीडेंट हुआ", "गिर गया", "गिर गई", "एम्बुलेंस", "एंबुलेंस",
       "i need help", "need help", "send help", "call for help", "get help"]
# "Mummy ko emergency contact banao": names the people SOS calls. Checked BEFORE SOS (it contains "emergency").
EMERGENCY_CONTACT = ["emergency contact", "emergency contacts", "emergency number", "emergency wala contact",
                     "sos contact", "sos number", "इमरजेंसी कॉन्टैक्ट", "इमरजेंसी कांटेक्ट", "इमरजेंसी कॉन्टेक्ट",
                     "इमरजेंसी नंबर", "एमरजेंसी कॉन्टैक्ट", "एमरजेंसी कांटेक्ट", "एमरजेंसी नंबर"]
EMERGENCY_CONTACT_GLUE = ["banao", "bana", "bana do", "add", "save", "set", "rakho", "rakh", "make", "as", "mera",
                          "meri", "mere", "number", "contact", "contacts", "emergency", "sos", "karo", "kar",
                          "बनाओ", "बना", "बना दो", "जोड़ो", "जोड़", "सेव", "रखो", "रख", "मेरा", "मेरी", "मेरे", "नंबर",
                          "कॉन्टैक्ट", "कांटेक्ट", "कॉन्टेक्ट", "इमरजेंसी", "एमरजेंसी", "ऐड", "एड"]


# ================= Marathi (मराठी) =================
# Spoken Marathi, in Devanagari and in Roman letters (speech engines and riders write both). Marathi joins the
# ending to the word ("राहुलला", "शिवाजीनगरला"); the full forms riders use most are listed here, and rules.py /
# names.py also strip the common endings (ला, कडे, पर्यंत, पासून...) where a name or place is expected.
MR_WORDS: dict[str, list[str]] = {
    "END": ["बंद कर", "बंद करा", "संपव", "band kar"],
    "DRIVE": ["ड्राइव्ह", "ड्रायव्ह", "ड्राइव्ह मोड"],
    "CANCEL": ["रद्द कर", "रद्द करा", "राहू दे", "राहूदे", "राहू द्या", "जाऊ दे", "जाऊदे", "थांब", "थांबा",
               "rahu de", "jau de", "radd kar", "thamb", "thamba"],
    "REPEAT": ["पुन्हा सांग", "पुन्हा सांगा", "परत सांग", "परत सांगा", "पुन्हा बोल", "परत बोल", "काय म्हणालास",
               "काय म्हणालात", "काय म्हणाला", "काय बोललास", "punha sang", "parat sang", "kay mhanalas"],
    "NAV": ["जायचं", "जायचंय", "जायचे", "जायचय", "जायचा", "जायचं आहे", "जायचे आहे", "जायचा आहे", "घेऊन चल",
            "घेऊन चला", "घेउन चल", "चल", "चला", "जाऊया", "जाऊ या", "जा", "रस्ता दाखव", "रस्ता दाखवा", "पोहोचव",
            "पोचव", "पोहोचायचं", "पोहोचायचे",
            # "मला स्टेशनला सोडा" = drop me at the station (NOT cancel)
            "सोड", "सोडा", "सोडून ये", "सोडून या", "sod", "soda", "jaycha", "jaaycha", "jaychay", "jaycha ahe",
            "jaycha aahe", "gheun chal", "ghevun chal", "chal", "chala", "jauya", "rasta dakhav"],
    "CALL": ["फोन लाव", "फोन लावा", "कॉल कर", "कॉल करा", "कॉल लाव", "phone lav", "phone lava", "call kar"],
    "OPEN": ["उघड", "उघडा", "चालू कर", "चालू करा", "सुरू कर", "सुरू करा", "ughad", "ughda", "chalu kar"],
    "CUSTOMER": ["कस्टमरला", "कस्टमरकडे", "कस्टमरचा", "ग्राहकाला", "ग्राहकाकडे", "customerla", "customer la",
                 "customerkade"],
    "HOME": ["घरी", "घराकडे", "माझ्या घरी", "आपल्या घरी", "ghari", "gharakade"],
    "FILLERS": ["मला", "आम्हाला", "आपल्याला", "आहे", "आहेत", "ला", "ना", "रे", "गा", "बघ", "बघा", "जरा", "लवकर",
                "कडे", "पर्यंत", "पाशी", "वर", "मध्ये", "मधे", "चा", "ची", "चे", "च्या", "चं", "तिकडे", "प्लीज", "आता",
                "दाखव", "दाखवा", "भाऊ", "दादा", "ताई", "माझा", "माझी", "माझे", "समोर", "मागे", "शेजारी",
                "mala", "amhala", "aahe", "ahe", "la", "kade", "paryant", "jara", "lavkar", "bagh", "dakhav", "dada",
                "bhau", "tai", "aata"],
    "YES": ["हो", "होय", "हो ना", "हो हो", "चालेल", "ठीक आहे", "बरोबर", "हो कर", "हो करा", "नक्की", "ho", "hoy",
            "chalel", "barobar", "thik aahe", "theek aahe", "nakki"],
    "NO_STRONG": ["नाही", "नाय", "नको", "नको रे", "चूक", "चुकीचं", "nahi", "naahi", "nay", "nako", "chuk"],
    "MAPS": ["मॅप", "मॅप्स", "गूगल मॅप", "गूगल मॅप्स", "नकाशा"],
    "NEARBY": ["जवळ", "जवळपास", "जवळचा", "जवळची", "जवळचे", "जवळच्या", "आसपास", "javal", "javalcha", "javalpas"],
    "SEARCH": ["शोध", "शोधा", "शोधून दे", "शोधून द्या", "shodh", "shodha"],
    "SHOW": ["कुठे आहे", "कुठंय", "कुठे", "kuthe aahe", "kuthe ahe", "kuthay"],
    "ETA": ["किती लांब", "किती दूर", "किती वेळ", "किती मिनिटं", "किती अंतर", "kiti lamb", "kiti vel", "kiti antar"],
    "TRAFFIC": ["ट्रॅफिक", "ट्राफिक", "गर्दी"],
    "CHANGE": ["रस्ता बदल", "ठिकाण बदल", "जागा बदल", "दुसरीकडे", "दुसऱ्या ठिकाणी", "rasta badal", "thikan badal"],
    "CONNECTORS": ["आणि", "आणि मग", "मग", "नंतर", "त्यानंतर", "आधी", "aani", "mag", "nantar"],
    "VIA": ["मार्गे", "मधून", "होऊन", "marge"],
    "MESSAGE": ["सांग", "सांगा", "कळव", "कळवा", "मेसेज पाठव", "मेसेज पाठवा", "मेसेज कर", "sang", "sanga", "kalav",
                "message pathav", "message kar"],
    "CURRENT_LOCATION": ["इथून", "इथूनच", "इकडून", "माझ्या लोकेशनपासून", "ithun", "ikdun"],
    "GREETING": ["नमस्कार", "राम राम", "हॅलो"],
    "ON_THE_WAY": ["रस्त्यात", "वाटेत", "रस्त्यावर", "vatet"],
    "AVOID_TOLLS": ["टोल नको", "टोल टाळ", "टोल टाळा", "टोल शिवाय", "toll nako"],
    "AVOID_HIGHWAYS": ["हायवे नको", "हायवे टाळ", "हायवे टाळा", "highway nako"],
    "RIDE": ["कॅब", "टॅक्सी", "रिक्षा", "कॅब बुक कर", "कॅब बोलव", "रिक्षा बोलव", "गाडी बुक कर", "गाडी बोलव",
             "cab bolav", "riksha"],
}
# "बाईकने", "कारने", "चालत": how the rider travels, in Marathi (one word, ending joined)
MR_MODE_PHRASES: dict[str, list[str]] = {
    "two_wheeler": ["बाईकने", "बाइकने", "बाईक ने", "बाईकवर", "स्कूटीने", "गाडीवर", "bikene", "bike ne"],
    "driving": ["कारने", "कार ने", "गाडीने", "रिक्षाने", "carne", "car ne"],
    "walking": ["चालत", "पायी", "chalat"],
    "transit": ["बसने", "मेट्रोने", "ट्रेनने", "बस ने", "busne"],
}
for _name, _words in MR_WORDS.items():
    globals()[_name].extend(_words)
MODE_PHRASES += [w for ws in MR_MODE_PHRASES.values() for w in ws]
RIDE_APPS["ola"] += ["ओला"]
HOME[:] = list(dict.fromkeys(HOME))

# Marathi emergency words ("मला वाचवा", "अपघात झाला") and "Aai la emergency contact banav"
SOS += ["वाचवा", "मला वाचवा", "मदत", "मदत करा", "मला मदत करा", "अपघात झाला", "अपघात", "पडलो", "पडले", "vachva", "madat",
        "madat kara", "apghat zala", "इमर्जन्सी", "इमर्जन्सी आहे"]
EMERGENCY_CONTACT += ["इमर्जन्सी कॉन्टॅक्ट", "इमर्जन्सी नंबर", "इमरजन्सी कॉन्टॅक्ट"]
EMERGENCY_CONTACT_GLUE += ["बनव", "बनवा", "ठेव", "ठेवा", "कर", "करा", "माझा", "माझी", "कॉन्टॅक्ट", "इमर्जन्सी", "banav", "thev"]

# ---------- incoming call: what people actually say when the phone rings ----------
# "hello" picks up a call in India ("हॅलो", "हेलो"); "उठाओ / उचल" = pick it up; "काटो / कट कर / बाद में" = not now.
ANSWER_CALL = ["hello", "helo", "hallo", "हैलो", "हेलो", "हॅलो", "हलो", "uthao", "utha lo", "utha", "उठाओ", "उठा लो", "उठा",
               "उठाइए", "pick up", "pick", "answer", "receive", "उचल", "उचला", "उचलून घे", "uchal", "उचलू", "बात करो", "baat karo",
               # Marathi "हो" = yes; "बोलतो" = I'll talk; "उचल ना"
               "हो", "ho", "बोलतो", "बोलते", "उचल ना", "receive कर", "रिसीव"]
DECLINE_CALL = ["kaato", "kato", "kaat do", "cut", "cut karo", "cut kar", "काटो", "काट दो", "कट करो", "कट कर", "कट", "reject",
                "decline", "baad mein", "bad me", "बाद में", "नंतर", "nantar", "busy", "बिज़ी", "बिजी", "नको उचलू",
                # cut it / hang it up / don't pick up (Hindi "रख दो", Marathi "ठेव", "उचलू नको", "कट करा")
                "काट", "काट कर", "काट दे", "कट करा", "कट कर दो", "कॉल कट", "काटून टाक", "रख दो", "रखो", "मत उठाओ", "नहीं उठाना",
                "ठेव", "ठेवून दे", "फोन ठेव", "उचलू नको", "नको", "nako", "uchlu nako", "नंतर बोलतो", "नंतर बोलते",
                "बाद में बात", "ignore", "silent", "reject कर"]
# "who called me?" / "last missed call": the phone reads its call log, DriveSafe says who (or "unknown number")
LAST_CALL = ["kisne call kiya", "kisne phone kiya", "kiska call tha", "kiska call aaya", "kiska phone tha", "missed call",
             "missed calls", "last call", "who called", "who called me", "recent call", "recent calls",
             "किसने कॉल किया", "किसने फोन किया", "किसका कॉल था", "किसका कॉल आया", "किसका फोन था", "मिस्ड कॉल", "मिस कॉल",
             "आखिरी कॉल", "लास्ट कॉल", "कोणाचा कॉल आला", "कोणाचा कॉल होता", "कोणी कॉल केला", "कोणाचा फोन आला",
             "शेवटचा कॉल", "konacha call", "kona cha call", "कोणाचा कॉल", "कोणी फोन केला", "कोणाचा मिस्ड कॉल",
             "शेवटचा फोन", "आखिरी फोन", "किसका मिस्ड कॉल", "last missed call"]
# "who" words and "call" words: "<who> ... <call>" in any order is also "who called me?"
LAST_CALL_WHO = ["किसने", "किसका", "किसकी", "किसके", "कोणाचा", "कोणाची", "कोणाचे", "कोणी", "who", "kisne", "kiska",
                 "konacha", "koni", "शेवटचा", "शेवटची", "आखिरी", "last", "लास्ट"]
CALL_WORDS = ["कॉल", "call", "फोन", "phone", "मिस्ड", "missed", "मिस्ड कॉल"]



# ---------------- Kannada (kn): Bengaluru riders ----------------
# Everyday spoken Kannada with the English words riders use (ಕಾಲ್, ಮೆಸೇಜ್, ಮ್ಯಾಪ್), plus Kanglish in Latin letters.
# Kannada joins endings to places ("ಕೋರಮಂಗಲಕ್ಕೆ", "ಸ್ಟೇಷನ್‌ಗೆ"): rules.strip_kn_ending removes them.
KN_WORDS: dict[str, list[str]] = {
    "END": ["ಡ್ರೈವ್ ನಿಲ್ಲಿಸು", "ಬಂದ್ ಮಾಡು", "ಬಂದ್ ಮಾಡಿ"],
    "CANCEL": ["ಬೇಡ ಬಿಡು", "ಬಿಡು", "ಬಿಡಿ", "ಕ್ಯಾನ್ಸಲ್", "ಕ್ಯಾನ್ಸಲ್ ಮಾಡು", "ನಿಲ್ಲು", "bidu", "beda bidu", "cancel maadu"],
    "REPEAT": ["ಮತ್ತೆ ಹೇಳು", "ಮತ್ತೆ ಹೇಳಿ", "ಇನ್ನೊಮ್ಮೆ ಹೇಳು", "ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ", "ಏನು ಹೇಳಿದೆ", "ಏನಂದೆ", "matte helu",
               "innomme helu"],
    "NAV": ["ಹೋಗಬೇಕು", "ಹೋಗ್ಬೇಕು", "ಹೋಗಬೇಕಿದೆ", "ಹೋಗೋಣ", "ಹೋಗೋಣ ಬಾ", "ಕರೆದುಕೊಂಡು ಹೋಗು", "ಕರ್ಕೊಂಡು ಹೋಗು", "ಕರ್ಕೊಂಡ್ ಹೋಗು",
            "ದಾರಿ ತೋರಿಸು", "ದಾರಿ ತೋರಿಸಿ", "ಹೋಗು", "ಹೋಗಿ", "ನ್ಯಾವಿಗೇಟ್", "ನ್ಯಾವಿಗೇಟ್ ಮಾಡು", "ದಾರಿ", "ರೂಟ್", "ತಲುಪಿಸು",
            "ಲೊಕೇಶನ್", "hogbeku", "hogabeku", "hogona", "karkondu hogu", "daari torisu", "hogu"],
    "CALL": ["ಕಾಲ್ ಮಾಡು", "ಕಾಲ್ ಮಾಡಿ", "ಫೋನ್ ಮಾಡು", "ಫೋನ್ ಮಾಡಿ", "ಕರೆ ಮಾಡು", "ಕರೆ ಮಾಡಿ", "ಕಾಲ್", "ಫೋನ್", "call maadu",
             "call madu", "call maadi", "phone maadu"],
    "OPEN": ["ತೆರೆ", "ತೆರೆಯಿರಿ", "ತೆಗಿ", "ಓಪನ್ ಮಾಡು", "ಓಪನ್ ಮಾಡಿ", "ಆನ್ ಮಾಡು", "open maadu"],
    "CUSTOMER": ["ಕಸ್ಟಮರ್", "ಕಸ್ಟಮರ್ಗೆ", "ಕಸ್ಟಮರ್ ಹತ್ರ", "ಗ್ರಾಹಕ", "ಗ್ರಾಹಕರಿಗೆ", "customerge"],
    "HOME": ["ಮನೆ", "ಮನೆಗೆ", "ನಮ್ಮ ಮನೆಗೆ", "ನನ್ನ ಮನೆಗೆ", "mane", "manege"],
    "FILLERS": ["ನನಗೆ", "ನಂಗೆ", "ಗೆ", "ಕ್ಕೆ", "ಅಲ್ಲಿಗೆ", "ಸ್ವಲ್ಪ", "ಬೇಗ", "ಪ್ಲೀಸ್", "ಈಗ", "ಅಣ್ಣ", "ಗುರು", "ಮಗ", "ಸರ್",
                "ಮೇಡಂ", "ನಮ್ಮ", "ನನ್ನ", "ಕಡೆಗೆ", "ಕಡೆ", "ವರೆಗೆ", "ತನಕ", "ಇದೆ", "ಅಂತ", "ಬಾ", "ಮಾಡು", "ಮಾಡಿ",
                "nange", "swalpa", "bega", "guru", "anna", "eega", "kade", "maadu", "maadi"],
    "YES": ["ಹೌದು", "ಹೂಂ", "ಹೂ", "ಹಾ", "ಹಾಂ", "ಸರಿ", "ಓಕೆ", "ಆಯ್ತು", "ಹೌದು ಮಾಡು", "ಸರಿ ಮಾಡು", "houdu", "haudu",
            "sari", "aytu", "aaytu", "hoon"],
    "NO_STRONG": ["ಬೇಡ", "ಬೇಡಾ", "ಇಲ್ಲ", "ಇಲ್ಲಾ", "ಬೇಡ ಬಿಡು", "ತಪ್ಪು", "beda", "illa"],
    "MAPS": ["ಮ್ಯಾಪ್", "ಮ್ಯಾಪ್ಸ್", "ಗೂಗಲ್ ಮ್ಯಾಪ್", "ಗೂಗಲ್ ಮ್ಯಾಪ್ಸ್", "ನಕ್ಷೆ"],
    "NEARBY": ["ಹತ್ತಿರ", "ಹತ್ರ", "ಹತ್ತಿರದ", "ಹತ್ರದ", "ಪಕ್ಕದ", "ಪಕ್ಕ", "hattira", "hatra"],
    "SEARCH": ["ಹುಡುಕು", "ಹುಡುಕಿ", "ಹುಡುಕಿ ಕೊಡು", "hudku", "huduku"],
    "SHOW": ["ಎಲ್ಲಿದೆ", "ಎಲ್ಲಿ ಇದೆ", "ಎಲ್ಲಿ", "ellide", "elli"],
    "ETA": ["ಎಷ್ಟು ದೂರ", "ಎಷ್ಟು ಹೊತ್ತು", "ಎಷ್ಟು ಟೈಮ್", "ಎಷ್ಟು ನಿಮಿಷ", "eshtu doora", "eshtu time"],
    "TRAFFIC": ["ಟ್ರಾಫಿಕ್", "ರಶ್", "ಜಾಮ್"],
    "CHANGE": ["ದಾರಿ ಬದಲಿಸು", "ಜಾಗ ಬದಲಿಸು", "ಬೇರೆ ಕಡೆ", "ಬೇರೆ ಜಾಗ"],
    "CONNECTORS": ["ಮತ್ತು", "ಆಮೇಲೆ", "ನಂತರ", "ಮೊದಲು", "matte", "amele"],
    "VIA": ["ಮೂಲಕ", "ಮಾರ್ಗವಾಗಿ", "mulaka"],
    "MESSAGE": ["ಮೆಸೇಜ್ ಕಳಿಸು", "ಮೆಸೇಜ್ ಕಳುಹಿಸು", "ಮೆಸೇಜ್ ಮಾಡು", "ಮೆಸೇಜ್ ಮಾಡಿ", "ತಿಳಿಸು", "message kalisu", "message maadu"],
    "CURRENT_LOCATION": ["ಇಲ್ಲಿಂದ", "ಇಲ್ಲಿಂದಲೇ", "illinda"],
    "GREETING": ["ನಮಸ್ಕಾರ", "ನಮಸ್ತೆ", "ಹಲೋ"],
    "ON_THE_WAY": ["ದಾರಿಯಲ್ಲಿ", "ದಾರೀಲಿ", "ದಾರಿ ಮಧ್ಯ"],
    "AVOID_TOLLS": ["ಟೋಲ್ ಬೇಡ", "ಟೋಲ್ ಇಲ್ಲದ", "toll beda"],
    "AVOID_HIGHWAYS": ["ಹೈವೇ ಬೇಡ", "highway beda"],
    "RIDE": ["ಕ್ಯಾಬ್", "ಟ್ಯಾಕ್ಸಿ", "ಆಟೋ", "ಕ್ಯಾಬ್ ಬುಕ್ ಮಾಡು", "ಆಟೋ ಬುಕ್ ಮಾಡು", "ಆಟೋ ಕರೆ", "ಕ್ಯಾಬ್ ಕರೆ"],
}
KN_MODE_PHRASES: dict[str, list[str]] = {
    "two_wheeler": ["ಬೈಕ್‌ನಲ್ಲಿ", "ಬೈಕಲ್ಲಿ", "ಬೈಕ್ ಅಲ್ಲಿ", "ಸ್ಕೂಟರ್‌ನಲ್ಲಿ", "ಸ್ಕೂಟಿಯಲ್ಲಿ", "bikenalli", "bikalli"],
    "driving": ["ಕಾರ್‌ನಲ್ಲಿ", "ಕಾರಲ್ಲಿ", "ಕಾರ್ ಅಲ್ಲಿ", "ಆಟೋದಲ್ಲಿ", "carnalli", "caralli"],
    "walking": ["ನಡ್ಕೊಂಡು", "ನಡೆದುಕೊಂಡು", "ನಡೆದು", "nadkondu"],
    "transit": ["ಬಸ್ಸಲ್ಲಿ", "ಬಸ್‌ನಲ್ಲಿ", "ಮೆಟ್ರೋದಲ್ಲಿ", "ಮೆಟ್ರೋ ಅಲ್ಲಿ", "metroalli"],
}
for _name, _words in KN_WORDS.items():
    globals()[_name].extend(_words)
MODE_PHRASES += [w for ws in KN_MODE_PHRASES.values() for w in ws]
RIDE_APPS["ola"] += ["ಓಲಾ"]
RIDE_APPS["uber"] += ["ಊಬರ್", "ಉಬರ್"]
RIDE_APPS["rapido"] += ["ರಾಪಿಡೋ", "ರ್ಯಾಪಿಡೋ"]
HOME[:] = list(dict.fromkeys(HOME))
SOS += ["ಸಹಾಯ", "ಸಹಾಯ ಮಾಡಿ", "ಸಹಾಯ ಬೇಕು", "ಕಾಪಾಡಿ", "ಕಾಪಾಡು", "ಅಪಘಾತ", "ಆಕ್ಸಿಡೆಂಟ್", "ಆಕ್ಸಿಡೆಂಟ್ ಆಯ್ತು", "ಬಿದ್ದೆ",
        "ಬಿದ್ದು ಹೋದೆ", "ತುರ್ತು", "ಎಮರ್ಜೆನ್ಸಿ", "ಆಂಬುಲೆನ್ಸ್", "sahaya", "kapadi", "accident aaytu"]
EMERGENCY_CONTACT += ["ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್", "ಎಮರ್ಜೆನ್ಸಿ ನಂಬರ್", "ತುರ್ತು ಸಂಪರ್ಕ"]
EMERGENCY_CONTACT_GLUE += ["ಮಾಡು", "ಮಾಡಿ", "ಸೇರಿಸು", "ನನ್ನ", "ಆಗಿ", "ಅನ್ನು", "ಕಾಂಟ್ಯಾಕ್ಟ್", "ಎಮರ್ಜೆನ್ಸಿ"]
ANSWER_CALL += ["ಹಲೋ", "ಎತ್ತು", "ಎತ್ತಿ", "ಕಾಲ್ ಎತ್ತು", "ರಿಸೀವ್ ಮಾಡು", "ಮಾತಾಡ್ತೀನಿ", "ಹೌದು", "ಹೌದು ಎತ್ತು", "ettu", "etti"]
DECLINE_CALL += ["ಕಟ್ ಮಾಡು", "ಕಟ್ ಮಾಡಿ", "ಬೇಡ", "ಎತ್ತಬೇಡ", "ಎತ್ತಬೇಡಿ", "ಆಮೇಲೆ", "ಆಮೇಲೆ ಮಾತಾಡ್ತೀನಿ", "ರಿಜೆಕ್ಟ್", "ಕಾಲ್ ಕಟ್",
                 "beda", "amele", "cut maadu"]
LAST_CALL += ["ಯಾರು ಕಾಲ್ ಮಾಡಿದ್ರು", "ಯಾರು ಕಾಲ್ ಮಾಡಿದ್ದು", "ಯಾರ ಕಾಲ್", "ಯಾರ ಕಾಲ್ ಬಂತು", "ಕೊನೆಯ ಕಾಲ್", "ಮಿಸ್ಡ್ ಕಾಲ್",
              "ಲಾಸ್ಟ್ ಕಾಲ್", "ಯಾರು ಫೋನ್ ಮಾಡಿದ್ರು", "yaaru call madidru", "yaru call madidru"]
LAST_CALL_WHO += ["ಯಾರು", "ಯಾರ", "ಕೊನೆಯ", "ಲಾಸ್ಟ್", "yaaru", "yaru"]
CALL_WORDS += ["ಕಾಲ್", "ಫೋನ್", "ಮಿಸ್ಡ್"]

# ---------------------------------------------------------------------------------------------------------------
# Many ways to say the same thing. Speech-to-text writes English spoken by a Hindi / Marathi / Kannada rider in that
# language's letters ("शो मी रूट टू पुणे स्टेशन", "ಟೇಕ್ ಮೀ ಟು ಮೆಜೆಸ್ಟಿಕ್"), and people ask for a route in many words
# ("tell me the route to", "how do I get to", "drop me at"). PHRASES rewrites each of them into the one plain form the
# rules know, before anything else runs (rules.canon). Word-for-word, longest first, case kept for place names.
# Words that are real Hindi / Marathi / Kannada words alone are only listed inside phrases: "मी" is "I" in Marathi,
# "आई" is mother, so only "शो मी" / "आई वांट" are rewritten.
PHRASES: dict[str, str] = {}


def _ph(target: str, *sources: str) -> None:
    for s in sources:
        PHRASES[s] = target


# English written in Devanagari (Hindi / Marathi riders)
_ph("show me", "शो मी", "शो मि", "सो मी")
_ph("tell me", "टेल मी", "टेल मि")
_ph("take me", "टेक मी", "टेक मि", "टेक मे")
_ph("give me", "गिव मी", "गिव मि")
_ph("drop me", "ड्रॉप मी", "ड्राप मी", "ड्रोप मी")
_ph("help me", "हेल्प मी")
_ph("i want to go", "आई वांट टू गो", "आई वॉन्ट टू गो", "आय वांट टू गो", "आई वान्ट टू गो", "आई वॉंट टू गो")
_ph("i want", "आई वांट", "आई वॉन्ट", "आय वांट", "आई वान्ट")
_ph("go to", "गो टू", "गो टु")
_ph("can you", "कैन यू", "कॅन यू", "केन यू", "कॅन यु", "कैन यु")
_ph("how do i go to", "हाउ डू आई गो टू", "हाऊ डू आई गो टू", "हाउ टू गो टू", "हाऊ टू गो टू")
_ph("how to reach", "हाउ टू रीच", "हाऊ टू रीच")
_ph("where is", "व्हेयर इज", "वेयर इज", "व्हेअर इज", "वेअर इज", "व्हेर इज")
_ph("the way to", "द वे टू", "द वे टु")
_ph("near me", "नियर मी", "नियर मि")
_ph("to", "टू", "टु")
_ph("the", "द", "दि")
_ph("show", "शो")
_ph("route", "रूट", "रुट", "राउट")
_ph("navigate", "नेविगेट", "नेव्हिगेट", "नैविगेट")
_ph("directions", "डायरेक्शन", "डायरेक्शंस", "डायरेक्शन्स", "डायरेक्शनस")
_ph("please", "प्लीज", "प्लीज़", "प्लिज")
_ph("open", "ओपन")
_ph("nearby", "नियरबाय", "नियर बाय")
_ph("find", "फाइंड", "फाईंड")
_ph("search", "सर्च")
_ph("message", "मैसेज", "मेसेज", "मॅसेज")
_ph("send", "सेंड")

# English written in Kannada letters
_ph("show me", "ಶೋ ಮೀ", "ಶೋ ಮಿ")
_ph("tell me", "ಟೆಲ್ ಮೀ", "ಟೆಲ್ ಮಿ")
_ph("take me", "ಟೇಕ್ ಮೀ", "ಟೇಕ್ ಮಿ", "ಟೆಕ್ ಮೀ")
_ph("drop me", "ಡ್ರಾಪ್ ಮೀ", "ಡ್ರಾಪ್ ಮಿ")
_ph("give me", "ಗಿವ್ ಮೀ", "ಗಿವ್ ಮಿ")
_ph("i want to go", "ಐ ವಾಂಟ್ ಟು ಗೋ", "ಐ ವಾಂಟ್ ಟೂ ಗೋ")
_ph("i want", "ಐ ವಾಂಟ್")
_ph("go to", "ಗೋ ಟು", "ಗೋ ಟೂ")
_ph("can you", "ಕ್ಯಾನ್ ಯು", "ಕ್ಯಾನ್ ಯೂ")
_ph("where is", "ವೇರ್ ಈಸ್", "ವೇರ್ ಇಸ್", "ವೇರ್ ಇಜ್")
_ph("near me", "ನಿಯರ್ ಮೀ", "ನಿಯರ್ ಮಿ")
_ph("to", "ಟು", "ಟೂ")
_ph("route", "ರೂಟ್", "ರೂಟು")
_ph("navigate", "ನ್ಯಾವಿಗೇಟ್", "ನ್ಯಾವಿಗೇಟ್ ಮಾಡು")
_ph("directions", "ಡೈರೆಕ್ಷನ್", "ಡೈರೆಕ್ಷನ್ಸ್", "ಡೈರೆಕ್ಷನ್ ಕೊಡು")
_ph("please", "ಪ್ಲೀಸ್", "ಪ್ಲೀಜ್")
_ph("open", "ಓಪನ್")

# English: many ways to ask for a route, one plain form ("route to" / "take me to" / "directions")
_ph("route to", "tell me the route to", "tell me route to", "tell me the way to", "tell me way to",
    "tell me directions to", "tell me the directions to", "show me the way to", "show me way to", "the way to",
    "way to", "how do i go to", "how do i get to", "how can i go to", "how can i get to", "how to go to", "how to get to",
    "how do i reach", "how can i reach", "how to reach", "give me directions to", "give me the directions to",
    "give me directions for", "give me the route to", "give me route to", "find route to", "find the route to",
    "find me a route to", "get me directions to", "get directions to", "path to", "the path to")
_ph("route", "tell me the route", "tell me route", "tell me the way", "give me directions", "give me the route")
_ph("take me to", "drop me at", "drop me to", "drop me near", "drop me off at", "i need to go to", "i have to go to",
    "i need to reach", "i have to reach", "let's go to", "lets go to", "let us go to", "head to", "head towards")
_ph("", "can you", "could you", "would you", "will you", "can you please", "could you please", "kindly", "just",
    "for me", "um", "umm", "uh", "hmm", "उम्म", "अम्म", "हम्म")
_ph("at", "ॲट", "अॅट", "ऍट", "एट")
_ph("show", "ತೋರಿಸು", "ತೋರಿಸಿ", "ತೋರ್ಸು", "ತೋರಿಸ್ಬಿಡು")
