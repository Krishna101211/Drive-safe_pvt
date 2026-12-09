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
    "mapsOpened": {"hi": "गूगल मैप्स खोल दिया। जगह बोलिए; बंद करना हो तो ‘Orion, मैप बंद करो’।",
                   "en": "Google Maps is open. Say a place, or ‘Orion, close Maps’ to close it.",
                   "hinglish": "Google Maps खोल दिया। जगह बोलिए; बंद करना हो तो ‘Orion, maps band karo’।"},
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
    "sosArmed": {"hi": "{names} को मदद के लिए बुला रहा हूँ। रोकना हो तो ‘ना’ या ‘रुको’ बोलिए।",
                 "en": "Calling {names} for help. Say ‘no’ or ‘stop’ to cancel.",
                 "hinglish": "{names} को help के लिए बुला रहा हूँ। रोकना हो तो ‘ना’ या ‘रुको’ बोलिए।"},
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
    # ---- settings changed by voice ("मराठीत बोल", "dark mode", "Wispr चालू करो") ----
    "setLang": {"hi": "ठीक है, अब मैं हिंदी में बोलूँगा।", "en": "Okay, I'll speak English now.",
                "hinglish": "ठीक है, अब मैं Hindi में बोलूँगा।"},
    "setBike": {"hi": "ठीक है, अब बाइक के रास्ते दिखाऊँगा।", "en": "Okay, bike routes from now on.",
                "hinglish": "ठीक है, अब bike के रास्ते दिखाऊँगा।"},
    "setCar": {"hi": "ठीक है, अब कार के रास्ते दिखाऊँगा।", "en": "Okay, car routes from now on.",
               "hinglish": "ठीक है, अब car के रास्ते दिखाऊँगा।"},
    "setDark": {"hi": "रात की थीम लगा दी।", "en": "Night theme is on.", "hinglish": "Dark theme लगा दी।"},
    "setLight": {"hi": "दिन की थीम लगा दी।", "en": "Day theme is on.", "hinglish": "Light theme लगा दी।"},
    "setWisprOn": {"hi": "Wispr Flow चालू है। अब Wispr से बोलिए।", "en": "Wispr Flow is on. Speak through Wispr now.",
                   "hinglish": "Wispr Flow on है। अब Wispr से बोलिए।"},
    "setWisprOff": {"hi": "Wispr Flow बंद। अब मैं खुद सुनूँगा।", "en": "Wispr Flow is off. I'm listening myself again.",
                    "hinglish": "Wispr Flow off. अब मैं खुद सुनूँगा।"},
    "emergencySaved": {"hi": "{name} अब आपके इमरजेंसी कॉन्टैक्ट हैं।", "en": "{name} is now your emergency contact.",
                       "hinglish": "{name} अब आपके emergency contact हैं।"},
    "emergencyAlready": {"hi": "{name} पहले से इमरजेंसी कॉन्टैक्ट हैं।", "en": "{name} is already an emergency contact.",
                         "hinglish": "{name} पहले से emergency contact हैं।"},
    "emergencyFull": {"hi": "तीन इमरजेंसी कॉन्टैक्ट पहले से हैं। ऐप में एक हटाइए।",
                      "en": "You already have three emergency contacts. Remove one in the app first.",
                      "hinglish": "तीन emergency contact पहले से हैं। App में एक हटाइए।"},
    # ---- controls ----
    "cancelled": {"hi": "ठीक है, रद्द कर दिया।", "en": "Okay, cancelled.", "hinglish": "ठीक है, cancel कर दिया।"},
    "cantDoYet": {"hi": "यह मैं अभी नहीं कर सकता। रास्ता, कॉल, मैसेज और मदद में साथ दे सकता हूँ।",
                  "en": "I can't do that yet. I can help with routes, calls, messages and emergencies.",
                  "hinglish": "यह मैं अभी नहीं कर सकता। रास्ता, call, message और मदद में साथ दे सकता हूँ।"},
    "unwell": {"hi": "कृपया सुरक्षित जगह रुककर आराम कीजिए, पानी पीजिए। मदद चाहिए तो 'बचाओ' बोलिए।",
               "en": "Please stop somewhere safe, rest and drink water. Say 'help me' if you need help.",
               "hinglish": "Please safe जगह रुककर आराम कीजिए, पानी पीजिए। मदद चाहिए तो 'बचाओ' बोलिए।"},
    "accidentAhead": {"hi": "112 का डायल स्क्रीन खोल रहा हूँ। सुरक्षित जगह रुककर कॉल दबाइए।",
                      "en": "Opening the 112 dial screen. Stop somewhere safe and tap call.",
                      "hinglish": "112 का dial screen खोल रहा हूँ। Safe जगह रुककर call दबाइए।"},
    "appOpening": {"hi": "{app} खोल रहा हूँ।", "en": "Opening {app}.", "hinglish": "{app} खोल रहा हूँ।"},
    "backHere": {"hi": "जी, मैं यहाँ हूँ। बताइए, क्या करना है?", "en": "I'm here. What do you need?",
                 "hinglish": "जी, मैं यहाँ हूँ। बताइए, क्या करना है?"},
    "mapsBack": {"hi": "DriveSafe पर आ गया। नेविगेशन रोकना हो तो Maps में ✕ दबाइए।",
                 "en": "Back in DriveSafe. To stop the navigation, tap ✕ in Maps.",
                 "hinglish": "DriveSafe पर आ गया। Navigation रोकना हो तो Maps में ✕ दबाइए।"},
    "mapsClosed": {"hi": "ठीक है, मैप बंद कर दिया।", "en": "Okay, Maps closed.", "hinglish": "ठीक है, Maps बंद कर दिया।"},
    "appClosed": {"hi": "ठीक है, ऐप बंद कर दिया।", "en": "Okay, closed it.", "hinglish": "ठीक है, app बंद कर दिया।"},
    "ending": {"hi": "ड्राइव मोड बंद कर रहा हूँ।", "en": "Ending drive mode.", "hinglish": "Drive mode बंद कर रहा हूँ।"},
    "nothingToRepeat": {"hi": "दोहराने के लिए कुछ नहीं है।", "en": "There is nothing to repeat.",
                        "hinglish": "Repeat करने के लिए कुछ नहीं है।"},
    # ---- incoming call (Android): the phone rings, DriveSafe asks, हाँ answers, ना declines with an SMS ----
    "incomingCall": {"hi": "{name} का कॉल है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।",
                     "en": "{name} is calling. Say ‘answer’ or ‘decline’.",
                     "hinglish": "{name} का call है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।"},
    "incomingUnknown": {"hi": "अनजान नंबर से कॉल है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।",
                        "en": "A call from an unknown number. Say ‘answer’ or ‘decline’.",
                        "hinglish": "Unknown number से call है। उठाना हो तो ‘उठाओ’, काटना हो तो ‘काटो’ बोलिए।"},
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
    "handoff_maps": "मैप खुल गया · बंद करें: “Orion, मैप बंद करो”",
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
        "listening": "ऐकतोय", "confirm": "बोला: “Orion हो” किंवा “Orion नाही”", "handoff_maps": "मॅप उघडला · बंद करा: “Orion, नकाशा बंद कर”",
        "handoff_call": "कॉल स्क्रीन उघडली · हिरवं बटण दाबा", "handoff_message": "मेसेज तयार · पाठवा दाबा",
        "handoff_calling": "कॉल लागतोय", "handoff_sms": "मेसेज जातोय", "handoff_ride": "कॅब ॲप उघडलं · तिथे Confirm दाबा",
        "handoff_sos": "मदत बोलावतोय", "handoff_112": "112 चा कॉल स्क्रीन · हिरवं बटण दाबा",
        "sos_armed": "मदत बोलावतोय · थांबवायला नाही बोला", "crash_check": "तुम्ही ठीक आहात? · ठीक असाल तर हो बोला",
        "unclear": "पुन्हा बोला · प्रयत्न {used}/{max}", "gave_up": "थांबून पुन्हा प्रयत्न करा",
    },
    "en": {
        "listening": "Listening", "confirm": "Say “Orion yes” or “Orion no”", "handoff_maps": "Maps is open · To close: “Orion, close Maps”",
        "handoff_call": "Call screen open · Tap the green button", "handoff_message": "Message ready · Tap Send",
        "handoff_calling": "Calling", "handoff_sms": "Sending SMS", "handoff_ride": "Cab app open · Tap Confirm there",
        "handoff_sos": "Getting help", "handoff_112": "112 dial screen · Tap the green button",
        "sos_armed": "Calling for help · Say no to stop", "crash_check": "Are you okay? · Say yes if you are",
        "unclear": "Say it again · Try {used} of {max}", "gave_up": "Try again when you have stopped",
    },
}
# the app shows one language (lock_lang): Hindi / Hinglish riders get these instead of the two-language STATUS
STATUS_APP_HI = {
    "listening": "सुन रहा हूँ", "confirm": "बोलिए: “Orion हाँ” या “Orion ना”", "handoff_maps": "मैप खुल गया · बंद करें: “Orion, मैप बंद करो”",
    "handoff_call": "कॉल स्क्रीन खुली · हरा बटन दबाइए", "handoff_message": "मैसेज तैयार · भेजें दबाइए",
    "handoff_calling": "कॉल लग रहा है", "handoff_sms": "मैसेज जा रहा है", "handoff_ride": "कैब ऐप खुल गया · वहाँ Confirm दबाइए",
    "handoff_sos": "मदद बुलाई जा रही है", "handoff_112": "112 का कॉल स्क्रीन · हरा बटन दबाइए",
    "sos_armed": "मदद बुला रहा हूँ · रोकने के लिए ना बोलिए", "crash_check": "आप ठीक हैं? · ठीक हैं तो हाँ बोलिए",
    "unclear": "फिर से बोलिए · कोशिश {used}/{max}", "gave_up": "रुककर फिर कोशिश करें",
}
YES_NO_HINT = "हाँ या ना बोलिए · Say yes or no"
SOS_HINT = "रोकना हो तो ना या रुको बोलिए · Say no or stop"
CALL_HINT = "“उठाओ” या “काटो” बोलिए · Say answer or decline"
CRASH_HINT = "ठीक हैं तो हाँ बोलिए · Say हाँ if you are okay"

# The app's cards in ONE language (the language picked after ON; English = English only). The website keeps the
# bilingual lines above. Keys: the bilingual text or the default button word -> per language.
CARD_WORDS: dict[str, dict[str, str]] = {
    YES_NO_HINT: {"hi": "बोलिए: “Orion हाँ” या “Orion ना”", "hinglish": "बोलिए: “Orion हाँ” या “Orion ना”",
                  "mr": "बोला: “Orion हो” किंवा “Orion नाही”", "en": "Say “Orion yes” or “Orion no”",
                  "kn": "“Orion ಹೌದು” ಅಥವಾ “Orion ಬೇಡ” ಅನ್ನಿ"},
    SOS_HINT: {"hi": "रोकना हो तो “ना” या “रुको” बोलिए", "hinglish": "रोकना हो तो “ना” या “रुको” बोलिए",
               "mr": "थांबवायचं असेल तर “नाही” किंवा “थांबा” बोला", "en": "Say “no” or “stop” to cancel",
               "kn": "ನಿಲ್ಲಿಸಲು “ಬೇಡ” ಅಥವಾ “ನಿಲ್ಲಿಸು” ಅನ್ನಿ"},
    CRASH_HINT: {"hi": "ठीक हैं तो हाँ बोलिए", "hinglish": "ठीक हैं तो हाँ बोलिए", "mr": "ठीक असाल तर हो बोला", "en": "Say yes if you are okay",
                 "kn": "ಚೆನ್ನಾಗಿದ್ದರೆ “ಹೌದು” ಅನ್ನಿ"},
    # the ringing phone: "Orion" is not needed, and the buttons are the words to say
    CALL_HINT: {"hi": "बोलिए: “उठाओ” या “काटो”", "hinglish": "बोलिए: “उठाओ” या “काटो”", "mr": "बोला: “उचला” किंवा “कट करा”",
                "en": "Say “answer” or “decline”", "kn": "“ಎತ್ತು” ಅಥವಾ “ಕಟ್ ಮಾಡು” ಅನ್ನಿ"},
    "उठाओ": {"mr": "उचला", "en": "Answer", "kn": "ಎತ್ತು"},
    "काटो": {"mr": "कट करा", "en": "Decline", "kn": "ಕಟ್ ಮಾಡು"},
    "हाँ": {"mr": "हो", "en": "Yes", "kn": "ಹೌದು"},
    "ना": {"mr": "नाही", "en": "No", "kn": "ಬೇಡ"},
    "ठीक हूँ": {"mr": "ठीक आहे", "en": "I'm okay", "kn": "ಚೆನ್ನಾಗಿದ್ದೀನಿ"},
    "मदद": {"mr": "मदत", "en": "I need help", "kn": "ಸಹಾಯ ಬೇಕು"},
    "गिरने का झटका लगा · Hard fall detected": {"hi": "गिरने का झटका लगा", "hinglish": "गिरने का झटका लगा",
                                             "mr": "जोराचा धक्का बसला", "en": "Hard fall detected",
                                             "kn": "ಜೋರಾಗಿ ಬಿದ್ದ ಹಾಗಿದೆ"},
}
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
    "mr": ["घरी चल", "स्टेशनला जायचं आहे", "कस्टमरला फोन लाव"],  # Marathi / Kannada riders saw the English chips
    "kn": ["ಮನೆಗೆ ಹೋಗೋಣ", "ಸ್ಟೇಷನ್‌ಗೆ ಹೋಗಬೇಕು", "ಕಸ್ಟಮರ್‌ಗೆ ಕಾಲ್ ಮಾಡು"],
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
    "mapsOpened": "गूगल मॅप्स उघडलं. ठिकाण सांगा; बंद करायचं असेल तर ‘Orion, नकाशा बंद कर’.",
    "searching": "तुमच्या जवळ {query} दाखवतोय.",  # neutral: right for "दवाखाना" and "दवाखाने" alike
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
    "mapsClosed": "ठीक आहे, नकाशा बंद केला.",
    "appOpening": "{app} उघडतोय.",
    "backHere": "हो, मी इथे आहे. सांगा, काय करायचं?",
    "mapsBack": "DriveSafe वर आलो. नेव्हिगेशन थांबवायचं असेल तर Maps मध्ये ✕ दाबा.",
    "cantDoYet": "हे मी अजून करू शकत नाही. रस्ता, कॉल, मेसेज आणि मदतीत साथ देऊ शकतो.",
    "unwell": "कृपया सुरक्षित जागी थांबून आराम करा, पाणी प्या. मदत हवी असेल तर 'वाचवा' म्हणा.",
    "accidentAhead": "112 चा डायल स्क्रीन उघडतोय. सुरक्षित जागी थांबून कॉल दाबा.",
    "appClosed": "ठीक आहे, ॲप बंद केलं.",
    "ending": "ड्राइव्ह मोड बंद करतोय.",
    "nothingToRepeat": "पुन्हा सांगण्यासारखं काही नाही.",
    "incomingCall": "{name} चा कॉल आहे. उचलायचा असेल तर ‘उचला’, कट करायचा असेल तर ‘कट करा’ म्हणा.",
    "incomingUnknown": "अनोळखी नंबरवरून कॉल आहे. उचलायचा असेल तर ‘उचला’, कट करायचा असेल तर ‘कट करा’ म्हणा.",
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
    "sosArmed": "{names} ला मदतीसाठी बोलावतोय. थांबवायचं असेल तर ‘नाही’ किंवा ‘थांबा’ म्हणा.",
    "sosSent": "मदत बोलावली आहे. {name} ला कॉल लावतोय आणि लोकेशन पाठवलं आहे.",
    "sosSentNext": "मदत बोलावली आहे, लोकेशन पाठवलं आहे. {name} ला कॉल लावतोय, उचलला नाही तर {next} ला लावेन.",
    "sosNoContacts": "इमर्जन्सी कॉन्टॅक्ट सेव्ह नाही. 112 ची कॉल स्क्रीन उघडतोय, हिरवं बटण दाबा.",
    "sosCancelled": "ठीक आहे, मदतीचा कॉल थांबवला.",
    "sosWebCall": "{name} ला इमर्जन्सी कॉल करू?",
    "askWhoEmergency": "कोणाला इमर्जन्सी कॉन्टॅक्ट बनवू?",
    "confirmEmergency": "{name} ला इमर्जन्सी कॉन्टॅक्ट बनवू?",
    "setLang": "ठीक आहे, आता मी मराठीत बोलेन.",
    "setBike": "ठीक आहे, आता बाईकचे रस्ते दाखवेन.",
    "setCar": "ठीक आहे, आता कारचे रस्ते दाखवेन.",
    "setDark": "रात्रीची थीम लावली.",
    "setLight": "दिवसाची थीम लावली.",
    "setWisprOn": "Wispr Flow चालू केलं. आता Wispr मधून बोला.",
    "setWisprOff": "Wispr Flow बंद केलं. आता मी स्वतः ऐकतो.",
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


# ---------------- Kannada (kn) ----------------
# Spoken, everyday Bengaluru Kannada, polite ನೀವು form, short like the Hindi lines. Riders say ಕಾಲ್ / ಮೆಸೇಜ್ / ಮ್ಯಾಪ್ /
# ರೂಟ್ in Kannada too, so those stay. Places are joined with "ಕಡೆಗೆ" (towards), which fits a name in any letters.
KN_REPLIES: dict[str, str] = {
    "askWhat": "ಹೇಳಿ, ಏನು ಮಾಡಬೇಕು?",
    "askDest": "ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು?",
    "askNewDest": "ಸರಿ, ಹೊಸ ಜಾಗ ಹೇಳಿ.",
    "askPlace": "ಯಾವ ಜಾಗ ತೋರಿಸಲಿ?",
    "askQuery": "ಏನು ಹುಡುಕಲಿ? ಉದಾಹರಣೆಗೆ, ಪೆಟ್ರೋಲ್ ಬಂಕ್.",
    "askWhoCall": "ಯಾರಿಗೆ ಕಾಲ್ ಮಾಡಲಿ?",
    "askWhoMsg": "ಯಾರಿಗೆ ಮೆಸೇಜ್ ಕಳಿಸಲಿ?",
    "askMessage": "ಏನು ಬರೆಯಲಿ?",
    "askWhich": "ಯಾರು: {names}?",
    "confirmRoute": "{place} ಕಡೆಗೆ ಹೋಗೋಣವಾ?",
    "confirmRouteVia": "{stops} ಮೂಲಕ {place} ಕಡೆಗೆ ಹೋಗೋಣವಾ?",
    "confirmRouteFrom": "{origin} ಇಂದ {place} ಕಡೆಗೆ ಹೋಗೋಣವಾ?",
    "confirmChange": "ಈಗ {place} ಕಡೆಗೆ ಹೋಗೋಣವಾ?",
    "confirmCall": "{name} ಅವರಿಗೆ ಕಾಲ್ ಮಾಡಲಾ?",
    "confirmMessage": "{name} ಅವರಿಗೆ ಕಳಿಸಲಾ: “{message}”?",
    "routeStart": "{place} ಕಡೆಗೆ ದಾರಿ ಶುರು ಮಾಡ್ತಿದ್ದೀನಿ.",
    "routeVia": "{stops} ಮೂಲಕ {place} ಕಡೆಗೆ ದಾರಿ ಶುರು ಮಾಡ್ತಿದ್ದೀನಿ.",
    "routeChanged": "ಸರಿ, ಈಗ {place} ಕಡೆಗೆ ದಾರಿ ಶುರು ಮಾಡ್ತಿದ್ದೀನಿ.",
    "routeAvoid": "{avoid} ಬಿಟ್ಟು {place} ಕಡೆಗೆ ದಾರಿ ಶುರು ಮಾಡ್ತಿದ್ದೀನಿ.",
    "routeAvoidWeb": "{place} ದಾರಿ ತೆರೆಯುತ್ತಿದ್ದೀನಿ. {avoid} ಬಿಡಬೇಕಾದರೆ ಮ್ಯಾಪ್‌ನಲ್ಲಿ ರೂಟ್ ಆಪ್ಷನ್ ಆಯ್ಕೆ ಮಾಡಿ.",
    "routeFrom": "{origin} ಇಂದ {place} ವರೆಗಿನ ದಾರಿ ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "mapsOpened": "ಗೂಗಲ್ ಮ್ಯಾಪ್ಸ್ ತೆರೆಯಿತು. ಜಾಗ ಹೇಳಿ; ಮುಚ್ಚಬೇಕಾದರೆ ‘Orion, ಮ್ಯಾಪ್ ಬಂದ್ ಮಾಡು’.",
    "searching": "ಹತ್ತಿರದ {query} ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "showPlace": "{place} ಮ್ಯಾಪ್‌ನಲ್ಲಿ ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "trafficHere": "ಹತ್ತಿರದ ಟ್ರಾಫಿಕ್ ಮ್ಯಾಪ್‌ನಲ್ಲಿ ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "trafficTo": "{place} ವರೆಗಿನ ಟ್ರಾಫಿಕ್ ಮ್ಯಾಪ್‌ನಲ್ಲಿ ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "routeInfo": "{place} ದೂರ ಮತ್ತು ಸಮಯ ಮ್ಯಾಪ್‌ನಲ್ಲಿ ತೋರಿಸ್ತಿದ್ದೀನಿ.",
    "callingNow": "{name} ಅವರಿಗೆ ಕಾಲ್ ಮಾಡ್ತಿದ್ದೀನಿ.",
    "smsSending": "{name} ಅವರಿಗೆ ಮೆಸೇಜ್ ಕಳಿಸ್ತಿದ್ದೀನಿ.",
    "callOpening": "ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯುತ್ತಿದ್ದೀನಿ.",
    "messageOpening": "ಮೆಸೇಜ್ ಬರೆದಿದ್ದೀನಿ. ಕಳಿಸು ಒತ್ತಿ.",
    "unclear": "ಕ್ಷಮಿಸಿ, ಅರ್ಥ ಆಗಲಿಲ್ಲ. ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ.",
    "gaveUp": "ಸರಿ, ನಿಂತ ಮೇಲೆ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ.",
    "onlyMaps": "ಈಗ ನಾನು ದಾರಿ ಮತ್ತು ಜಾಗ ಮಾತ್ರ ಹುಡುಕಬಲ್ಲೆ. ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು?",
    "confirmRide": "{place} ಕಡೆಗೆ {app} ತೆರೆಯಲಾ?",
    "rideOpening": "{app} ತೆರೆಯುತ್ತಿದ್ದೀನಿ. ಅಲ್ಲಿ Confirm ಒತ್ತಿ.",
    "rideOpenApp": "{app} ತೆರೆಯುತ್ತಿದ್ದೀನಿ.",
    "notYet": "ಇದು ಇನ್ನೂ ಆಗಲ್ಲ. ದಾರಿ, ಕಾಲ್ ಅಥವಾ ಮೆಸೇಜ್ ಹೇಳಿ.",
    "noHome": "ಮನೆ ವಿಳಾಸ ಸೇವ್ ಆಗಿಲ್ಲ. ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು?",
    "noAddress": "ಕಸ್ಟಮರ್ ವಿಳಾಸ ಸಿಗಲಿಲ್ಲ. ಎಲ್ಲಿಗೆ ಹೋಗಬೇಕು?",
    "noPhone": "ಕಸ್ಟಮರ್ ನಂಬರ್ ಸಿಗಲಿಲ್ಲ.",
    "notFound": "{name} ಸಿಗಲಿಲ್ಲ. ಹೆಸರು ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ.",
    "cancelled": "ಸರಿ, ಕ್ಯಾನ್ಸಲ್ ಮಾಡಿದೆ.",
    "mapsClosed": "ಸರಿ, ಮ್ಯಾಪ್ ಬಂದ್ ಮಾಡಿದೆ.",
    "appOpening": "{app} ತೆರೆಯುತ್ತಿದ್ದೀನಿ.",
    "backHere": "ಹೌದು, ನಾನು ಇಲ್ಲೇ ಇದ್ದೀನಿ. ಹೇಳಿ, ಏನು ಮಾಡಬೇಕು?",
    "mapsBack": "DriveSafe ಗೆ ಬಂದೆ. ನ್ಯಾವಿಗೇಶನ್ ನಿಲ್ಲಿಸಲು Maps ನಲ್ಲಿ ✕ ಒತ್ತಿ.",
    "cantDoYet": "ಇದನ್ನು ನಾನು ಇನ್ನೂ ಮಾಡಲಾರೆ. ದಾರಿ, ಕಾಲ್, ಮೆಸೇಜ್ ಮತ್ತು ಸಹಾಯದಲ್ಲಿ ಜೊತೆಗಿರುತ್ತೇನೆ.",
    "unwell": "ದಯವಿಟ್ಟು ಸುರಕ್ಷಿತ ಜಾಗದಲ್ಲಿ ನಿಂತು ವಿಶ್ರಾಂತಿ ತೆಗೆದುಕೊಳ್ಳಿ, ನೀರು ಕುಡಿಯಿರಿ. ಸಹಾಯ ಬೇಕಿದ್ದರೆ 'ಕಾಪಾಡಿ' ಎನ್ನಿ.",
    "accidentAhead": "112 ಡಯಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯುತ್ತಿದ್ದೇನೆ. ಸುರಕ್ಷಿತ ಜಾಗದಲ್ಲಿ ನಿಂತು ಕಾಲ್ ಒತ್ತಿ.",
    "appClosed": "ಸರಿ, ಆ್ಯಪ್ ಬಂದ್ ಮಾಡಿದೆ.",
    "ending": "ಡ್ರೈವ್ ಮೋಡ್ ನಿಲ್ಲಿಸ್ತಿದ್ದೀನಿ.",
    "nothingToRepeat": "ಮತ್ತೆ ಹೇಳೋಕೆ ಏನೂ ಇಲ್ಲ.",
    "incomingCall": "{name} ಅವರ ಕಾಲ್ ಬರ್ತಿದೆ. ಎತ್ತಬೇಕಾದರೆ ‘ಎತ್ತು’, ಕಟ್ ಮಾಡಬೇಕಾದರೆ ‘ಕಟ್ ಮಾಡು’ ಅನ್ನಿ.",
    "incomingUnknown": "ಗೊತ್ತಿಲ್ಲದ ನಂಬರ್‌ನಿಂದ ಕಾಲ್ ಬರ್ತಿದೆ. ಎತ್ತಬೇಕಾದರೆ ‘ಎತ್ತು’, ಕಟ್ ಮಾಡಬೇಕಾದರೆ ‘ಕಟ್ ಮಾಡು’ ಅನ್ನಿ.",
    "answeringCall": "ಕಾಲ್ ಎತ್ತುತ್ತಿದ್ದೀನಿ.",
    "callDeclined": "ಸರಿ, ಕಾಲ್ ಕಟ್ ಮಾಡಿದೆ, ಆಮೇಲೆ ಕಾಲ್ ಮಾಡ್ತೀನಿ ಅಂತ ಮೆಸೇಜ್ ಕಳಿಸಿದೆ.",
    "callDeclinedNoSms": "ಸರಿ, ಕಾಲ್ ಕಟ್ ಮಾಡಿದೆ.",
    "callbackSms": "ಗಾಡಿ ಓಡಿಸ್ತಿದ್ದೀನಿ, ಆಮೇಲೆ ಕಾಲ್ ಮಾಡ್ತೀನಿ. (Riding, will call back)",
    "lastMissedCall": "ಕೊನೆಯ ಮಿಸ್ಡ್ ಕಾಲ್ {name} ಅವರದು, {ago}. ವಾಪಸ್ ಕಾಲ್ ಮಾಡಲಾ?",
    "lastIncomingCall": "ಕೊನೆಯ ಕಾಲ್ {name} ಅವರದು, {ago}. ವಾಪಸ್ ಕಾಲ್ ಮಾಡಲಾ?",
    "noRecentCalls": "ಇತ್ತೀಚೆಗೆ ಯಾವ ಕಾಲ್ ಬಂದಿಲ್ಲ.",
    "noCallLog": "ಕಾಲ್ ಲಾಗ್ ನೋಡೋಕೆ ಅನುಮತಿ ಇಲ್ಲ.",
    "unclearNoisy": "ತುಂಬಾ ಗದ್ದಲ ಇದೆ. ಫೋನ್ ಹತ್ತಿರ, ಜೋರಾಗಿ ಮಾತಾಡಿ.",
    "crashCheck": "ನೀವು ಚೆನ್ನಾಗಿದ್ದೀರಾ? ಚೆನ್ನಾಗಿದ್ದರೆ ಹೌದು ಅನ್ನಿ.",
    "crashOk": "ಸರಿ. ನಿಧಾನವಾಗಿ ಓಡಿಸಿ.",
    "sosArmed": "{names} ಅವರನ್ನು ಸಹಾಯಕ್ಕೆ ಕರೆಯುತ್ತಿದ್ದೀನಿ. ನಿಲ್ಲಿಸಬೇಕಾದರೆ ‘ಬೇಡ’ ಅಥವಾ ‘ನಿಲ್ಲಿಸು’ ಅನ್ನಿ.",
    "sosSent": "ಸಹಾಯ ಕರೆದಿದ್ದೀನಿ. {name} ಅವರಿಗೆ ಕಾಲ್ ಮಾಡ್ತಿದ್ದೀನಿ, ಲೊಕೇಶನ್ ಕಳಿಸಿದ್ದೀನಿ.",
    "sosSentNext": "ಸಹಾಯ ಕರೆದಿದ್ದೀನಿ, ಲೊಕೇಶನ್ ಕಳಿಸಿದ್ದೀನಿ. {name} ಅವರಿಗೆ ಕಾಲ್ ಮಾಡ್ತಿದ್ದೀನಿ, ಎತ್ತದಿದ್ದರೆ {next} ಅವರಿಗೆ ಮಾಡ್ತೀನಿ.",
    "sosNoContacts": "ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್ ಸೇವ್ ಆಗಿಲ್ಲ. 112 ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯುತ್ತಿದ್ದೀನಿ, ಹಸಿರು ಬಟನ್ ಒತ್ತಿ.",
    "sosCancelled": "ಸರಿ, ಸಹಾಯದ ಕಾಲ್ ನಿಲ್ಲಿಸಿದೆ.",
    "sosWebCall": "{name} ಅವರಿಗೆ ಎಮರ್ಜೆನ್ಸಿ ಕಾಲ್ ಮಾಡಲಾ?",
    "askWhoEmergency": "ಯಾರನ್ನು ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್ ಮಾಡಲಿ?",
    "confirmEmergency": "{name} ಅವರನ್ನು ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್ ಮಾಡಲಾ?",
    "setLang": "ಸರಿ, ಈಗಿಂದ ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡ್ತೀನಿ.",
    "setBike": "ಸರಿ, ಈಗಿಂದ ಬೈಕ್ ದಾರಿ ತೋರಿಸ್ತೀನಿ.",
    "setCar": "ಸರಿ, ಈಗಿಂದ ಕಾರ್ ದಾರಿ ತೋರಿಸ್ತೀನಿ.",
    "setDark": "ರಾತ್ರಿ ಥೀಮ್ ಹಾಕಿದೆ.",
    "setLight": "ಹಗಲು ಥೀಮ್ ಹಾಕಿದೆ.",
    "setWisprOn": "Wispr Flow ಆನ್ ಆಗಿದೆ. ಈಗ Wispr ಮೂಲಕ ಮಾತಾಡಿ.",
    "setWisprOff": "Wispr Flow ಆಫ್ ಆಯ್ತು. ಈಗ ನಾನೇ ಕೇಳ್ತೀನಿ.",
    "emergencySaved": "{name} ಈಗ ನಿಮ್ಮ ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್.",
    "emergencyAlready": "{name} ಈಗಾಗಲೇ ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್ ಆಗಿದ್ದಾರೆ.",
    "emergencyFull": "ಮೂರು ಎಮರ್ಜೆನ್ಸಿ ಕಾಂಟ್ಯಾಕ್ಟ್ ಈಗಾಗಲೇ ಇದ್ದಾರೆ. ಆ್ಯಪ್‌ನಲ್ಲಿ ಒಬ್ಬರನ್ನು ತೆಗೆಯಿರಿ.",
}
KN_LABELS = {"customer": "ಕಸ್ಟಮರ್", "home": "ಮನೆ", "pickup": "ಪಿಕಪ್", "tolls": "ಟೋಲ್", "highways": "ಹೈವೇ",
             "two_wheeler": "ಬೈಕ್ ದಾರಿ", "driving": "ಕಾರ್ ದಾರಿ", "walking": "ನಡೆಯುವ ದಾರಿ", "transit": "ಬಸ್ / ಮೆಟ್ರೋ"}
KN_HANDOFF = {
    "maps": ("ಗೂಗಲ್ ಮ್ಯಾಪ್ಸ್", "ಮ್ಯಾಪ್ಸ್ ತೆರೆಯಿರಿ", "ಮ್ಯಾಪ್ಸ್ ತೆರೆಯದಿದ್ದರೆ ಒತ್ತಿ"),
    "call": ("ಫೋನ್", "ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯಿರಿ", "ಹಸಿರು ಬಟನ್ ಒತ್ತಿ ಕಾಲ್ ಮಾಡಿ"),
    "calling": ("ಫೋನ್", "ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯಿರಿ", "ಕಾಲ್ ತಾನಾಗಿಯೇ ಹೋಗ್ತಿದೆ"),
    "sms": ("SMS", "SMS ತೆರೆಯಿರಿ", "ಮೆಸೇಜ್ SMS ಮೂಲಕ ತಾನಾಗಿಯೇ ಹೋಗ್ತಿದೆ"),
    "ride": ("ಕ್ಯಾಬ್", "ಆ್ಯಪ್ ತೆರೆಯಿರಿ", "ಅಲ್ಲಿ Confirm ಒತ್ತಿ, DriveSafe ತಾನಾಗಿ ಬುಕ್ ಮಾಡಲ್ಲ"),
    "telegram": ("ಟೆಲಿಗ್ರಾಮ್", "Telegram ತೆರೆಯಿರಿ", "Telegram ನಲ್ಲಿ ಕಳಿಸು ಒತ್ತಿ"),
    "sos": ("ಎಮರ್ಜೆನ್ಸಿ", "ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯಿರಿ", "ಲೊಕೇಶನ್ SMS ಎಲ್ಲರಿಗೂ ಹೋಯ್ತು, ಮೊದಲ ಕಾಂಟ್ಯಾಕ್ಟ್‌ಗೆ ಕಾಲ್ ಹೋಗ್ತಿದೆ"),
    "sos112": ("ಎಮರ್ಜೆನ್ಸಿ", "112 ಡಯಲ್ ಮಾಡಿ", "ಹಸಿರು ಬಟನ್ ಒತ್ತಿ 112 ಗೆ ಕಾಲ್ ಮಾಡಿ"),
}
_kn_missing = [k for k in REPLIES if k not in KN_REPLIES] + [k for k in LABELS if k not in KN_LABELS] + \
              [k for k in HANDOFF if k not in KN_HANDOFF]
assert not _kn_missing, f"Kannada missing for: {_kn_missing}"  # every sentence must exist in every language
for _k, _v in KN_REPLIES.items():
    REPLIES[_k]["kn"] = _v
for _k, _v in KN_LABELS.items():
    LABELS[_k]["kn"] = _v
for _k, _v in KN_HANDOFF.items():
    HANDOFF[_k]["kn"] = _v
AND["kn"] = " ಮತ್ತು "
TRY_SAYING["kn"] = ["ಮನೆಗೆ ಹೋಗೋಣ", "ಸ್ಟೇಷನ್‌ಗೆ ಹೋಗಬೇಕು", "ಕಸ್ಟಮರ್‌ಗೆ ಕಾಲ್ ಮಾಡು"]
AGO["kn"] = ("ಈಗಷ್ಟೇ", "{n} ನಿಮಿಷದ ಹಿಂದೆ", "{n} ಗಂಟೆ ಹಿಂದೆ", "ನಿನ್ನೆ", "{n} ದಿನದ ಹಿಂದೆ")
UNKNOWN_CALLER["kn"] = "ಗೊತ್ತಿಲ್ಲದ ನಂಬರ್"
STATUS_LANG["kn"] = {
    "listening": "ಕೇಳ್ತಿದ್ದೀನಿ", "confirm": "“Orion ಹೌದು” ಅಥವಾ “Orion ಬೇಡ” ಅನ್ನಿ", "handoff_maps": "ಮ್ಯಾಪ್ ತೆರೆಯಿತು · ಮುಚ್ಚಲು: “Orion, ಮ್ಯಾಪ್ ಬಂದ್ ಮಾಡು”",
    "handoff_call": "ಕಾಲ್ ಸ್ಕ್ರೀನ್ ತೆರೆಯಿತು · ಹಸಿರು ಬಟನ್ ಒತ್ತಿ", "handoff_message": "ಮೆಸೇಜ್ ರೆಡಿ · ಕಳಿಸು ಒತ್ತಿ",
    "handoff_calling": "ಕಾಲ್ ಹೋಗ್ತಿದೆ", "handoff_sms": "ಮೆಸೇಜ್ ಹೋಗ್ತಿದೆ", "handoff_ride": "ಕ್ಯಾಬ್ ಆ್ಯಪ್ ತೆರೆಯಿತು · ಅಲ್ಲಿ Confirm ಒತ್ತಿ",
    "handoff_sos": "ಸಹಾಯ ಕರೆಯುತ್ತಿದ್ದೀನಿ", "handoff_112": "112 ಕಾಲ್ ಸ್ಕ್ರೀನ್ · ಹಸಿರು ಬಟನ್ ಒತ್ತಿ",
    "sos_armed": "ಸಹಾಯ ಕರೆಯುತ್ತಿದ್ದೀನಿ · ನಿಲ್ಲಿಸಲು ಬೇಡ ಅನ್ನಿ", "crash_check": "ಚೆನ್ನಾಗಿದ್ದೀರಾ? · ಹೌದು ಅನ್ನಿ",
    "unclear": "ಇನ್ನೊಮ್ಮೆ ಹೇಳಿ · ಪ್ರಯತ್ನ {used}/{max}", "gave_up": "ನಿಂತ ಮೇಲೆ ಮತ್ತೆ ಪ್ರಯತ್ನಿಸಿ",
}
for _text, _kn in ((YES_NO_HINT, "“Orion ಹೌದು” ಅಥವಾ “Orion ಬೇಡ” ಅನ್ನಿ"), (SOS_HINT, "ನಿಲ್ಲಿಸಲು ಬೇಡ ಅನ್ನಿ"), (CRASH_HINT, "ಚೆನ್ನಾಗಿದ್ದರೆ ಹೌದು ಅನ್ನಿ"),
                   ("हाँ", "ಹೌದು"), ("ना", "ಬೇಡ"), ("ठीक हूँ", "ಚೆನ್ನಾಗಿದ್ದೀನಿ"), ("मदद", "ಸಹಾಯ ಬೇಕು"),
                   ("गिरने का झटका लगा · Hard fall detected", "ಜೋರಾಗಿ ಬಿದ್ದ ಹಾಗಿದೆ")):
    CARD_WORDS[_text]["kn"] = _kn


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
