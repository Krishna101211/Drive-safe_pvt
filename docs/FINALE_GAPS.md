# Finale gap list: what the jury can poke at, and the fix (7 Dec 2026, finale 13 Dec)

How to use this: work top to bottom. **P0** must be done before the finale, **P1** should be, **P2** only if time
allows. "Claude" = can be built in the repo now; "Team" = needs people, a phone, or a decision.
Each row names the kind of judge who will ask (from the jury's public roles: road-safety founder, mobility and AI
investors, an ML leader, a product-community founder, a CPO, a tech journalist).

## P0: must fix before 13 Dec

| # | Gap (what a judge will find) | Who asks | Fix | Owner | Effort |
|---|---|---|---|---|---|
| 1 | **No numbers.** "How accurate is it in Kannada? What is the delay?" We have tests, not metrics. | ML leader, AI investors | Evaluation script: 200+ real rider sentences per language (spoken + text) → intent accuracy, wrong-action rate (target 0), wake-word hit/false-trigger rate, median and p90 time from "Orion" to reply on Render. One results table in the README and on a slide. | Claude (script, text set) + Team (record ~50 real voice clips per language) | 1 day |
| 2 | **Crash detection is unproven.** "A dropped phone? A pothole? A hard brake?" | Road-safety founder, journalist, ML leader | Test protocol: 20 phone drops onto a seat, 20 hard brakes, 20 pothole rides, 5 safe "falls" onto a mattress. Record triggered / not. Put the false-alarm and miss rates on a slide. Say clearly: the 20 s countdown + "I'm okay" makes a false alarm harmless. | Team (tests), Claude (log + table) | half day |
| 3 | **Render free server sleeps** (~50 s first reply). One cold start on stage kills the demo. | Everyone | During the finale: upgrade the Render service to Starter for the week, or a keep-awake ping every 10 min from a laptop; open `/api/health` before going on stage. | Team (decision: ~$7) | 10 min |
| 4 | **Public GitHub repo is old.** Judges read the repo; the glass UI, Orion, Kannada, Wispr are only in the private repo. | Investors, ML leader | Merge to the public repo `main` with a fresh README: video, screenshots, live link, test counts, real vs simulated. | Claude (README) + your OK to push | 2 h |
| 5 | **Kannada written by AI, not reviewed.** A Bengaluru jury will hear any mistake. | Bengaluru judges | A native Kannada speaker reads `backend/app/dialog/replies.py` (KN_REPLIES) and `src/app/copy.ts` (kn) and fixes wording; record 10 Kannada commands on the phone. | Team | 2 h |
| 6 | **No business answer.** "Who pays? Rider, Rapido, Swiggy, insurer?" | Mobility investor, CPO, journalist | One slide: B2B per-rider price for fleets (delivery / ride-hailing) + insurer angle (fewer phone-in-hand crashes); cost per rider per month from Sarvam + Groq usage (measured in #1). | Team (pricing), Claude (cost maths from logs) | 3 h |
| 7 | **No backup if the network fails on stage.** | Everyone | Record a 2-minute demo video now; keep the phone on a hotspot you control; show that SOS works with no internet (SMS). | Team | 1 h |
| 8 | **Demo script is not rehearsed in noise.** | Everyone | 3-minute script: Orion → route in Kannada → call with "हाँ" → incoming call declined by voice → crash countdown → SOS SMS arrives on a judge-visible phone. Rehearse 5× with traffic sound playing. | Team | half day |

## P1: should fix

| # | Gap | Who asks | Fix | Owner | Effort |
|---|---|---|---|---|---|
| 9 | **"Why not Google Assistant / Gemini?"** | AI investors, CPO | Slide + live proof: confirm-before-act (never calls the wrong person), works over Maps with the floating orb, crash SOS, Marathi/Kannada riders' phrasing, helmet button, declines calls with an SMS. | Team | 1 h |
| 10 | **Privacy answer.** "What audio, contacts and location leave the phone?" | Journalist, ML leader | In-app ☰ → "Privacy" screen + one slide: audio → our server → Sarvam, not stored; contacts stay on the phone (only the matched name is sent); location only in an SOS SMS; no account. | Claude (screen + text) | 2 h |
| 11 | **No sound when "Orion" is heard.** The rider can't look at the screen while riding, so they don't know DriveSafe woke up. | Product-community founder, CPO | A short soft chime (earcon) when the name is heard, a different one for "didn't understand". | Claude | 1 h |
| 12 | **Install friction.** Play Protect blocks the debug APK; "App not installed" between builds. Judges may try it themselves. | CPO, investors | One release signing key kept off git; a signed release APK; a QR code to the APK on the slide; a 3-line install card. | Claude (signing setup) + Team (key custody) | 2 h |
| 13 | **Wispr Flow depth.** Two investors on the jury backed Wispr Flow; they will ask how deep it goes. | AI investors | Email enterprise@wisprflow.ai today for API access; demo the Wispr box on home and over Maps; explain the hands-free path ready once a key arrives. | Team (email) | 30 min |
| 14 | **Offline behaviour unclear.** "What if there is no network on a highway?" | ML leader | Show: phone's own recogniser takes over, SOS SMS + call still work, DriveSafe says "no internet" once instead of failing silently. Test in airplane mode with SIM data off. | Team (test), Claude (fixes found) | 2 h |
| 15 | **Battery and data use unknown.** Riders ride 8–10 h. | CPO, mobility investor | Measure 1 h ON with screen off: battery %, MB used. Put on the slide. | Team | 1 h ride |
| 16 | **Liability wording.** "If SOS fails, who is responsible?" | Road-safety founder | Setup text + slide: DriveSafe assists, never replaces 112; 112 is never auto-dialled; contacts are told it is an automated alert. | Claude (text) | 30 min |

## P2: if time allows

| # | Gap | Fix | Owner |
|---|---|---|---|
| 17 | **Distraction** ("is the orb itself a distraction?") | Auto-dim screen while moving; everything by voice and earcon; show the screen is optional. | Claude |
| 18 | **Retention** ("why use it on day 8?") | Daily ride summary by voice: "Today 6 calls handled hands-free, 0 times touched the phone". | Claude |
| 19 | **Fleet view for B2B** | One web page for a fleet manager: riders safe / SOS alerts / crash checks (fake data clearly marked). | Claude |
| 20 | **Car drivers / Android Auto** | Answer: works through car Bluetooth today; Android Auto is not supported yet. | Team (slide) |
| 21 | **Voice-only setup time** | Time a first-time setup by voice only; aim under 2 minutes; show it. | Team |
| 22 | **Wake word in wind** | Record "Orion" at 30/40/60 km/h with and without a helmet headset; add any new spellings the engine produces to `orion_cases.json`. | Team + Claude |

## Already handled (say so confidently)

- "Orion" in 4 languages incl. mishearings; Orion Mall / Brigade Orion stay places; chatter and laughter ignored on the
  phone; SOS words and answers never need the name; "Orion haa / yes / ok / ji / ಹೌದು" all work as answers
  (backend/tests/test_orion_scenarios.py, src/core/orion_cases.json).
- Nothing is called, sent or booked without the rider's yes; 112 is never auto-dialled.
- Language stays fixed after ON (no flipping in road noise); English mode is English only; Kannada mode is Kannada only.
- Keys stay on the server; no audio stored.
