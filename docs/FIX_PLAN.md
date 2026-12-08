# DriveSafe fix plan (8 Dec 2026)

## Status (end of 8 Dec)

| Items | Status | Proof |
|---|---|---|
| A1–A6 wrong actions | **Done** | `tests/test_fix_plan_a.py` (55 cases, hi / mr / en / kn, with guards) |
| B1–B10 understanding gaps | **Done** | `tests/test_fix_plan_b.py` (26 cases) |
| D1 per-phone limits | **Done** (app sends `X-Device-Id`) | `tests/test_five_phones.py`; 20 voice clips in a row, no 429 |
| D2 budgets | **Done** in `render.yaml` (check Render's Environment page picked them up) | — |
| C3 key self-test | **Done**: `GET /api/v1/selftest`. **Found and fixed:** Groq retired both Llama backups (404), so the AI fallback never worked live; now `gpt-oss-120b` + `qwen3.8-27b`, all 3 models answer. `GROQ_LLM_MODEL` env added | live self-test: all OK |
| E1 swipe away / E5 dual SIM | **Done** (Java), needs a phone check | builds, 34 Java tests pass |
| C1 Orion on the server | **Not done on purpose**: the app already enforces it on every spoken path; a second gate would need a copy of the app's windows and exceptions and drift (as the two SOS checks did) | controller tests |
| D3 keep-awake, E2–E4, C4 recordings, C2 / F2 / F4 merges, D4 / D5 | Open (phone checks, team work, after the finale) | — |

Every change was checked against a snapshot of 744 answers (372 sentences, with and without Maps guiding): only the
target sentences changed.

Plan only: nothing here is changed yet. Each item says what breaks, **why** it breaks (the code path), **where** the
change goes, **how** to fix it, and **how we prove it** (a test). Evidence is from this session:
- 36 everyday sentences through the server with the AI switched off (the worst case: Groq busy);
- 20 real voice clips, Indian-accent English **male (Ravi) and female (Heera)**, through the full pipeline
  (`/api/v1/voice-turn`: audio → Sarvam → place correction → wake check → understanding);
- 5 simulated phones sending 15 turns at the same moment.

## How a sentence travels (so the "why" makes sense)

1. **Phone** (`VoiceDetector.java` + `SileroGate.java`): records one sentence; `OrionSpotter.java` listens for "Orion".
2. **App gate** (`src/core/driveController.ts` `handleUtterance` + `src/core/wake.ts`): no "Orion" → dropped on the
   phone, except SOS words, an open question, a ringing call, typed Wispr text.
3. **Server** (`backend/app/api.py` → `services/speech.py`): audio gate → Sarvam `saaras:v4` → (Groq Whisper backup)
   → `nlu/vocab.py` place correction.
4. **Engine** (`backend/app/dialog/engine.py` `run`): strips "Orion" → close command → instant controls → settings →
   `understand_text`: Groq AI (3 models) → `nlu/rules.py` (+ phrase table) → `nlu/semantic.py` meaning layer.
5. **Decide** (`engine.py` `route` / `call` / `message` / SOS) → reply, card, action → app speaks and acts.

## What the voice test showed

| Check | Result |
|---|---|
| Sarvam on Indian-accent male and female voices | 19/19 transcribed correctly (one clip blocked by our own limit, see A7) |
| "Orion" in the transcript | Always written "Orion" by Sarvam for these voices |
| Mixed speech ("मुझे Koramangala जाना है", "Orion Han") | Correct |
| Groq AI under load (5 phones) | 15 turns in 2.6 s, no errors; 2 rate-limits absorbed by backup models |
| Groq **Whisper** (speech backup) | Not exercised: it only runs when Sarvam fails (see C3) |
| Hindi / Marathi / Kannada **audio** | Not tested: this laptop has no voices for them (see C4) |

---

## A. Wrong action or wrong meaning (fix first)

| # | What breaks | Why | Where | How | Proof |
|---|---|---|---|---|---|
| A1 | A message with "नहीं" inside ("राहुल को मैसेज करो कि आज **नहीं** आ पाऊँगा…") becomes "अब कल सुबह चलें?" | `rules._one` treats any "nahi/नहीं + more words" as "change destination" before it looks at call/message words | `backend/app/nlu/rules.py` `_one` | Only treat "नहीं, X" as a correction when the sentence has no call/message words AND an open route question (or the "नहीं" is the first word) | test: message with नहीं stays a message, in hi / mr ("नाही") / en ("not") |
| A2 | "मम्मी को कॉल **मत** करना" → "अब करना चलें?"; "कोरमंगला मत जाना" → "कोरमंगला चलें?" | No rule knows negation: "मत" is not a word the rules handle, so the leftover words become a place | `rules.py` (new `is_negated`) + `lexicon.py` (NEGATION: मत, mat, ना करो, don't, नको, ಬೇಡ) | A negated request → "ठीक है, नहीं करूँगा" (cancel), never an action | tests in 4 languages |
| A3 | "किसी का **एक्सीडेंट** हुआ है सामने" starts SOS and calls the rider's mother | "accident hua" is in `SOS_STRONG`; the rules don't see "किसी का" (someone else) | `rules.is_sos` + `lexicon.py` (OTHER_PERSON: किसी का, उसका, सामने, someone, ಯಾರೋ) | Someone else's accident → offer "112 या एम्बुलेंस का नंबर खोलूँ?" (a yes/no card), never the rider's own SOS | test both ways |
| A4 | "Orion, रास्ता बंद है" (the road is closed) closes Maps mid-ride | `close_target` accepts "बंद" with "रास्ता" as "close Maps"; a statement ("है") is not a question word | `rules.close_target` | Close only on an imperative (करो, कर दो, karo, exit, close, ಮಾಡು); "…बंद है" is a statement → ignore | tests: "रास्ता बंद है" ≠ close; "मैप बंद करो" = close |
| A5 | "गाड़ी खराब हो गई" / "पंक्चर हो गया" read as **yes** | "हो" is a Marathi yes word; the yes check finds it inside the sentence | `rules.parse_yes_no` | Yes/no only when the yes word is the whole answer or the start ("हो, …"); then add BREAKDOWN → nearby "puncture repair shop" / "bike repair shop" | tests: breakdown → nearby search; "हो" alone still yes (mr) |
| A6 | "राहुल को बोलो दुकान बंद है" may close Maps instead of sending the message | Close check runs before message understanding | `engine.run` order | Skip the close check when the sentence has message/call words | test |

## B. Understanding gaps (wrong but safe: "समझ नहीं आया")

| # | What breaks | Why | Where | How |
|---|---|---|---|---|
| B1 | "अस्पताल" / "मेट्रो" said alone → not understood | A bare kind of place has no command word, rules return unknown | `rules._one` | A bare place kind (`places.kind_of`) → nearby search |
| B2 | "9876543210 पर कॉल करो" → "नहीं मिले" | Contact matching only looks up names | `engine.call` | Digits (10, or +91…) → call that number (still with the "हाँ" card) |
| B3 | "मैं पाँच मिनट में पहुँचूँगा, **राहुल को बोल दो**" → contact not found | Message rule expects the name first | `rules.contact_and_message` | Also accept "…, NAME को बोल दो" at the end |
| B4 | "अरे यार वो जो है ना कोरमंगला वहाँ चलो" → "जो कोरमंगला चलें?" | "जो", "वो", "वहाँ", "है ना" are not fillers | `lexicon.FILLERS` | Add spoken fillers in hi / mr / kn |
| B5 | "वापस चलो" / "जहाँ से आया था वहीं" → Maps searches "वापस" | No "go back" idea | `rules` + `engine.route` | Without a saved origin, ask "कहाँ जाना है?" instead of searching the word |
| B6 | "कोरमंगला जाऊँ क्या?" → not understood | Question form | `lexicon.NAV` | Add जाऊँ, जाऊं, jaun, जाऊ |
| B7 | Music, weather, petrol price, reminders → "समझ नहीं आया" | Misleading: we understood, we just can't | `rules` + `replies.py` | New reply "यह मैं अभी नहीं कर सकता" for known out-of-scope requests |
| B8 | "मुझे चक्कर आ रहा है" → not understood | Feeling unwell is not a known request | `lexicon` + engine | Offer: "रुककर आराम कीजिए। मदद चाहिए तो 'बचाओ' बोलिए" |
| B9 | Card shows the AI's spelling ("**कौ**रमंगला चलें?") or lower case ("silk board चलें?") | The card uses the AI's `destination`, not the rider's words | `engine.route` (`said`) | Show the rider's own words (`rules.extract_place` on the transcript) when they match the AI's place by sound; the AI's form only goes to Maps |
| B10 | While navigating, "रास्ते में पेट्रोल पंप" replaces the route with a nearby search | No "add a stop to the current route" path | `engine` | With `navigating` set: route to the current destination via the nearby place (Maps supports one stop in an intent) |

## C. Keys, languages, accents

| # | What | Why | Where | How |
|---|---|---|---|---|
| C1 | "Orion" must be said before every request | Today only the **app** enforces it; the server accepts any text (fine for typed Wispr, but any other client skips it) | `engine.run` + `TurnRequest` | Add `wake_required` to the request; the server then refuses a request without the name (SOS, open question, ringing call excepted), so the app and server agree |
| C2 | One place for word lists | "Orion" spellings, SOS words, yes/no words live twice: `wake.ts` and `lexicon.py`. A fix in one is missed in the other (e.g. SOS rules differ today) | new `shared/lexicon.json` | One JSON file read by both (Vite imports it; Python loads it); delete the duplicated lists |
| C3 | Prove both keys work | Groq Whisper only runs when Sarvam fails, so a broken Groq speech key would go unnoticed until the worst moment | `api.py` + `speech.py` | A self-test endpoint (rate-limited, no secrets in the answer): a 1 s built-in clip through each engine + one AI call; returns ok / error per provider. Also allow `engine=groq` on `/transcribe` for testing |
| C4 | Hindi, Marathi, Kannada audio | Not tested with real voices (only English-India voices on this laptop) | `backend/tests/audio/` | Team records 10 commands each, male + female, per language (40 × 2 clips); a script runs them through `/voice-turn` and prints a score table. Kannada needs a native speaker |
| C5 | Reply language | Locked after ON (good against noise), but a Hindi rider who answers in Kannada still gets Hindi | `engine.kept_lang` | Keep the lock; document it in the demo script (pick the language in setup) |

## D. 5 phones at once, and demo day

| # | What breaks | Why | Where | How |
|---|---|---|---|---|
| D1 | 5 phones on one Wi-Fi share **20 recordings a minute** (and 60 turns) | `api._limit` keys the limit by **IP address**; one hall Wi-Fi = one IP. Seen: our own 429 on the 20th clip | `api.py` `_limit` + `src/api/client.ts` | App sends an `X-Device-Id` (random per install); limit per device (20/min) plus a higher per-IP ceiling (150/min) |
| D2 | Daily budgets shared by everyone (Sarvam speech 300, Groq AI 500 on Render) | `render.yaml` limits are global | `render.yaml` | Raise for demo day (and buy credits), show remaining budget in `/api/v1/stats` |
| D3 | First command after 15 min idle waits ~50 s | Render free plan sleeps | Render plan | Paid instance for the finale, or a keep-alive ping every 10 min |
| D4 | Database writes run inside the request loop | `Usage/Caches/Events` use blocking SQLAlchemy calls in `async` handlers; fine at 5 phones (measured), slows at 50+ | `api.py` / `speech.py` | Move logging and cache writes to `asyncio.to_thread` or a background task; Postgres via `DATABASE_URL` on a paid plan |
| D5 | SQLite on Render is wiped on every deploy | Free disk is not persistent | Render | Postgres (Render or Neon free) before the pilot |

Measured: 15 turns from 5 phones in 2.6 s, no errors, no database locking. The server code is not the limit; D1–D3 are.

## E. App opening and closing

| # | What breaks | Why | Where | How |
|---|---|---|---|---|
| E1 | Swiping DriveSafe away from recent apps can leave the floating Orion on screen with nobody listening | `IslandService` has no `onTaskRemoved`; the listening loop lives in the web page, which is gone | `IslandService.java` | `onTaskRemoved` → stop the service and remove the bubble (same as Exit) |
| E2 | Reopening after Exit should start clean | Exit = `requestStop()` + `finishAndRemoveTask()`; the switch state is in memory only | check on phone | Test: Exit → reopen → switch is OFF, no bubble, mic free |
| E3 | OnePlus battery saver stops listening behind Maps | OxygenOS kills background apps | setup screen | Setup step: "Battery → Don't optimise" with a button to the setting |
| E4 | Permission prompts cannot appear over Maps | Fixed today: act at once without asking | — | Setup must ask every permission up front (it does: `requestAll`) |
| E5 | Dual-SIM phones ask "which SIM?" before a call | Android shows a chooser; behind Maps nobody sees it | `placeCall` | Pass the default SIM's account (`TelecomManager.getDefaultOutgoingPhoneAccount`) |

## F. Demo script and clean-up

| # | What | How |
|---|---|---|
| F1 | Demo script stays in step with the code | `docs/DEMO_SCRIPT_BENGALURU.md` ↔ `tests/test_demo_script.py`: every scene is a test (done); add scenes for A1–A5 once fixed |
| F2 | Remove duplicate rules | C2 (one word list); one SOS check on the server, the app only decides "send it without the name" |
| F3 | No dead files found | Checked: every module is imported (`src/platform`, `src/voice` are imported by folder). The website screens in `src/ui` are the live website, not junk |
| F4 | Old status texts | `replies.STATUS`, `STATUS_APP_HI`, `STATUS_LANG`: three tables for one job; merge into one per language |

## Order of work

1. **A1–A6** (wrong actions) — rules + tests in 4 languages.
2. **D1–D3** (demo day with 5 phones) — device id limit, budgets, keep-alive.
3. **C1, C3** (Orion on the server, key self-test), **E1, E5** (closing, dual SIM).
4. **B1–B10** (understanding gaps).
5. **C2, F2, F4** (one word list, merge tables) — after the finale if time is short: it touches everything.
6. **C4** (record real voices per language) — needs the team, start now in parallel.
