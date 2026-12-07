# DriveSafe: team setup and test guide (glass design build, 6 Dec 2026)

This zip has the full code (branch `feature/accuracy-marathi-bluetooth`, not yet pushed) and a ready APK:
`DriveSafe-glass-ui.apk`. The phone app talks to the backend on your laptop over a USB cable.

**What is new in this build:**
- **The new glass design**, light and dark, with a sun/moon button on the home screen.
- **Setup in 7 screens:** Welcome, Permissions, Language, Bike or car, City, Emergency contacts, All set.
- **Full screens** for an incoming call, the SOS countdown and the crash check.
- **Every pop-up closes:** the ✕ button, swipe down, tap outside, or Android back.
- **Marathi:** status lines in Marathi; "who called me?" with "call" written in English letters; "कट कर / नको" declines a
  call.
- **Better names:** a name the speech engine mishears (e.g. "Kaiyala" heard as "Kavaly") is still found.
- **Fixes:** the app no longer closes when DriveSafe is switched ON and OFF quickly, and the floating orb over Maps is
  no longer cut off.

**New in v4 (`DriveSafe-v4-orion-kannada.apk`, 7 Dec):**
- **"Orion" is the assistant's name.** DriveSafe acts only on sentences with it: "Orion, Aai ko call karo".
  - Chatter, laughter and the radio are ignored on the phone; nothing is sent anywhere.
  - No name needed for SOS words ("bachao", "help", "ಸಹಾಯ") or for answers to DriveSafe's own question ("हाँ",
    "ಹೌದು", a name).
  - The first answer right after switching ON doesn't need it either.
  - Saying only "Orion" makes DriveSafe answer "जी?" and wait 8 s for the request.
  - It's heard however speech-to-text writes it: "O Ryan", "ओरायन", "ಓರಿಯನ್".
- **Orion Mall stays a place.** "Orion Mall chalo" doesn't wake DriveSafe; "Orion, Orion Mall chalo" navigates there.
- **The "Orion" rule can be turned off** in ☰ ("Start with Orion"), e.g. for a noisy demo.
- **Kannada (ಕನ್ನಡ)** is a fourth language, for Bengaluru: setup, menu, every reply, yes/no (ಹೌದು / ಬೇಡ), calls
  ("ರಾಹುಲ್‌ಗೆ ಕಾಲ್ ಮಾಡು" finds "Rahul"), routes ("ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು"), SOS, crash check, incoming calls, and the
  phone's own SOS voice and SMS. Change by voice: "ಕನ್ನಡದಲ್ಲಿ ಮಾತಾಡು" / "Kannada mein bolo".
- **The Kannada sentences need a native speaker's check before the finale**
  (`backend/app/dialog/replies.py` KN_REPLIES, `src/app/copy.ts` kn).

**New in v3 (`DriveSafe-v3-menu.apk`, 7 Dec):**
- **☰ menu** (top-left): SOS, emergency contacts, Bluetooth headset, **Wispr Flow** on/off, language, bike/car,
  night theme, setup again, **Exit DriveSafe**. It closes with ✕, a swipe to the left, a tap outside, or back.
- **After ON**, DriveSafe asks for the language and bike/car every time. Permissions are asked only on the first
  start.
- **Language stays fixed** while ON: there's no auto-detect, so it doesn't flip in road noise. English means English
  only. Change it by voice: "मराठीत बोल", "English mein bolo", "speak in Hindi".
- **Settings by voice:** "मैं कार चला रहा हूँ" / "bike mode", "dark mode" / "light mode", "Wispr चालू करो" / "Wispr बंद".
- **Wispr Flow:**
  - With `WISPR_API_KEY` on the server, the rider's voice goes to Wispr Flow for speech-to-text (hands-free).
  - Without the key, a **Wispr box** appears on the home screen, and over Maps in the floating orb. The rider taps it,
    picks the Wispr Flow keyboard and speaks. DriveSafe takes words only from Wispr (its own mic is off) and answers
    out loud.
- **Back buttons** on the SOS countdown (= stop) and the crash check (= "I'm okay").

---

## 0. Quickest: the online server (no laptop, no cable)

The backend runs on Render: **https://drivesafe-api-6nfv.onrender.com**. Health check: `/api/health`. The website is on
the same address.
1. Install **`DriveSafe-v7-silero-orion-render.apk`** (`adb install -r DriveSafe-v7-silero-orion-render.apk`, or copy it to the phone and open it).
2. Open DriveSafe. It works on Wi-Fi or mobile data.

The free server **sleeps after 15 minutes with no use**. The first request after that takes up to ~50 seconds, so
open `https://drivesafe-api-6nfv.onrender.com/api/health` in a browser a minute before a demo. Daily usage limits are
set low on purpose.

**Deploys:** every push to `main` of the private repo `Krishna101211/Drive-safe_pvt` redeploys automatically
(`render.yaml`). The keys live only in Render's Environment settings.

The steps below are for running the backend on **your own laptop** instead (use `DriveSafe-glass-ui.apk`).

## 1. What you need (Windows)

| Tool | Version | Check |
|---|---|---|
| Python | 3.12 | `python --version` |
| Android platform-tools (adb) | any recent | `adb version` |
| An Android phone | Android 10+ | **Developer options → USB debugging ON** |
| Node.js + JDK 21 + Android SDK | only if you rebuild the APK | `node -v`, `java -version` |

**API keys:** the `.env` file is **not** in this zip, because keys are never shared in files. Ask the team lead for
the keys, or use your own:
- Sarvam AI (speech-to-text and voice, best for Hindi and Marathi): https://dashboard.sarvam.ai
- Groq (backup speech-to-text and the AI fallback): https://console.groq.com

## 2. Backend (once)

From the project folder, in PowerShell:
```powershell
copy .env.example .env        # then open .env and paste SARVAM_API_KEY=... and GROQ_API_KEY=...
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
```

## 3. Start the backend (every time you test)

```powershell
cd backend
$env:ALLOWED_ORIGINS="https://localhost,capacitor://localhost"
.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 3000 --env-file ../.env
```
Check the start-up line in the terminal. It must say:
```
speech-to-text ['sarvam', 'groq'] | voice sarvam
```
If it says **"key not set"**, the keys were not loaded:
- `.env` is missing or the keys are empty, or
- you forgot `--env-file ../.env`.

With no keys there is no voice, and setup keeps "loading".

**Two easy mistakes:**
- **No `ALLOWED_ORIGINS`:** the phone shows "सर्वर से नहीं जुड़ पा रहा". The backend refuses the app; its log shows
  `OPTIONS /api/v1/turn 405`.
- **No `--env-file ../.env`:** no voice. The backend does not read `.env` by itself.

## 4. Install the APK and connect the phone

Plug the phone in with a **data** cable and set USB mode to **File transfer**. Allow "USB debugging" on the phone.
```powershell
adb devices                                  # your phone must show as "device"
adb uninstall in.drivesafe.app               # only for a clean start (removes old data)
adb install -r DriveSafe-glass-ui.apk
adb reverse tcp:3000 tcp:3000                # the phone's 127.0.0.1:3000 -> this laptop's backend
```
- **Run `adb reverse` again every time the cable is plugged back in.** Without it, the app shows the
  "server not connected" screen.
- If adb also lists an emulator, add `-s <phone id>` to each adb command (e.g. `adb -s 649926fa install ...`).
- If Play Protect warns about the APK, tap **Install anyway**. It is a debug build.

Open **DriveSafe**. If it opened before the backend was running, close it fully and open it again.

## 5. Test checklist

Please report the screen and what you said, plus a screenshot if you can.

**Setup**
1. Welcome speaks a greeting, then tap **शुरू करें**.
2. Permissions: tap **सब अनुमति दें** and allow everything. Each row gets a ✓.
3. Language, Bike/Car and City: answer by **voice**, and once by **tap**. City: try **दूसरा** and say a city name.
4. Emergency contacts: search a name, or tap the mic and say a name. Pick up to 3. The 112/108/100/1033 buttons open
   the dialer.
5. The Android back gesture goes back one step.

**v3: menu, language, Wispr**
- a. Tap ON: the "before you start" sheet appears. Pick **English**: every label is English, and DriveSafe answers in English
  even if you speak Hindi.
- b. While ON, say "मराठीत बोल". The reply comes in Marathi, and the menu shows मराठी.
- c. Say "dark mode", then "मैं कार चला रहा हूँ". Check the theme and the vehicle in ☰.
- d. ☰ → Wispr Flow ON. Tap the Wispr box, choose the Wispr Flow keyboard, speak "Shivajinagar chalo", and DriveSafe
  answers. Then go to Maps: the floating orb shows the same box. Tap it, speak through Wispr, and DriveSafe answers.
  Tapping outside the box gives the keyboard back to Maps.
- e. ☰ → Bluetooth opens Android's Bluetooth screen. ☰ → Exit closes the app and the floating orb.
- f. SOS countdown: the ← button stops it. Crash check: ← means "I'm okay".

**v4: Orion and Kannada**
- g. Switch ON. Say "Rahul ko call karo" without the name: nothing happens. Say "Orion, Rahul ko call karo": it asks,
  and "हाँ" answers without the name.
- h. Say "Orion Mall chalo": nothing happens. Say "Orion, Orion Mall chalo": it asks to navigate there.
- i. Say "bachao" without the name: the SOS countdown starts. Say "ना" to stop it.
- j. Pick ಕನ್ನಡ after ON:
  - "Orion, ಕೋರಮಂಗಲಕ್ಕೆ ಹೋಗಬೇಕು" → "ಹೌದು"
  - "Orion, ಅಮ್ಮನಿಗೆ ಕಾಲ್ ಮಾಡು"
  - "Orion, ಯಾರು ಕಾಲ್ ಮಾಡಿದ್ರು?"

**Home** (switch **ON**)
6. Say "मुझे शिवाजीनगर जाना है" (or Marathi "शिवाजीनगरला जायचं आहे"). The yes/no card appears; say **हाँ / हो**, and
   Maps opens.
7. Close a card with **✕**, **swipe down**, **tap outside** or **back**. Closing a yes/no card = **ना** (nothing
   happens).
8. Over Maps: a single orb at the top centre. A question shows a white card with ना/हाँ. Tap the orb to come back.
9. Calls: "Kaiyala ला कॉल कर" should ask first, then call after हाँ.
10. "मला शेवटचा call कोणाचा होता?" / "किसने call किया था?" should say the name, or "unknown number" for an unsaved
    number.
11. Incoming call (ask a friend to call): DriveSafe asks "उचलू का?".
    - "हॅलो / हो" answers it.
    - "कट कर / नको / नंतर बोलतो" declines it and sends an SMS.
12. SOS button: an 8 s red countdown. Say **ना** to stop.
13. Shake the phone hard: the crash check "आप ठीक हैं?" with 20 s. Say **ठीक हूँ**.
14. Moon button: dark theme spreads across the screen; the sun button brings light back.
15. Back gesture on home: the app goes to the background and keeps listening. It does not close.

Nothing is ever called, sent or booked without your **हाँ**. The one exception is the crash or SOS countdown when
nobody answers. 112 is never dialled automatically; the dialer opens and you press call.

## 6. Run the tests

```powershell
cd backend;  .venv\Scripts\python -m pytest -q      # backend
cd ..;       npm install; npm test                  # app (79 tests); npm run typecheck
cd android;  .\gradlew :app:testDebugUnitTest       # Android unit tests
```

## 7. See every screen on a laptop (no phone needed)

```powershell
npm install
npm run dev          # backend on port 8000 for this, or set API_URL=http://localhost:3000
```
Then open these addresses in Chrome:
- `http://localhost:5173/?gallery=off&w=412` shows the home screen. Other screens: `listening`, `confirm`, `handoff`,
  `unclear`, `incoming`, `unknown`, `sos`, `crash`, `safety`, `menu`, `start`, `wispr`.
- Add `&theme=dark` for the dark theme and `&lang=en` or `&lang=mr` for English or Marathi.
- `http://localhost:5173/?app&step=0` opens the setup screens; steps go from 0 to 6, and the backend must be running.

## 8. Rebuild the APK yourself

```powershell
npm install
$env:VITE_API_BASE="http://127.0.0.1:3000,http://10.0.2.2:3000"; npm run build
npx cap sync android
cd android; .\gradlew assembleDebug       # -> android\app\build\outputs\apk\debug\app-debug.apk
```
`VITE_API_BASE` is required. Without it the app has no server address and always shows "server not connected".
Create `android\local.properties` with `sdk.dir=C:\\path\\to\\Android\\Sdk` if Gradle cannot find the SDK.

## 9. Where things are

| What | Where |
|---|---|
| Android screens (React) | `src/app/` (AppSetup, AppHome, glass.tsx, app.css, copy.ts) |
| Floating orb / card over other apps | `android/app/src/main/java/in/drivesafe/app/IslandService.java` |
| Calls, SOS, crash, headset (native) | `android/app/src/main/java/in/drivesafe/app/` |
| What DriveSafe understands and says | `backend/app/nlu/` (rules, lexicon, names), `backend/app/dialog/` |
| Design (all screens) | DriveSafe design canvas, page "Android · glass, all screens" |
