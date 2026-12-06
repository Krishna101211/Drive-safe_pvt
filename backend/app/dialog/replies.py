"""Everything DriveSafe says and shows: short, the same words every time (low digital literacy), place filled in.

The AI model only UNDERSTANDS; these sentences are what DriveSafe SAYS. Fixed sentences are voiced once by
Sarvam and then replayed from the cache for free. Hinglish mixes Devanagari + English words so the voice reads both.
Screen labels follow design/DESIGN_RULES.md: Hindi first, English second ("सुन रहा हूँ · Listening").
"""
from __future__ import annotations

REPLIES: dict[str, dict[str, str]] = {
    # ---- questions (one at a time) ----
    "askWhat": {"hi": "बताइए, क्या करना है?", "en": "Tell me, what do you need?", "hinglish": "बताइए, क्या help चाहिए?"},
    "askDest": {"hi": "कहाँ जाना है?", "en": "Where do you want to go?", "hinglish": "कहाँ जाना है?"},
    "askNewDest": {"hi": "ठीक है, नई जगह बताइए।", "en": "Okay, tell me the new place.", "hinglish": "ठीक है, नई जगह बताइए।"},
    "askPlace": {"hi": "कौन सी जगह दिखाऊँ?", "en": "Which place should I show?", "hinglish": "कौन सी जगह दिखाऊँ?"},
    "askQuery": {"hi": "क्या ढूँढना है? जैसे पेट्रोल पंप।", "en": "What should I find? For example, a petrol pump.",
                 "hinglish": "क्या search करना है? जैसे petrol pump।"},
    "askWhoCall": {"hi": "किसे कॉल करूँ?", "en": "Whom should I call?", "hinglish": "किसे call करूँ?"},
    "askWhoMsg": {"hi": "किसे मैसेज भेजूँ?", "en": "Whom should I message?", "hinglish": "किसे message भेजूँ?"},
    "askMessage": {"hi": "क्या लिखूँ?", "en": "What should I write?", "hinglish": "क्या लिखूँ?"},
    "askWhich": {"hi": "कौन से: {names}?", "en": "Which one: {names}?", "hinglish": "कौन से: {names}?"},
    # ---- yes / no cards (design rule 6: never act without a हाँ) ----
    "confirmRoute": {"hi": "{place} चलें?", "en": "Go to {place}?", "hinglish": "{place} चलें?"},
    "confirmRouteVia": {"hi": "{stops} होते हुए {place} चलें?", "en": "Go to {place} via {stops}?",
                        "hinglish": "{stops} होते हुए {place} चलें?"},
    "confirmRouteFrom": {"hi": "{origin} से {place} चलें?", "en": "Go from {origin} to {place}?",
                         "hinglish": "{origin} से {place} चलें?"},
    "confirmChange": {"hi": "अब {place} चलें?", "en": "Go to {place} instead?", "hinglish": "अब {place} चलें?"},
    "confirmCall": {"hi": "{name} को कॉल करूँ?", "en": "Call {name}?", "hinglish": "{name} को call करूँ?"},
    "confirmMessage": {"hi": "{name} को भेजूँ: “{message}”?", "en": "Send to {name}: “{message}”?",
                       "hinglish": "{name} को भेजूँ: “{message}”?"},
    # ---- actions ----
    "routeStart": {"hi": "{place} का रास्ता शुरू कर रहा हूँ।", "en": "Starting the route to {place}.",
                   "hinglish": "{place} का route शुरू कर रहा हूँ।"},
    "routeVia": {"hi": "{stops} होते हुए {place} का रास्ता शुरू कर रहा हूँ।", "en": "Starting the route to {place} via {stops}.",
                 "hinglish": "{stops} होते हुए {place} का route शुरू कर रहा हूँ।"},
    "routeChanged": {"hi": "ठीक है, अब {place} का रास्ता शुरू कर रहा हूँ।", "en": "Okay, now starting the route to {place}.",
                     "hinglish": "ठीक है, अब {place} का route शुरू कर रहा हूँ।"},
    "routeAvoid": {"hi": "{avoid} से बचते हुए {place} का रास्ता शुरू कर रहा हूँ।",
                   "en": "Starting the route to {place}, avoiding {avoid}.",
                   "hinglish": "{avoid} avoid करके {place} का route शुरू कर रहा हूँ।"},
    "routeAvoidWeb": {"hi": "{place} का रास्ता खोल रहा हूँ। {avoid} से बचने के लिए मैप में रूट ऑप्शन चुनिए।",
                      "en": "Opening the route to {place}. To avoid {avoid}, choose it in the Maps route options.",
                      "hinglish": "{place} का route खोल रहा हूँ। {avoid} avoid करने के लिए Maps में route options चुनिए।"},
    "routeFrom": {"hi": "{origin} से {place} का रास्ता दिखा रहा हूँ।", "en": "Showing the route from {origin} to {place}.",
                  "hinglish": "{origin} से {place} का route दिखा रहा हूँ।"},
    "mapsOpened": {"hi": "गूगल मैप्स खोल दिया। कहीं जाना हो तो जगह बोलिए।",
                   "en": "Google Maps is open. Say a place if you want to go somewhere.",
                   "hinglish": "Google Maps खोल दिया। कहीं जाना हो तो जगह बोलिए।"},
    "searching": {"hi": "आस-पास {query} दिखा रहा हूँ।", "en": "Showing {query} near you.",
                  "hinglish": "आस-पास {query} दिखा रहा हूँ।"},
    "showPlace": {"hi": "{place} मैप पर दिखा रहा हूँ।", "en": "Showing {place} on the map.",
                  "hinglish": "{place} map पर दिखा रहा हूँ।"},
    "trafficHere": {"hi": "आस-पास का ट्रैफ़िक मैप पर दिखा रहा हूँ।", "en": "Showing the traffic around you on the map.",
                    "hinglish": "आस-पास का traffic map पर दिखा रहा हूँ।"},
    "trafficTo": {"hi": "{place} तक का ट्रैफ़िक मैप पर दिखा रहा हूँ।", "en": "Showing the traffic on the way to {place}.",
                  "hinglish": "{place} तक का traffic map पर दिखा रहा हूँ।"},
    "routeInfo": {"hi": "{place} की दूरी और समय मैप पर दिखा रहा हूँ।",
                  "en": "Showing the distance and time to {place} on the map.",
                  "hinglish": "{place} की distance और time map पर दिखा रहा हूँ।"},
    "callingNow": {"hi": "{name} को कॉल कर रहा हूँ।", "en": "Calling {name}.", "hinglish": "{name} को call कर रहा हूँ।"},
    "smsSending": {"hi": "{name} को मैसेज भेज रहा हूँ।", "en": "Sending the message to {name}.",
                   "hinglish": "{name} को message भेज रहा हूँ।"},
    "callOpening": {"hi": "कॉल वाला स्क्रीन खोल रहा हूँ।", "en": "Opening the call screen.", "hinglish": "Call screen खोल रहा हूँ।"},
    "messageOpening": {"hi": "मैसेज लिख दिया। भेजें दबाइए।", "en": "Message typed. Tap Send.",
                       "hinglish": "Message लिख दिया। Send दबाइए।"},
    # ---- problems ----
    "unclear": {"hi": "माफ़ कीजिए, समझ नहीं आया। फिर से बोलिए।", "en": "Sorry, I didn't understand. Could you repeat that?",
                "hinglish": "Sorry, समझ नहीं आया। फिर से बोलिए।"},
    "unclearNoisy": {"hi": "शोर बहुत है। फ़ोन के पास, ज़ोर से बोलिए।", "en": "It is noisy. Please speak louder, close to the phone.",
                     "hinglish": "शोर बहुत है। फ़ोन के पास, ज़ोर से बोलिए।"},
    "gaveUp": {"hi": "ठीक है, रुककर फिर कोशिश कीजिए।", "en": "Okay, try again when you are stopped.",
               "hinglish": "ठीक है, रुककर फिर try कीजिए।"},
    "onlyMaps": {"hi": "अभी मैं सिर्फ़ रास्ता और जगह ढूँढ सकता हूँ। बताइए, कहाँ जाना है?",
                 "en": "Right now I can only find places and routes. Where do you want to go?",
                 "hinglish": "अभी मैं सिर्फ़ route और जगह ढूँढ सकता हूँ। बताइए, कहाँ जाना है?"},
    "confirmRide": {"hi": "{place} के लिए {app} खोलूँ?", "en": "Open {app} for {place}?",
                    "hinglish": "{place} के लिए {app} खोलूँ?"},
    "rideOpening": {"hi": "{app} खोल रहा हूँ। Confirm दबाइए।", "en": "Opening {app}. Tap Confirm.",
                    "hinglish": "{app} खोल रहा हूँ। Confirm दबाइए।"},
    "rideOpenApp": {"hi": "{app} खोल रहा हूँ।", "en": "Opening {app}.", "hinglish": "{app} खोल रहा हूँ।"},
    "notYet": {"hi": "यह अभी नहीं होता। रास्ता, कॉल या मैसेज बोलिए।", "en": "I can't do that yet. Ask for a route, a call or a message.",
               "hinglish": "यह अभी नहीं होता। Route, call या message बोलिए।"},
    "noHome": {"hi": "घर का पता सेव नहीं है। कहाँ जाना है?", "en": "Your home address is not saved. Where do you want to go?",
               "hinglish": "Home address save नहीं है। कहाँ जाना है?"},
    "noAddress": {"hi": "ग्राहक का पता नहीं मिला। कहाँ जाना है?",
                  "en": "The customer's address is missing. Where do you want to go?",
                  "hinglish": "Customer का address नहीं मिला। कहाँ जाना है?"},
    "noPhone": {"hi": "कस्टमर का नंबर नहीं मिला।", "en": "The customer's number is missing.", "hinglish": "Customer का number नहीं मिला।"},
    "notFound": {"hi": "{name} नहीं मिले। नाम फिर से बोलिए।", "en": "I couldn't find {name}. Say the name again.",
                 "hinglish": "{name} नहीं मिले। नाम फिर से बोलिए।"},
    # ---- safety: SOS, crash check, emergency contacts ----
    "crashCheck": {"hi": "आप ठीक हैं? ठीक हैं तो हाँ बोलिए।", "en": "Are you okay? Say yes if you are fine.",
                   "hinglish": "आप ठीक हैं? ठीक हैं तो हाँ बोलिए।"},
    "crashOk": {"hi": "ठीक है। ध्यान से चलाइए।", "en": "Okay. Ride safe.", "hinglish": "ठीक है। ध्यान से चलाइए।"},
    "sosArmed": {"hi": "{names} को मदद के लिए बुला रहा हूँ। रोकना हो तो ना बोलिए।",
                 "en": "Calling {names} for help. Say no to stop.",
                 "hinglish": "{names} को help के लिए बुला रहा हूँ। रोकना हो तो ना बोलिए।"},
    "sosSent": {"hi": "मदद बुला ली है। {name} को कॉल लगा रहा हूँ और लोकेशन भेज दी है।",
                "en": "Help is on the way. Calling {name} and your location has been sent.",
                "hinglish": "मदद बुला ली है। {name} को call लगा रहा हूँ और location भेज दी है।"},
    "sosSentNext": {"hi": "मदद बुला ली है, लोकेशन भेज दी है। {name} को कॉल लगा रहा हूँ, न उठे तो {next} को लगाऊँगा।",
                    "en": "Help is on the way and your location has been sent. Calling {name}; if there is no answer I will call {next}.",
                    "hinglish": "मदद बुला ली है, location भेज दी है। {name} को call लगा रहा हूँ, न उठे तो {next} को लगाऊँगा।"},
    "sosNoContacts": {"hi": "इमरजेंसी कॉन्टैक्ट सेव नहीं है। 112 का कॉल स्क्रीन खोल रहा हूँ, हरा बटन दबाइए।",
                      "en": "No emergency contact is saved. Opening the call screen for 112. Tap the green button.",
                      "hinglish": "Emergency contact save नहीं है। 112 का call screen खोल रहा हूँ, हरा button दबाइए।"},
    "sosCancelled": {"hi": "ठीक है, मदद का कॉल रोक दिया।", "en": "Okay, I stopped the call for help.",
                     "hinglish": "ठीक है, help का call रोक दिया।"},
    "sosWebCall": {"hi": "{name} को इमरजेंसी कॉल करूँ?", "en": "Make an emergency call to {name}?",
                   "hinglish": "{name} को emergency call करूँ?"},
    "askWhoEmergency": {"hi": "किसे इमरजेंसी कॉन्टैक्ट बनाऊँ?", "en": "Whom should I make an emergency contact?",
                        "hinglish": "किसे emergency contact बनाऊँ?"},
    "confirmEmergency": {"hi": "{name} को इमरजेंसी कॉन्टैक्ट बनाऊँ?", "en": "Make {name} an emergency contact?",
                         "hinglish": "{name} को emergency contact बनाऊँ?"},
    "emergencySaved": {"hi": "{name} अब आपके इमरजेंसी कॉन्टैक्ट हैं।", "en": "{name} is now your emergency contact.",
                       "hinglish": "{name} अब आपके emergency contact हैं।"},
    "emergencyAlready": {"hi": "{name} पहले से इमरजेंसी कॉन्टैक्ट हैं।", "en": "{name} is already an emergency contact.",
                         "hinglish": "{name} पहले से emergency contact हैं।"},
    "emergencyFull": {"hi": "तीन इमरजेंसी कॉन्टैक्ट पहले से हैं। ऐप में एक हटाइए।",
                      "en": "You already have three emergency contacts. Remove one in the app first.",
                      "hinglish": "तीन emergency contact पहले से हैं। App में एक हटाइए।"},
    # ---- controls ----
    "cancelled": {"hi": "ठीक है, रद्द कर दिया।", "en": "Okay, cancelled.", "hinglish": "ठीक है, cancel कर दिया।"},
    "ending": {"hi": "ड्राइव मोड बंद कर रहा हूँ।", "en": "Ending drive mode.", "hinglish": "Drive mode बंद कर रहा हूँ।"},
    "nothingToRepeat": {"hi": "दोहराने के लिए कुछ नहीं है।", "en": "There is nothing to repeat.",
                        "hinglish": "Repeat करने के लिए कुछ नहीं है।"},
    # ---- incoming call (Android): the phone rings, DriveSafe asks, हाँ answers, ना declines with an SMS ----
    "incomingCall": {"hi": "{name} का कॉल है, उठाऊँ?", "en": "{name} is calling. Answer?", "hinglish": "{name} का call है, उठाऊँ?"},
    "incomingUnknown": {"hi": "अनजान नंबर से कॉल है, उठाऊँ?", "en": "A call from an unknown number. Answer?",
                        "hinglish": "Unknown number से call है, उठाऊँ?"},
    "answeringCall": {"hi": "कॉल उठा रहा हूँ।", "en": "Answering.", "hinglish": "Call उठा रहा हूँ।"},
    "callDeclined": {"hi": "ठीक है, कॉल काट दिया और मैसेज भेज दिया कि आप बाद में कॉल करेंगे।",
                     "en": "Okay, I declined it and texted that you will call back.",
                     "hinglish": "ठीक है, call काट दिया और message भेज दिया कि बाद में call करेंगे।"},
    "callDeclinedNoSms": {"hi": "ठीक है, कॉल काट दिया।", "en": "Okay, I declined the call.", "hinglish": "ठीक है, call काट दिया।"},
    # "who called me?": the phone read its call log
    "lastMissedCall": {"hi": "आखिरी मिस्ड कॉल {name} का था, {ago}। वापस कॉल करूँ?",
                       "en": "Your last missed call was from {name}, {ago}. Call back?",
                       "hinglish": "Last missed call {name} का था, {ago}। Call back करूँ?"},
    "lastIncomingCall": {"hi": "आखिरी कॉल {name} का था, {ago}। वापस कॉल करूँ?",
                         "en": "Your last call was from {name}, {ago}. Call back?",
                         "hinglish": "Last call {name} का था, {ago}। Call back करूँ?"},
    "noRecentCalls": {"hi": "हाल में कोई कॉल नहीं आया।", "en": "No recent calls.", "hinglish": "हाल में कोई call नहीं आया।"},
    "noCallLog": {"hi": "कॉल लॉग देखने की अनुमति नहीं है।", "en": "I don't have permission to read the call log.",
                  "hinglish": "Call log की permission नहीं है।"},
    # the SMS the caller gets (the rider's words; English too, so any caller can read it)
    "callbackSms": {"hi": "गाड़ी चला रहा हूँ, बाद में कॉल करूँगा। (Riding, will call back)", "en": "Riding, will call back.",
                    "hinglish": "Riding, will call back."},
}

# How special destinations / travel words are said back
LABELS = {
    "customer": {"hi": "कस्टमर", "en": "the customer", "hinglish": "customer"},
    "home": {"hi": "घर", "en": "home", "hinglish": "घर"},
    "pickup": {"hi": "पिकअप", "en": "the pickup", "hinglish": "pickup"},
    "tolls": {"hi": "टोल", "en": "tolls", "hinglish": "toll"},
    "highways": {"hi": "हाईवे", "en": "highways", "hinglish": "highway"},
    "two_wheeler": {"hi": "बाइक रास्ता", "en": "bike route", "hinglish": "bike route"},
    "driving": {"hi": "कार रास्ता", "en": "car route", "hinglish": "car route"},
    "walking": {"hi": "पैदल रास्ता", "en": "walking route", "hinglish": "walking route"},
    "transit": {"hi": "बस / मेट्रो", "en": "bus / metro", "hinglish": "bus / metro"},
}
AND = {"hi": " और ", "en": " and ", "hinglish": " और "}

# ---- screen text shared by the website and the app (Hindi first, English second) ----
STATUS = {
    "listening": "सुन रहा हूँ · Listening",
    "confirm": "हाँ या ना बोलिए · Say yes or no",
    "handoff_maps": "मैप खुल गया · DriveSafe keeps listening",
    "handoff_call": "कॉल स्क्रीन खुली · Tap the green button",
    "handoff_message": "मैसेज तैयार · Tap Send in Telegram",
    "handoff_calling": "कॉल लग रहा है · Calling",
    "handoff_sms": "मैसेज जा रहा है · Sending SMS",
    "handoff_ride": "कैब ऐप खुल गया · Tap Confirm there",
    "handoff_sos": "मदद बुलाई जा रही है · Getting help",
    "handoff_112": "112 का कॉल स्क्रीन · Tap the green button",
    "sos_armed": "मदद बुला रहा हूँ · Say ना to stop",
    "crash_check": "आप ठीक हैं? · Say हाँ if you are okay",
    "unclear": "फिर से बोलिए · Try {used} of {max}",
    "gave_up": "रुककर फिर कोशिश करें · Try again when stopped",
}
# the same lines in the rider's own language (Hindi / Hinglish keep the two-language line above)
STATUS_LANG = {
    "mr": {
        "listening": "ऐकतोय", "confirm": "हो किंवा नाही बोला", "handoff_maps": "मॅप उघडला · DriveSafe ऐकत राहील",
        "handoff_call": "कॉल स्क्रीन उघडली · हिरवं बटण दाबा", "handoff_message": "मेसेज तयार · पाठवा दाबा",
        "handoff_calling": "कॉल लागतोय", "handoff_sms": "मेसेज जातोय", "handoff_ride": "कॅब ॲप उघडलं · तिथे Confirm दाबा",
        "handoff_sos": "मदत बोलावतोय", "handoff_112": "112 चा कॉल स्क्रीन · हिरवं बटण दाबा",
        "sos_armed": "मदत बोलावतोय · थांबवायला नाही बोला", "crash_check": "तुम्ही ठीक आहात? · ठीक असाल तर हो बोला",
        "unclear": "पुन्हा बोला · प्रयत्न {used}/{max}", "gave_up": "थांबून पुन्हा प्रयत्न करा",
    },
    "en": {
        "listening": "Listening", "confirm": "Say yes or no", "handoff_maps": "Maps is open · DriveSafe keeps listening",
        "handoff_call": "Call screen open · Tap the green button", "handoff_message": "Message ready · Tap Send",
        "handoff_calling": "Calling", "handoff_sms": "Sending SMS", "handoff_ride": "Cab app open · Tap Confirm there",
        "handoff_sos": "Getting help", "handoff_112": "112 dial screen · Tap the green button",
        "sos_armed": "Calling for help · Say no to stop", "crash_check": "Are you okay? · Say yes if you are",
        "unclear": "Say it again · Try {used} of {max}", "gave_up": "Try again when you have stopped",
    },
}
YES_NO_HINT = "हाँ या ना बोलिए · Say yes or no"
SOS_HINT = "रोकना हो तो ना बोलिए · Say ना to stop"
CRASH_HINT = "ठीक हैं तो हाँ बोलिए · Say हाँ if you are okay"
HANDOFF = {  # kind -> (subtitle prefix, button, hint) per language
    "maps": {"hi": ("गूगल मैप्स", "Maps खोलें", "Maps न खुले तो दबाइए"),
             "en": ("Google Maps", "Open Google Maps", "Tap if Maps didn't open"),
             "hinglish": ("Google Maps", "Maps खोलें", "Maps न खुले तो दबाइए")},
    "call": {"hi": ("फ़ोन", "कॉल स्क्रीन खोलें", "हरा बटन दबाकर कॉल कीजिए"),
             "en": ("Phone", "Open call screen", "Tap the green button to call"),
             "hinglish": ("Phone", "Call screen खोलें", "हरा button दबाकर call कीजिए")},
    "calling": {"hi": ("फ़ोन", "कॉल स्क्रीन खोलें", "कॉल अपने आप लग रही है"),
                "en": ("Phone", "Open call screen", "The call is being placed"),
                "hinglish": ("Phone", "Call screen खोलें", "Call अपने आप लग रही है")},
    "sms": {"hi": ("SMS", "SMS खोलें", "मैसेज SMS से अपने आप जा रहा है"),
            "en": ("SMS", "Open SMS", "The message is sent by SMS"),
            "hinglish": ("SMS", "SMS खोलें", "Message SMS से अपने आप जा रहा है")},
    "ride": {"hi": ("कैब", "ऐप खोलें", "वहाँ Confirm दबाइए, DriveSafe बुक नहीं करता"),
             "en": ("Cab", "Open the app", "Tap Confirm there: DriveSafe never books by itself"),
             "hinglish": ("Cab", "App खोलें", "वहाँ Confirm दबाइए, DriveSafe book नहीं करता")},
    "sos": {"hi": ("इमरजेंसी", "कॉल स्क्रीन खोलें", "लोकेशन वाला SMS सबको गया, पहले कॉन्टैक्ट को कॉल लग रही है"),
            "en": ("Emergency", "Open call screen", "Location SMS sent to all, calling the first contact"),
            "hinglish": ("Emergency", "Call screen खोलें", "Location वाला SMS सबको गया, पहले contact को call लग रही है")},
    "sos112": {"hi": ("इमरजेंसी", "112 डायल करें", "हरा बटन दबाकर 112 को कॉल कीजिए"),
               "en": ("Emergency", "Dial 112", "Tap the green button to call 112"),
               "hinglish": ("Emergency", "112 dial करें", "हरा button दबाकर 112 को call कीजिए")},
    "telegram": {"hi": ("टेलीग्राम", "Telegram खोलें", "Telegram में भेजें दबाइए"),
                 "en": ("Telegram", "Open Telegram", "Tap Send in Telegram"),
                 "hinglish": ("Telegram", "Telegram खोलें", "Telegram में Send दबाइए")},
}
TRY_SAYING = {
    "hi": ["घर चलो", "स्टेशन जाना है", "कस्टमर को कॉल करो"],
    "en": ["Take me home", "I want to go to the station", "Call the customer"],
    "hinglish": ["Ghar chalo", "Station jaana hai", "Customer ko call karo"],
}


# ---------------- Marathi (mr) ----------------
# Spoken, everyday Marathi (Pune register), polite तुम्ही form, short like the Hindi lines. Riders say कॉल / मेसेज /
# मॅप / रूट in Marathi too, so those stay. Places are joined with a space ("Shivajinagar ला") so names in Latin
# letters still read well; MR_FIXES makes the few common words grammatical ("घर ला" -> "घरी").
MR_REPLIES: dict[str, str] = {
    "askWhat": "सांगा, काय करायचं?",
    "askDest": "कुठे जायचं आहे?",
    "askNewDest": "ठीक आहे, नवीन ठिकाण सांगा.",
    "askPlace": "कोणतं ठिकाण दाखवू?",
    "askQuery": "काय शोधू? उदाहरणार्थ, पेट्रोल पंप.",
    "askWhoCall": "कोणाला कॉल करू?",
    "askWhoMsg": "कोणाला मेसेज पाठवू?",
    "askMessage": "काय लिहू?",
    "askWhich": "कोणते: {names}?",
    "confirmRoute": "{place} ला जाऊया?",
    "confirmRouteVia": "{stops} मार्गे {place} ला जाऊया?",
    "confirmRouteFrom": "{origin} पासून {place} ला जाऊया?",
    "confirmChange": "आता {place} ला जाऊया?",
    "confirmCall": "{name} ला कॉल करू?",
    "confirmMessage": "{name} ला पाठवू: “{message}”?",
    "routeStart": "{place} चा रस्ता सुरू करतोय.",
    "routeVia": "{stops} मार्गे {place} चा रस्ता सुरू करतोय.",
    "routeChanged": "ठीक आहे, आता {place} चा रस्ता सुरू करतोय.",
    "routeAvoid": "{avoid} टाळून {place} चा रस्ता सुरू करतोय.",
    "routeAvoidWeb": "{place} चा रस्ता उघडतोय. {avoid} टाळायचं असेल तर मॅपमध्ये रूट ऑप्शन निवडा.",
    "routeFrom": "{origin} पासून {place} चा रस्ता दाखवतोय.",
    "mapsOpened": "गूगल मॅप्स उघडलं. कुठे जायचं असेल तर ठिकाण सांगा.",
    "searching": "जवळपासचे {query} दाखवतोय.",
    "showPlace": "{place} मॅपवर दाखवतोय.",
    "trafficHere": "जवळपासचं ट्रॅफिक मॅपवर दाखवतोय.",
    "trafficTo": "{place} पर्यंतचं ट्रॅफिक मॅपवर दाखवतोय.",
    "routeInfo": "{place} चं अंतर आणि वेळ मॅपवर दाखवतोय.",
    "callingNow": "{name} ला कॉल करतोय.",
    "smsSending": "{name} ला मेसेज पाठवतोय.",
    "callOpening": "कॉलची स्क्रीन उघडतोय.",
    "messageOpening": "मेसेज लिहिला. पाठवा दाबा.",
    "unclear": "माफ करा, समजलं नाही. पुन्हा सांगा.",
    "gaveUp": "ठीक आहे, थांबल्यावर पुन्हा प्रयत्न करा.",
    "onlyMaps": "सध्या मी फक्त रस्ता आणि ठिकाण शोधू शकतो. सांगा, कुठे जायचं आहे?",
    "confirmRide": "{place} साठी {app} उघडू?",
    "rideOpening": "{app} उघडतोय. तिथे Confirm दाबा.",
    "rideOpenApp": "{app} उघडतोय.",
    "notYet": "हे अजून होत नाही. रस्ता, कॉल किंवा मेसेज सांगा.",
    "noHome": "घराचा पत्ता सेव्ह नाही. कुठे जायचं आहे?",
    "noAddress": "कस्टमरचा पत्ता मिळाला नाही. कुठे जायचं आहे?",
    "noPhone": "कस्टमरचा नंबर मिळाला नाही.",
    "notFound": "{name} सापडले नाहीत. नाव पुन्हा सांगा.",
    "cancelled": "ठीक आहे, रद्द केलं.",
    "ending": "ड्राइव्ह मोड बंद करतोय.",
    "nothingToRepeat": "पुन्हा सांगण्यासारखं काही नाही.",
    "incomingCall": "{name} चा कॉल आहे, उचलू का?",
    "incomingUnknown": "अनोळखी नंबरवरून कॉल आहे, उचलू का?",
    "answeringCall": "कॉल उचलतोय.",
    "callDeclined": "ठीक आहे, कॉल कट केला आणि नंतर कॉल करतो असा मेसेज पाठवला.",
    "callDeclinedNoSms": "ठीक आहे, कॉल कट केला.",
    "callbackSms": "गाडी चालवतोय, नंतर कॉल करतो. (Riding, will call back)",
    "lastMissedCall": "शेवटचा मिस्ड कॉल {name} चा होता, {ago}. परत कॉल करू?",
    "lastIncomingCall": "शेवटचा कॉल {name} चा होता, {ago}. परत कॉल करू?",
    "noRecentCalls": "अलीकडे कोणताही कॉल आला नाही.",
    "noCallLog": "कॉल लॉग बघायची परवानगी नाही.",
    # ---- safety: noise, crash check, SOS, emergency contacts ----
    "unclearNoisy": "खूप आवाज आहे. फोनजवळ, मोठ्याने बोला.",
    "crashCheck": "तुम्ही ठीक आहात का? ठीक असाल तर हो म्हणा.",
    "crashOk": "ठीक आहे. सावकाश चालवा.",
    "sosArmed": "{names} ला मदतीसाठी बोलावतोय. थांबवायचं असेल तर नाही म्हणा.",
    "sosSent": "मदत बोलावली आहे. {name} ला कॉल लावतोय आणि लोकेशन पाठवलं आहे.",
    "sosSentNext": "मदत बोलावली आहे, लोकेशन पाठवलं आहे. {name} ला कॉल लावतोय, उचलला नाही तर {next} ला लावेन.",
    "sosNoContacts": "इमर्जन्सी कॉन्टॅक्ट सेव्ह नाही. 112 ची कॉल स्क्रीन उघडतोय, हिरवं बटण दाबा.",
    "sosCancelled": "ठीक आहे, मदतीचा कॉल थांबवला.",
    "sosWebCall": "{name} ला इमर्जन्सी कॉल करू?",
    "askWhoEmergency": "कोणाला इमर्जन्सी कॉन्टॅक्ट बनवू?",
    "confirmEmergency": "{name} ला इमर्जन्सी कॉन्टॅक्ट बनवू?",
    "emergencySaved": "{name} आता तुमचे इमर्जन्सी कॉन्टॅक्ट आहेत.",
    "emergencyAlready": "{name} आधीच इमर्जन्सी कॉन्टॅक्ट आहेत.",
    "emergencyFull": "तीन इमर्जन्सी कॉन्टॅक्ट आधीच आहेत. ॲपमध्ये एक काढा.",
}
MR_LABELS = {"customer": "कस्टमर", "home": "घर", "pickup": "पिकअप", "tolls": "टोल", "highways": "हायवे",
             "two_wheeler": "बाईकचा रस्ता", "driving": "कारचा रस्ता", "walking": "चालत जाण्याचा रस्ता",
             "transit": "बस / मेट्रो"}
MR_HANDOFF = {
    "maps": ("गूगल मॅप्स", "मॅप्स उघडा", "मॅप्स उघडलं नाही तर दाबा"),
    "call": ("फोन", "कॉल स्क्रीन उघडा", "हिरवं बटण दाबून कॉल करा"),
    "calling": ("फोन", "कॉल स्क्रीन उघडा", "कॉल आपोआप लागतोय"),
    "sms": ("SMS", "SMS उघडा", "मेसेज SMS ने आपोआप जातोय"),
    "ride": ("कॅब", "ॲप उघडा", "तिथे Confirm दाबा, DriveSafe स्वतः बुक करत नाही"),
    "telegram": ("टेलिग्राम", "Telegram उघडा", "Telegram मध्ये पाठवा दाबा"),
    "sos": ("इमर्जन्सी", "कॉल स्क्रीन उघडा", "लोकेशनचा SMS सगळ्यांना गेला, पहिल्या कॉन्टॅक्टला कॉल लागतोय"),
    "sos112": ("इमर्जन्सी", "112 डायल करा", "हिरवं बटण दाबून 112 ला कॉल करा"),
}
# how long ago, said the way people say it
AGO = {
    "hi": ("अभी अभी", "{n} मिनट पहले", "{n} घंटे पहले", "कल", "{n} दिन पहले"),
    "hinglish": ("अभी अभी", "{n} मिनट पहले", "{n} घंटे पहले", "कल", "{n} दिन पहले"),
    "en": ("just now", "{n} minutes ago", "{n} hours ago", "yesterday", "{n} days ago"),
    "mr": ("आत्ताच", "{n} मिनिटांपूर्वी", "{n} तासांपूर्वी", "काल", "{n} दिवसांपूर्वी"),
}
UNKNOWN_CALLER = {"hi": "अनजान नंबर", "hinglish": "Unknown number", "en": "an unknown number", "mr": "अनोळखी नंबर"}


def ago(minutes: int, lang: str) -> str:
    now, mins, hours, yesterday, days = AGO.get(lang, AGO["en"])
    if minutes < 2:
        return now
    if minutes < 60:
        return mins.format(n=minutes)
    if minutes < 24 * 60:
        return hours.format(n=minutes // 60)
    if minutes < 48 * 60:
        return yesterday
    return days.format(n=minutes // (24 * 60))


# "घर ला जाऊया?" -> "घरी जाऊया?": the few words whose Marathi form changes with the ending
MR_FIXES = [("नंबर चा", "नंबरचा"), ("घर ला", "घरी"), ("घर चा", "घराचा"), ("घर चं", "घराचं"), ("घर पर्यंत", "घरापर्यंत"),
            ("कस्टमर ला", "कस्टमरला"), ("कस्टमर चा", "कस्टमरचा"), ("कस्टमर चं", "कस्टमरचं"),
            ("कस्टमर पर्यंत", "कस्टमरपर्यंत"), ("पिकअप ला", "पिकअपला"), ("पिकअप चा", "पिकअपचा")]

missing = [k for k in REPLIES if k not in MR_REPLIES] + [k for k in LABELS if k not in MR_LABELS] + \
          [k for k in HANDOFF if k not in MR_HANDOFF]
assert not missing, f"Marathi missing for: {missing}"  # every sentence must exist in every language
for _k, _v in MR_REPLIES.items():
    REPLIES[_k]["mr"] = _v
for _k, _v in MR_LABELS.items():
    LABELS[_k]["mr"] = _v
for _k, _v in MR_HANDOFF.items():
    HANDOFF[_k]["mr"] = _v
AND["mr"] = " आणि "
TRY_SAYING["mr"] = ["घरी चल", "स्टेशनला जायचंय", "कस्टमरला कॉल कर"]


def render(key: str, lang: str, values: dict[str, str] | None = None) -> str:
    text = REPLIES[key].get(lang) or REPLIES[key]["en"]
    for k, v in (values or {}).items():
        text = text.replace("{" + k + "}", v)
    if lang == "mr":
        for a, b in MR_FIXES:
            text = text.replace(a, b)
    return text


def label(kind: str, lang: str) -> str:
    return LABELS[kind].get(lang) or LABELS[kind]["en"]
