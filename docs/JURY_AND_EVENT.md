# Finale: event and jury reference

The one place to look for the finale and the judges. Interactive version (filter by juror):
https://claude.ai/artifact/Dz8oSTBSdWsS8PvomHR6Rs · Team Q&A sheet: `DriveSafe_Top20_Judge_QA.pdf` · Gap list: [FINALE_GAPS.md](FINALE_GAPS.md)

Written 8 Dec 2026. Product facts checked against branch `feature/accuracy-marathi-bluetooth`.

## Event

| | |
|---|---|
| Event | India Runs On Voice, finale |
| Date | 13 Dec 2026 |
| City | Bengaluru (why Kannada was added) |
| Format | Pitch + desk-side judging |
| Our pitch | DriveSafe: voice safety assistant for people who earn on the road. Wake word "Orion", confirm-before-act ("हाँ"), crash check, SOS. Hindi, English, Hinglish, Marathi, Kannada. |

## Jury at a glance

How hard each juror is likely to push on each topic (●● hard, ● may ask, blank unlikely).

| Juror | Safety / crash | AI / moat | Business / price | Distraction / UX | Privacy | Indian languages | Engineering / scale |
|---|---|---|---|---|---|---|---|
| Pratik Poddar, Nexus | ● | ● | ●● | ● | | ● | |
| Chandra Ranganathan, Moneycontrol | ●● | ● | ● | | ●● | ● | |
| Dhruv Jain, Peak XV | | ●● | ●● | | ● | | ● |
| Gajendra Jangid, Cars24 | ●● | | ● | ● | | ● | |
| Kaushik Srinivasan, Together Fund | | ●● | ●● | ● | | ● | ● |
| Suhas Motwani, The Product Folks | | ● | | ●● | ● | ● | |
| Kiran Bangalore, Microsoft | ● | ●● | | | ● | ● | ●● |
| Amar Srivastava, Scaler | | ● | ● | ●● | | ●● | ● |

Backgrounds come from public web pages, not LinkedIn (LinkedIn needs a login). **Check each profile on LinkedIn before the finale**, especially Chandra, Dhruv and Kiran.

Answer status: **[Built]** in the code, safe to say · **[Check first]** verify on the phone before saying · **[Not built]** say it honestly.

---

## 1. Pratik Poddar: Partner, Nexus Venture Partners

**Background**
- Consumer, edtech, fintech and health investor.
- His public speaker profile credits him with leading the **Rapido** (rider platform) and **Turtlemint** (insurance) deals, among others.
- Nexus closed a $700M fund in Dec 2025: AI software in the US, consumer and fintech in India.

**How to play it:** he knows rider platforms and insurance from the inside. Expect "would Rapido pay?" and "who is the buyer?". Don't oversell Rapido: today DriveSafe only opens the Rapido app.

**Likely questions**
- **"Would Rapido actually pay for this?"** [Check first]: Captains ride all day; every accident takes a captain off the road and hurts the brand. We'd offer a safety layer (hands-free calls and routes, a check after a fall, SOS to family) at ₹49 per active captain a month in a pilot. We have not spoken to Rapido; an introduction for a 50-captain pilot would be the ask.
- **"Consumer or B2B? Pick one."** [Built]: B2B first. A rider won't pay ₹49 a month for safety, but a fleet loses more than that on one accident or one lost day. Riders free, the fleet pays.
- **"How would an insurer use this?"** [Not built]: With the rider's consent, share counts such as crash checks and hands-free calls per shift (never audio), so an insurer can price safer riders lower. An idea to test after the pilot, not a partnership.
- **"Why would a rider still use it on day 8?"** [Not built]: The rider never has to open it: it stays ON for the shift and wakes on "Orion". Retention = shifts with DriveSafe ON per week; no data yet, the pilot measures it.

## 2. Chandra Ranganathan: Executive Editor, Moneycontrol (Network18)

**Background**
- Public records show **Chandra R. Srikanth** leading Moneycontrol's technology and startups team, formerly at ET Now and the Times Group. Probably the same person.
- ⚠ Name mismatch ("Ranganathan" vs "Srikanth"): check LinkedIn and use the correct name on stage.

**How to play it:** a journalist looks for the story, then the hole in it. Expect privacy, worker welfare, liability and "real or demo?". Never inflate.

**Likely questions**
- **"What happens to riders' voices, contacts and location?"** [Check first]: No audio or transcripts stored. A contact name is used only to match who the rider wants to call and is not kept on the server; location leaves the phone only in an SOS message. The mic listens only while the switch is ON, with a visible notification.
  *The PDF and FINALE_GAPS describe contact handling differently: read the code and agree on one sentence.*
- **"If SOS fails and a rider dies, who is responsible?"** [Built]: DriveSafe helps, it never replaces 112. Android does not let any app call 112 on its own, so we text the rider's location to every emergency contact, call them one by one, and if nobody answers we open 112 ready to dial. We never claim to call an ambulance.
- **"Gig-worker story or tech demo? Have riders used it?"** [Check first]: No pilot yet, and we say so. We tested it ourselves on the road with a headset; the pilot starts with two weeks of interviews and ride-alongs with 50 riders. *Add the Dec 10 road-test numbers, or say "tested indoors only".*
- **"Aren't you just helping riders rush 10-minute deliveries?"** [Built]: We don't make riders faster; we take the phone out of their hand. Nothing happens without a spoken "हाँ", and DriveSafe shows no delivery targets or speed.
- **"Give me one number."** [Check first]: Two-wheeler riders are the largest group of road deaths in India, and NITI Aayog counted 77 lakh gig workers in 2020-21 and projects 2.35 crore by 2029-30. *Check the latest MoRTH figure before quoting a percentage.*

## 3. Dhruv Jain: AI investor, Peak XV (as listed)

**Background**
- The only public profile found: Dhruv Jain at **Elevation Capital**, enterprise AI, software and services; previously General Atlantic, B Capital and Bertelsmann India; HBS and BITS.
- ⚠ The firm doesn't match: maybe a recent move, maybe a different person. Check LinkedIn.
- Peak XV backs AI heavily (about 25 AI startups, plus an AI PitchFest fund).

**How to play it:** expect "wrapper?", "moat?" and unit economics. Cost is our weakest point; know it cold.

**Likely questions**
- **"Isn't this a wrapper on Sarvam and Groq?"** [Built]: The models are parts we can swap. We built everything around them: rules that answer yes, no and stop with no AI, name matching by sound, "Orion" recognised on the phone, confirmation before every action, and native Android code for calls, SMS, the crash check and the headset. If Sarvam shut down tomorrow, the app would keep working on its fallbacks.
- **"Google will ship this in Gemini. What is your moat?"** [Built]: Google builds for everyone, we build for riders. Early moat = focus and trust (never acts without "हाँ"), rider phrasing in five languages, and distribution through fleets that install it at sign-up. Later, with consent, anonymous counts of what riders say improve the phrase table.
- **"It costs up to ₹70 a rider and you charge ₹49."** [Check first]: True at list prices today, which is why ₹49 is a pilot price. Silence never reaches a paid engine, and yes, no and stop never touch the AI. Next: the phone's own speech engine first plus cached replies, targeting ₹10 to ₹15 in six months; that is a target, not a result. *Have the cost per command on a slide.*
- **"What is your accuracy?"** [Not built]: 200+ automated tests across five languages' phrasings, but no accuracy figure on real rider audio yet. The confirmation step is designed to keep wrong actions at zero. *Run the evaluation (FINALE_GAPS #1) and replace this with numbers.*

## 4. Gajendra Jangid: Co-founder, Cars24

**Background**
- Co-founded Cars24 in 2015; CMO (brand, customer experience). Moved to an advisory role in April 2026.
- IIT Bombay; earlier an operations manager at Schlumberger.
- Involved with **Crashfree India** (road safety); Venture Partner at Investopad.

**How to play it:** the juror most likely to grill the safety claims. Be modest: he knows road safety better than we do.

**Likely questions**
- **"How do you tell a crash from a dropped phone or a pothole?"** [Built]: A crash needs a hard hit (above 3.5 g, or a fall followed by a landing) and then the phone lying still for 1.5 s. A pothole is a hit, but the ride carries on, so nothing happens. A false trigger only asks "आप ठीक हैं?"; any reply within 20 s cancels it. *Only unit-tested so far: run the drop, brake and pothole tests (FINALE_GAPS #2) and quote the counts.*
- **"Will this reduce accidents? Prove it."** [Built]: We can't claim that yet. The pilot measures a leading signal, phone touches per shift with and without DriveSafe; proving fewer accidents needs a much larger study with a fleet or an insurer.
- **"Phone flies off, or the rider can't speak?"** [Built]: If the phone is destroyed, nothing on it can help; that's a real limit. A deliberate hard shake starts the same check, and "help" or "बचाओ" starts SOS without the wake word.
- **"How does a rider come to trust and install it?"** [Check first]: Through the fleet at sign-up, not the Play Store. Setup is spoken in the rider's language, and emergency contacts are added by voice. *Time a voice-only setup (FINALE_GAPS #21).*
- **"Car drivers?"** [Check first]: Calls and Maps work through car Bluetooth; no Android Auto yet.

## 5. Kaushik Srinivasan: AI investor, Together Fund

**Background**
- Together Fund: Bengaluru fund for AI-native and SaaS startups, from the Freshworks founders' circle.
- Public profile (low reliability): early-stage investor in Gen AI and SaaS, formerly a product manager at Urban Company; BITS Pilani. If true, he knows gig workers and field operations well.

**How to play it:** SaaS questions: who buys, what the buyer sees, the sales cycle, and budget phones.

**Likely questions**
- **"Does it run on cheap phones and small data packs?"** [Check first]: Yes, on Android. The on-phone models are small (the "Orion" spotter is 5 MB), and silence is never uploaded. *Battery and data per hour are not measured (FINALE_GAPS #15).*
- **"What does the fleet manager see?"** [Not built]: Not yet. A fleet view (riders safe, SOS alerts, crash checks) is the next build; the delivery-partner screen in the demo is a mock.
- **"First paying customer? Length of the sale?"** [Built]: No paying customer yet. We start with EV rental fleets and dark stores in Pune: they own the rider relationship and decide quickly.
- **"Why voice, not big buttons?"** [Built]: The rider's hands are on the handlebar, often in gloves, and buttons need eyes. Voice comes first, with a single "हाँ" tap as the fallback.

## 6. Suhas Motwani: Co-founder, The Product Folks

**Background**
- Co-founded The Product Folks (2019), a volunteer product community of about 2.4 lakh members.
- Co-founded **Indistractable**, a minimalist launcher built to cut digital distraction.
- Recently launched The Founder Folks.

**How to play it:** product judgment, not features. Expect distraction, research, cuts and metrics.

**Likely questions**
- **"Isn't the orb on top of Maps a distraction?"** [Check first]: The orb shows only whether DriveSafe is listening; everything works by voice, and the screen is optional. Replies are short, with at most one question. *A chime when "Orion" is heard (FINALE_GAPS #11) would strengthen this. Don't mention riding mode: it doesn't exist.*
- **"Show me the user research."** [Check first]: Mostly our own rides so far. The first two weeks of the pilot are interviews and ride-alongs with 50 riders.
- **"Why a wake word, and why Orion?"** [Built]: Without a name, it would act on talk meant for other people. "Orion" is rare in everyday Indian speech and sounds the same in Hindi, Marathi, Kannada and English. SOS and yes or no need no name; "Orion Mall" stays a place.
- **"What did you choose not to build?"** [Built]: Typing, long answers, and any action without a "हाँ". No fake bookings: Ola and Rapido only open the app until we have a partner API.
- **"North-star metric?"** [Built]: Hands-free actions per shift, with wrong actions held at zero; phone touches per shift should go down.

## 7. Kiran Bangalore: Partner General Manager, Microsoft

**Background**
- A Partner GM is a senior engineering and product leader.
- Possible match: **Dr. Kiran R**, Partner GM for Applied ML and ML Engineering at Microsoft (ex-VMware, Flipkart, Amazon; 23 US patents). ⚠ Not confirmed.

**How to play it:** the pipeline, latency, evaluation, false triggers and scale. Say plainly what has not been load-tested.

**Likely questions**
- **"Walk me through the pipeline and the latency."** [Built]: On the phone, a voice gate drops silence and "Orion" is spotted on the device. The audio goes to our FastAPI server, where Sarvam turns speech into text, with Groq as backup. Rules handle the common turns first, then a meaning layer, then backup AI models; the reply is spoken by Sarvam, or the phone's own voice. Rule turns are instant; AI turns take 0.3 to 2.6 s in our backend logs. *The free Render server sleeps, so the first reply takes about 50 s: upgrade it or ping it before going on stage.*
- **"How do you stop false wake-ups?"** [Built]: Two checks must agree: the on-phone spotter hears "Orion" in the sound, and the transcript must start with the name. The spotter alone also reacts to "Orient", so it is never trusted on its own. *False-trigger rate not measured.*
- **"Code-mixing and names?"** [Built]: A phrase table of real rider sayings plus a meaning layer. Names are matched by sound across Devanagari and English spellings ("Atarva" → "Atharva"), and if two names match it asks which one. The language stays fixed after ON, so noise can't flip it.
- **"What breaks at 1 lakh riders?"** [Not built]: Cost before compute. The server keeps nothing between requests and runs in a container, and daily budgets cap each provider. Not load-tested; say so.
- **"Your eval set?"** [Check first]: Today, 200+ automated tests over rider phrasings and safety scenarios. Next, real recordings per language, scored for intent accuracy, wrong-action rate and wake-word hits.

## 8. Amar Srivastava: CEO Online BU & Group CPO, Scaler

**Background**
- Since April 2026, CEO of Scaler's online business and Group CPO; before that, SVP for product and business.
- Founded Intellify; on the early team at **Doubtnut** (Hindi-medium students, low-end phones).

**How to play it:** he has built for Hindi-first users. Expect real speech, the funnel, permissions and metrics.

**Likely questions**
- **"How do you handle how riders really talk?"** [Check first]: A phrase table of real rider sayings in Hindi, English, Hinglish, Marathi and Kannada. "Orion हाँ", "जी" and "ಹೌದು" all count as yes, and every new way of saying something becomes a test. *Kannada needs a native speaker's review first (FINALE_GAPS #5).*
- **"Where do users drop off?"** [Check first]: At permissions (mic, calls, SMS, contacts, location). That's why the fleet installs it with the rider and setup is spoken. Not measured. *Play Protect blocks the debug APK: build a signed release.*
- **"Can a rider who can't read English set it up?"** [Check first]: Yes: setup is spoken in their language, and contacts are added by voice. Not yet timed with a real rider.
- **"How will you know it's working?"** [Built]: North star: hands-free actions confirmed per shift. Guardrails: wrong actions at zero, false crash alarms per week. Retention: shifts ON per week.

---

## Fix these lines in the team PDF (DriveSafe_Top20_Judge_QA.pdf)

| PDF answer | What the code shows | Change to |
|---|---|---|
| Q1, Q2 crash check | Built: hit or fall, then lying still → 20 s countdown, "आप ठीक हैं?". A hard shake starts the same check. | Keep it; quote drop-test counts only once they are done. |
| Q3 "while the bike is moving" | No riding mode: nothing detects motion or speed. | Remove it. Say "replies are short and it asks one question at a time". |
| Q6 headset | Bluetooth headset mic routing built (SCO and LE Audio); button handled through MediaSession. | Press the button on your own headset first; if it fails, say "phone mic, with push-to-talk". |
| Q7 no network | No offline core. Speech-to-text and understanding need the server; "Orion" spotting is on the phone. | "Today it needs a network; offline yes, no, call and SOS are next." Test SOS SMS in airplane mode with Wi-Fi off. |
| Q8 languages | Marathi and Kannada now handled too. | Say five languages; Kannada only after native review. |
| Q12 SOS | After the SMS: calls each contact in turn, then opens the 112 dial screen if nobody answers. | Add the call chain and the 112 dial screen, after checking both on the phone. |
| Q18 contacts | The PDF and FINALE_GAPS differ on what leaves the phone. | Read the code; agree on one sentence. |
| Q20 test count | Backend: 17 files and 204 test functions (more with parametrize), plus frontend and Android unit tests. | Recount on 12 Dec; add crash check, SOS, incoming calls, Marathi, Kannada and Orion to "real today" if they pass on the phone. |

## Before the finale

1. Upgrade or keep-awake the Render server; open `/api/health` before going on stage.
2. Run the accuracy evaluation; put one table on a slide (Dhruv, Kiran).
3. Crash drop, brake and pothole tests: count false alarms (Gajendra).
4. Native Kannada review; record 10 commands.
5. Ride one hour with DriveSafe ON: battery % and MB used (Kaushik, Amar).
6. Agree one privacy sentence about contacts (Chandra).
7. Airplane-mode test: what still works, especially SOS SMS.
8. Signed release APK + QR code on the slide.
9. Check every juror's name and firm on LinkedIn.
10. Ask Pratik about a Rapido introduction only if the demo lands.

## Rules for every answer

- Two or three sentences, then stop.
- "We haven't measured that yet; here's how the pilot will" beats any guessed number.
- Show, don't claim: "Orion" → "हाँ" confirmation → decline a call by voice → crash countdown.
- Never say DriveSafe "calls 112" or "calls an ambulance". It opens the 112 dial screen.
- One speaker per question: decide now who takes product, AI, business and safety.

## Sources

- Pratik Poddar: https://asugsvsummit.com/speakers/pratik-poddar · Nexus fund: https://techcrunch.com/2025/12/04/nexus-isnt-going-all-in-on-ai-keeping-its-new-700m-fund-balanced-with-india-bets
- Chandra R. Srikanth: https://www.seedtoscale.com/people/chandra-r-srikanth
- Dhruv Jain: https://elevationcapital.com/dhruv-jain · Peak XV AI: https://inc42.com/buzz/peak-xv-has-inr-16k-cr-dry-powder-want-more-founders-to-focus-on-ai-rajan-anandan
- Gajendra Jangid: https://india.entrepreneur.com/business-news/gajendra-jangid-to-step-away-from-day-to-day-role-at-cars24 · https://openthemagazine.com/business/from-the-front-seat-to-rearview-why-gajendra-jangid-of-cars24-walked-away-from-his-own-identity
- Kaushik Srinivasan (low reliability): https://me.sh/profile/kaushik-srinivasan-cc412618 · Together Fund: https://yourstory.com/2025/03/freshworks-girish-mathrubootham-launches-together-ai-studio
- Suhas Motwani: https://www.outlookindia.com/hub4business/suhas-motwani-built-the-largest-tech-community-in-asia-around-one-principle-keep-the-door-open · https://ctq.squarespace.com/blog/2022/1/12/how-should-one-think-about-community-building-with-suhas-motwani
- Kiran R (possible match): https://dcal.iimb.ac.in/baiconf2022/kiran.php
- Amar Srivastava: https://www.cxodigitalpulse.com/scaler-elevates-amar-srivastava-and-vidit-jain-to-drive-ai-led-growth/
- Product facts: CrashDetector.java, ShakeDetector.java, Sos.java, HeadsetAudio.java, OrionSpotter.java, backend/app/dialog/actions.py, docs/FINALE_GAPS.md.
