# DriveSafe · Orion final UI — handoff for the Android app

This folder holds the **final, approved UI** of the DriveSafe Android app and everything needed to build it into
the React + Capacitor app in this repo.

| File | What it is |
|---|---|
| `orion-app.html` | **The whole final app in one file.** Every screen, both themes (night / bright), all 4 languages, all animations, working taps. Plain HTML + CSS + JS, no build step, no libraries. Open it in Chrome or an Android WebView. |
| `ORION_UI_HANDOFF.md` | This spec: where everything is, how it behaves, and what to change in `src/app/` to match it. |

The design source is the canvas *DriveSafe app screens* → page **App · end-to-end (playable)** (artboards
`APP-Night` / `APP-Bright`), composed from page **Final screens · Orion** (artboards `FN-*` night, `FB-*` bright).
`orion-app.html` is generated from exactly those artboards, so **treat it as the source of truth**: when this
document and the file disagree, the file wins.

---

## 1. How to use `orion-app.html`

- Open it directly (`file://…/orion-app.html`) or via the dev server: `npm run dev` → `http://localhost:5173/docs/orion-ui/orion-app.html`.
- It scales the 412 × 915 phone frame to fit any window.
- URL options for jumping straight to a state:
  `?theme=night|bright` · `?lang=hi|mr|kn|en` · `?screen=<code>` (codes in §3).
  Example: `orion-app.html?theme=bright&lang=kn&screen=S6`
- Debug handle in the browser console: `DriveSafeUI.go('09')`, `DriveSafeUI.lang(3)`, `DriveSafeUI.theme('bright')`,
  `DriveSafeUI.state()`.
- Inside the file: `NIGHT_TPL` / `BRIGHT_TPL` are the screen markup (exact styles to copy), `NIGHT_JS` / `BRIGHT_JS` hold
  the behaviour (screen logic, timers, the language table). A ~100-line runtime at the bottom renders them; you do
  **not** port the runtime, you port the screens into React.
- Fonts come from Google Fonts (Rajdhani 500/600/700, Mukta 400–700, Noto Sans Kannada 400/600/700). **Bundle them in
  the APK** (the repo already has `src/app/fonts/`) so the app works offline.

---

## 2. Non-negotiable design rules

1. **Keep the Orion look exactly**: starry night sky / dawn sky, the Orion sphere, glass panels, "DriveSafe ORION" mark.
   Do not redraw or simplify them — copy values from `orion-app.html`.
2. **The sphere has no static rings or outlines.** No fixed halo ring, no 1 px rim line, no ring-shaped drop shadow.
   Only: soft colour bloom, the 3 **moving** ripples (listening only) and the breathing ground shadow under it.
3. **Turning Orion off changes only the sphere** (grey + still), the switch knob and the one line under the sphere.
   The home screen does not change or reload.
4. **Wispr Flow is removed from the app** — no menu switch, no typing box anywhere. For messages Orion just listens and
   shows the spoken words on the home screen.
5. **Dock = icons only** (no card tiles): रास्ता · कॉल · मैसेज · **SOS** (red siren). कैब was removed.
6. **Incoming call buttons say ना / हाँ** with a hang-up icon on ना and a pick-up icon on हाँ.
7. **Choosers use "option C · morph capsules"**: an unchosen item is a circle with its glyph/icon; the chosen one grows
   into a gradient capsule showing its name.
8. **Menu opens with "M2"** (grows out of the ☰ button as a circle and shrinks back into it).
9. **Yes/no and start sheets use "P2"** (slide up from the bottom with a small bounce, buttons pop in turn).
10. **Bike icon is a motorcycle** (Indian commuter bike: flat seat, tank, round headlight, exhaust, thick wheels) — never a bicycle.
11. **The whole UI follows the selected language** (हिन्दी, मराठी, ಕನ್ನಡ, English) wherever it is picked.

---

## 3. Screen map

Codes are used in `?screen=` and in `NIGHT_JS` (`this.go(code)`).

| Code | Screen | What it does | Goes to | Build it in |
|---|---|---|---|---|
| `01` | Welcome | Sphere (idle), "नमस्ते! मैं Orion", tagline, Orion constellation, **शुरू करें** | `S2` | `AppSetup.tsx` step `welcome` |
| `S2` | Permissions | 6 rows (mic, calls+contacts, messages, location·SOS only, show over Maps, headset), each with a morph power pill; **सब अनुमति दें** turns all on, then becomes **आगे बढ़ें** | `S3` | `AppSetup.tsx` step `permissions` |
| `S3` | Language | 4 morph chips (अ हिन्दी · म मराठी · ಕ ಕನ್ನಡ · A English); caption in the chosen language; "या बोलिए" orb hint; **आगे बढ़ें**. **Picking here switches the whole UI language.** | `S4` | step `language` |
| `S4` | Bike or car | 2 big morph items (motorcycle / car + "… वाला रास्ता"); **आगे बढ़ें** | `S5` | step `vehicle` |
| `S5` | City | 7 city chips (pin + check on the chosen one), "दूसरा", **आगे बढ़ें** | `S6` | step `city` |
| `S6` | SOS people | 3 slots (Aai, Vishal, empty); **search box**; contact list; helplines 112 / 108 / 100 / 1033; बाद में / आगे (details §7) | `S7` | `EmergencyPicker` in `AppSetup.tsx` |
| `S7` | All set | Green tick, summary chips (language, bike, city, SOS · n people) | home (off) | step `done` |
| `04` | **Home** (one screen, on and off) | Header (☰, DriveSafe ORION), sphere, status lines, ON switch, dock (details §5) | `03` / `07` / `09` / `10` / menu | `AppHome.tsx` → `HomeView` |
| `03` | Start sheet | P2 sheet over the dimmed home: language + bike/car morph rows, **चालू करें** (asked on every ON) | home (on) | `AppHome.tsx` + `glass.tsx` `Sheet` |
| `07` | Yes / no | P2 sheet: map tile, "शिवाजीनगर · पुणे · बाइक · 12 मिनट", **शिवाजीनगर चलें?**, "हाँ या ना बोलिए", ना / हाँ | ना → home · हाँ → `08` | `AppHome.tsx` confirm sheet |
| `08` | Over Maps | Floating card at the top over Maps (orb, "शिवाजीनगर चलें?", ना / हाँ), route bar at the bottom (crash demo link) | हाँ → `12` · ना → home | `useIsland.ts` (native overlay) |
| `12` | Minimised | Android home screen with the small floating Orion bubble | tap bubble → home | native island (`DriveSafeNative`) |
| `09` | Incoming call | Caller avatar (orange glow), name, "उठाऊँ?", **ना** (hang-up icon) / **हाँ** (pick-up icon), voice hint | home | `IncomingCall` in `AppHome.tsx` |
| `10` | SOS countdown | Red sky, **10 s** ring countdown, "Calling for help", contacts list, Stop / Send now; at 0 shows ✓ | home | `SosCountdown` |
| `11` | Crash check | Amber sky, **20 s** ring, "Are you okay?", I'm okay / I need help; at 0 → SOS | home / `10` | `CrashCheck` |
| menu | Side menu (overlay) | SOS · emergency contacts · headset · "Orion" first switch · night theme switch · setup again · language + bike/car morph rows · exit. **No Wispr row.** | various | `SideMenu.tsx` |

Removed for good: `05` Wispr box, the Wispr row in the menu, the Wispr typing box on `08`.

### Flow

```
01 Welcome → S2 Permissions → S3 Language → S4 Bike/car → S5 City → S6 SOS people → S7 All set
                                                                                      ↓
      ┌──────────────────────────── 04 Home (OFF) ◄──── switch off / menu "exit" ─────┘
      │  switch ON                     │ dock: SOS ────────────────► 10 SOS (10 s)
      ▼                                │
   03 Start sheet ──चालू करें──► 04 Home (ON, listening)
                                   │ ☰ ──► Menu (M2) ──► SOS / contacts (S6) / setup again (01) / exit (04 OFF)
                                   │ रास्ता: words on home → 07 Yes/no ──हाँ──► 08 Over Maps ──हाँ──► 12 Bubble
                                   │ कॉल ──► 09 Incoming call (ना / हाँ) ──► 04
                                   │ मैसेज: words on home + Orion's reply (no box)
                                   │ SOS ──► 10 SOS countdown
                                   └ crash detected (demo link on 08) ──► 11 Crash check (20 s) ──timeout──► 10
```

---

## 4. App state (what to keep in React state / settings)

| State | Values | Notes |
|---|---|---|
| `lang` | 0 हिन्दी · 1 मराठी · 2 ಕನ್ನಡ · 3 English | **One shared value.** Set from S3, the start sheet and the menu; all three choosers always show the same choice. Every string reads from it. Map to `UiLang` (`'hi' \| 'mr' \| 'kn' \| 'en'`). |
| `veh` | 0 bike · 1 car | Shared the same way (S4, start sheet, menu). |
| `on` | boolean | Orion listening. OFF→ON always goes through the start sheet `03`. ON→OFF happens in place. |
| `theme` | night / bright | Menu "रात की थीम" switches it; everything chosen is kept. |
| `perms[6]` | booleans | S2 pills; "allow all" sets all. |
| `city` | index | S5. |
| SOS `slots[3]` | contact index or empty | S6; default Aai, Vishal, empty. |
| `heard`, `reply` | strings | Spoken words and Orion's reply shown on home (§5). |
| `sosN` / `crashN` | 10…0 / 20…0 | Countdown seconds (1 s steps). |
| `menu` | open / closing / closed | Keep the menu mounted while its close animation runs (650 ms), then unmount. |

---

## 5. Home screen (`04`) behaviour

One screen for both ON and OFF. Toggling **must not** remount the screen.

| | ON (listening) | OFF (resting) |
|---|---|---|
| Sphere | floats, ground shadow breathes, bloom on, 3 ripples, belt stars pulse | float + shadow paused, bloom `filter: opacity(.25) saturate(.4)`, ripples `filter: opacity(0)`, ball `filter: saturate(0.4) brightness(0.8)`, belt stars paused at `opacity(.45)`. All with `transition: filter .6–.8s` |
| Lines under sphere | "सुन रहा हूँ" (label) · "“Orion” बोलिए, फिर काम बताइए" · example chip "जैसे: “Orion, मम्मी को कॉल करो”" | "Orion आराम कर रहा है" · "बोलने के लिए चालू करें" |
| Switch | gradient track, knob right, "चालू है" | `rgba(255,255,255,.16)` track (night), knob left, "चालू करें" |
| Knob motion | `transform: translateX(34px)` ↔ `none`, `transition: transform .45s cubic-bezier(.34,1.56,.64,1)`; track `transition: background .4s, box-shadow .4s` | |

Switch: ON → OFF in place (and clear any spoken words). OFF → tap opens the start sheet `03`.

Dock (icons only, colour glow on the icon):

| Item | Icon colour (night / bright) | When ON | When OFF |
|---|---|---|---|
| रास्ता | `#8EC5FF` | show “Orion, शिवाजीनगर चलो” on home, **after 1.1 s** open `07` | open start sheet `03` |
| कॉल | `#A78BFA` | open `09` (an incoming call is an event, not spoken) | open `03` |
| मैसेज | `#818CF8` | show “Orion, राहुल को मैसेज करो: 10 मिनट में पहुँचूँगा”; **after 1.3 s** show Orion's reply "✓ मैसेज ऐप खुला · भेजें आप दबाइए" under it; **clear both after 5.2 s**. No text box. Rider taps Send in the Messages app themselves. | open `03` |
| SOS | `#F87171` / `#DC2626` (label too) | open `10` | open `10` (always works) |

Spoken words chip: same style as the example chip, text colour = normal ink, mic icon in the label colour
(`#8EC5FF` night / `#4F46E5` bright), max-width 340 px, enters with `c-rise .4s cubic-bezier(.34,1.56,.64,1)`.
Reply line: 16 px / 600, label colour, check icon, `c-rise .4s`. The example chip hides while words are shown.

---

## 6. The Orion sphere (`src/app/orion.tsx` `OrionSphere`)

Layers, bottom to top (exact styles in `orion-app.html`, home sphere = 220 px):

1. **Ground shadow** — ellipse under the sphere (`left/right 16%`, `top: size×1.06`, `height ≈ size×0.11`,
   `radial-gradient(ellipse, rgba(0,0,0,.75) 0, rgba(76,29,149,.45) 45%, transparent 72%)`, `blur(7px)`),
   `or-ground 6s ease-in-out infinite` (shrinks + fades as the sphere rises).
2. **Float wrapper** — `or-float 6s ease-in-out infinite` (translateY 0 → −10 px). This is the "hovering".
3. **Bloom** — `inset: -42%`, `radial-gradient(circle, rgba(124,58,237,.75) 0, rgba(99,102,241,.34) 34%, rgba(56,189,248,.11) 52%, transparent 68%)`, `or-bloom 4s`.
4. **Ripples ×3** (listening only) — `border: 1.5px solid rgba(142,197,255,.5)`, `or-ripple 3s ease-out` with delays 0 / −1 / −2 s.
5. **Glass ball** — `radial-gradient(circle at 46% 38%, #5B54E0 0%, #3A34A8 30%, #241F78 60%, #15124D 85%, #0D0B36 100%)`,
   `box-shadow: inset −13px −19px 44px rgba(0,0,0,.6), inset 10px 13px 36px rgba(142,197,255,.2)` — **no rim line, no outer drop shadow**. Inside it:
   nebula blobs (`blur(15px)`, `or-spin 20s linear`), tiny drifting stars (`or-drift 14s`), centre glow,
   **3 belt stars** (12 px white dots at 30/60, 50/50, 70/40 %, glow `0 0 24px 6px rgba(186,214,255,.9), 0 0 60px 12px rgba(124,58,237,.5)`;
   listening: `or-pulse 1.6s` with delays 0 / .22 / .44 s; idle: `or-tw` twinkle), and the shine highlight.

Moods: **off** (grey, still — see §5), **idle** (floats, twinkle, used on welcome / yes-no), **on / listening**
(floats + ripples + pulsing belt). Existing moods `thinking / replying / unclear / done` keep their current styles but
must also not add static rings.

**Delete from the current code**: `.or-halo` (already `display:none` — remove the element and its rules), `.or-rim`,
and the outer drop shadow on `.or-ball` (`--sph-drop`).

Keyframes (copy as is):

```css
@keyframes or-tw{0%,100%{opacity:.2}50%{opacity:1}}
@keyframes or-spin{to{transform:rotate(360deg)}}
@keyframes or-drift{0%,100%{transform:translate(-4%,2%)}50%{transform:translate(4%,-3%)}}
@keyframes or-pulse{0%,100%{transform:scale(1);opacity:.85}40%{transform:scale(1.7);opacity:1}}
@keyframes or-ripple{0%{transform:scale(1);opacity:.55}100%{transform:scale(1.45);opacity:0}}
@keyframes or-float{0%,100%{transform:translateY(0)}50%{transform:translateY(-10px)}}
@keyframes or-ground{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(0.82);opacity:.7}}
@keyframes or-bloom{0%,100%{transform:scale(1);opacity:.85}50%{transform:scale(1.08);opacity:1}}
@media (prefers-reduced-motion: reduce){.or-a{animation:none!important}}
```

---

## 7. SOS people (`S6`) — search, add, remove

- **Slots row** (glass card, 3 columns): filled slot = 60 px gradient avatar + name + small red ✕ badge; tap it to
  remove. Empty slot = 60 px dashed circle with + and "खाली".
- **Search pill**: live filter as you type (matches the Latin name or the Devanagari alias, e.g. "kai" or "कैयला").
  Default text `kaiy` (shows Kaiyala + Kaiyala Office). Empty search = **all contacts** ("सभी कॉन्टैक्ट · 7").
- **Mic button** next to it fills a spoken name (demo: "Rahul"). Real app: speech → query.
- **Rows** (58 px glass pills): name + masked number + round button. `+` (gradient) = add to the first empty slot;
  ✓ (green `#4ADE80→#15803D`) = already chosen, tap to remove; greyed `+` when all 3 slots are full.
  Label above the list: "N मिले · जोड़ने के लिए + दबाइए" when searching. No match: "कोई नहीं मिला · दूसरा नाम लिखिए".
  List shows ~4 rows and scrolls.
- **Helplines** grid: 112 इमरजेंसी · 108 एम्बुलेंस · 100 पुलिस · 1033 हाईवे (already in `emergencyNumbers.ts`).
- Real contacts come from the phone (`contacts.ts`); the demo list is Aai, Vishal, Kaiyala, Kaiyala Office,
  Rahul Sharma, Papa, Neha.

---

## 8. Motion spec

| Name | Where | Spec |
|---|---|---|
| Screen enter | every screen | `opacity 0 → 1`, `.35s ease` (`app-in`). Home ON/OFF never re-enters. |
| **C · morph capsule** | S3, S4, S5, start sheet, menu chooser rows, S2 / menu power pills | item `flex: 0 0 <size>px` ↔ `1 1 <size>px`, `transition: flex .55s cubic-bezier(.34,1.56,.64,1)`; label `max-width 0 → N`, `margin-left 0 → 8–10px` `.55s cubic-bezier(.22,1,.36,1)`, `opacity 0 → 1 .3s` (delay `.18s` when opening); background → `linear-gradient(180deg,#818CF8 0%,#6366F1 45%,#7C3AED 100%)`. Power pill: circle 42 px ↔ capsule 96–112 px with "चालू". Press: `scale(.96)`. |
| **M2 · menu** | ☰ → menu | `clip-path: circle(0px at 34px 72px)` ↔ `circle(160% at 34px 72px)`, `transition: clip-path .65s cubic-bezier(.22,1,.36,1)`. Rows rise in: `m2-row` (`translateY(16px) → 0`, opacity) `.5s cubic-bezier(.34,1.56,.64,1)`, stagger `.18s + i × .045s`; the ✕ spins in (`rotate(-90deg) scale(.4) → none`). Close = reverse clip, unmount after 650 ms. (34, 72) is the centre of the ☰ button. |
| **P2 · sheet** | `03`, `07` | sheet `translateY(115%) → 0`, `.7s cubic-bezier(.3,1.35,.6,1)`; backdrop fades in `.4s`; title / hint rise (`.3s`, `.38s`); ना / हाँ pop (`scale(.6) → 1.06 → 1`) at `.48s` and `.58s`. Buttons are full pills (radius 44 px). |
| P2 · top card | `08` | same spring from the top: `translateY(-130%) → 0`; buttons pop at `.42s` / `.52s`. |
| Countdown ring | `10`, `11` | SVG circle `r=44` (viewBox 100), `stroke-dasharray 276.5`, `stroke-dashoffset = 276.5 × (1 − left/total)`, `transition: stroke-dashoffset 1s linear`. |
| Call screen | `09` | no extra motion: static avatar with its soft glow; only the sky stars twinkle. |
| Reduced motion | all | `prefers-reduced-motion: reduce` turns animations off. |

---

## 9. Design tokens

| Token | Night | Bright |
|---|---|---|
| Page background | `#060A1C` | `#F3F2FF` |
| Sky glow layer | `radial-gradient(circle at 15% 8%, rgba(99,102,241,.35) 0, transparent 42%), radial-gradient(circle at 90% 55%, rgba(124,58,237,.28) 0, transparent 40%), radial-gradient(circle at 30% 100%, rgba(14,116,144,.3) 0, transparent 45%), #060A1C` | `radial-gradient(circle at 15% 8%, rgba(165,180,252,.55) 0, transparent 42%), radial-gradient(circle at 92% 60%, rgba(196,181,253,.35) 0, transparent 40%), linear-gradient(180deg, #E9EAFF 0%, #F6F4FF 45%, #FFF5EA 100%), #F3F2FF` |
| Star field / constellation | `orionSky.ts` `NIGHT_STARS`, `NIGHT_ORION` | `BRIGHT_STARS`, `BRIGHT_ORION` |
| Ink (text) | `#EEF2FF` | `#1B1840` |
| Muted text | `#A9B4D9` | `#555079` |
| Label / accent | `#8EC5FF` | `#4F46E5` |
| "Orion" word | `#FFB37A` | `#B4530A` |
| Primary gradient | `linear-gradient(180deg, #818CF8 0%, #6366F1 45%, #7C3AED 100%)` | same |
| SOS red | `linear-gradient(180deg, #F87171 0%, #EF4444 50%, #B91C1C 100%)`; text `#F87171` | text `#DC2626` |
| Glass panel | `background: rgba(255,255,255,.09); backdrop-filter: blur(16px); box-shadow: 0 8px 20px rgba(0,0,0,.45), 0 2px 4px rgba(0,0,0,.3), inset 0 1px 0 rgba(255,255,255,.16), inset 0 0 0 1px rgba(255,255,255,.12)` | `background: rgba(255,255,255,.78); backdrop-filter: blur(16px); box-shadow: 0 2px 4px rgba(30,27,75,.06), 0 10px 22px rgba(30,27,75,.11), inset 0 1px 0 #FFFFFF, 0 0 0 1px rgba(30,27,75,.08)` |
| Chip | `rgba(255,255,255,.05)` + `inset 0 0 0 1px rgba(255,255,255,.10)` | `rgba(255,255,255,.55)` + `inset 0 0 0 1px rgba(255,255,255,.9)` |
| Fonts | headings **Rajdhani** 700 → Mukta → Noto Sans Kannada; body **Mukta**; Kannada **Noto Sans Kannada** | same |
| Frame | 412 × 915; content padding `44px 20px 28px` (status bar / gesture bar clear) | same |
| Tap targets | ≥ 48 px; main buttons 60–88 px tall | same |

Spacing note for ಕನ್ನಡ: the "listening" label uses `letter-spacing: .24em` in hi/mr/en but **`.02em` in ಕನ್ನಡ**
(wide spacing breaks Kannada letters apart).

---

## 10. Icons (24 × 24 viewBox, `stroke="currentColor"`, round caps/joins)

```html
<!-- Motorcycle (Indian commuter bike) — use everywhere a bike is shown -->
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">
  <circle cx="5" cy="16.6" r="3.3" fill="none" stroke="currentColor" stroke-width="2.3"/>
  <circle cx="19" cy="16.6" r="3.3" fill="none" stroke="currentColor" stroke-width="2.3"/>
  <circle cx="5" cy="16.6" r="1" fill="currentColor" stroke="none"/><circle cx="19" cy="16.6" r="1" fill="currentColor" stroke="none"/>
  <path fill="currentColor" stroke="none" d="M2.2 11.3c0-.5.4-.8.9-.8h6.6c.5-1.4 1.7-2.2 3.3-2.2h2.4l1.5 1.7-1.6 2.4h-2.1l-.9 3.4H9.4l-1-2.6H4.6c-1.3 0-2.4-.9-2.4-1.9z"/>
  <path d="M8.6 13.4 5 16.6M16.4 8.8l2.6 7.8M14.6 6.6h2.6l-.8 2.2M10.2 16.6h4.6" stroke-width="2"/>
  <circle cx="18.3" cy="10.2" r="1.25" fill="currentColor" stroke="none"/>
</svg>

<!-- SOS siren (dock) -->
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
  <path d="M7 18v-6a5 5 0 1 1 10 0v6"/><path d="M5 21a1 1 0 0 0 1-1v-1a2 2 0 0 1 2-2h8a2 2 0 0 1 2 2v1a1 1 0 0 0 1 1z"/>
  <path d="M21 12h1M2 12h1M12 2v1M18.5 4.5l-.7.7M5.5 4.5l.7.7"/><path d="M10 12a2 2 0 0 1 2-2"/>
</svg>

<!-- Pick up (हाँ) -->
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
  <path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/>
</svg>

<!-- Hang up (ना) = the same handset turned 135° -->
<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round">
  <g transform="rotate(135 12 12)"><path d="M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1.9.4 1.8.7 2.7a2 2 0 0 1-.5 2.1L8 9.8a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.5c.9.3 1.8.6 2.7.7a2 2 0 0 1 1.7 2z"/></g>
</svg>
```

All other icons (route pin, phone, chat bubble, mic, search, check, plus, back arrow, menu lines, power, headset,
star, moon, refresh, exit) are in the markup of `orion-app.html`.

---

## 11. Languages

- Supported: **हिन्दी (hi), मराठी (mr), ಕನ್ನಡ (kn), English (en)** — `copy.ts` already has `UiLang` and `LANGS`.
- Every visible string, screen-reader label and placeholder follows `lang`. Script-generated text (spoken words,
  Orion's reply, switch label, search labels, "खाली") goes through the same table.
- **Never translated**: people's names (Aai, Vishal, Kaiyala, Rahul Sharma…), DriveSafe / ORION, "SOS",
  numbers, each language's own name (हिन्दी, मराठी, ಕನ್ನಡ, English), the letter icons (अ म ಕ A), and the
  per-language captions under the S3 chooser ("हिन्दी चुनी", "मराठी निवडली", "ಕನ್ನಡ ಆಯ್ಕೆ", "English chosen").
- The SOS (`10`) and crash (`11`) screens also follow `lang` (in older designs they were fixed English / Kannada demos).
- ⚠ **Marathi and Kannada wording needs a native speaker's check** before release.
- The full table is in **Appendix A** below (and in `NIGHT_JS` inside `orion-app.html` as `this.VALS`).
  Merge it into `copy.ts` (add missing keys; keep existing keys that the voice backend uses).

---

## 12. What to change in `src/app/` (porting checklist)

| File | Change |
|---|---|
| `orion.tsx` | Remove `.or-halo` and `.or-rim` elements; keep moods `off / idle / on`; OFF must be a CSS transition on the same element (no remount). |
| `app.css` | Remove halo/rim/drop-shadow rules; add `app-in`, `c-rise`, `c-pop`, `m2-row`, P2 keyframes (§8); ripple/bloom/ball `filter` transitions for OFF; menu M2 `clip-path` transition instead of `o-menu-in` slide. Delete `.o-wispr-row` styles. |
| `AppHome.tsx` / `HomeView` | One home for ON and OFF (§5). Dock = रास्ता · कॉल · मैसेज · SOS, icons only. मैसेज shows spoken words + reply, no box. Remove the Wispr box. `IncomingCall`: ना / हाँ with hang-up / pick-up icons and the new hint. `SosCountdown` 10 s, `CrashCheck` 20 s → SOS. |
| `SideMenu.tsx` | M2 open/close (keep mounted while closing); remove the Wispr Flow row; language + bike/car as morph rows bound to the shared `lang` / `veh`. |
| `AppSetup.tsx` | Steps 01, S2–S7 as in §3; morph choosers; S3 sets the global `lang`; `EmergencyPicker` with live search, add/remove, view-all (§7); motorcycle icon. |
| `glass.tsx` | `Sheet` gets the P2 entrance; `CountdownRing` already matches (check dash maths). |
| `copy.ts` | Add the Appendix A strings for hi / mr / kn / en. |
| `useIsland.ts`, `useAppDrive.ts`, `core/`, `speech/`, `data/settings.ts`, `api/client.ts`, `native/DriveSafeNative.ts`, `ui/lineIcons.tsx`, `Gallery.tsx`, tests | **Remove Wispr Flow** end to end (`WisprTextProvider`, `wispr.test.ts`, the Wispr setting, island Wispr box, icons, copy keys). `grep -ri wispr src` must return nothing. |
| `src/app/fonts/` | Bundle Rajdhani, Mukta, Noto Sans Kannada (offline APK). |

---

## 13. Acceptance checklist

- [ ] Side by side with `orion-app.html` (same theme, language and screen), every screen matches: colours, sizes, spacing, sphere.
- [ ] The sphere floats over a breathing shadow; ripples only while listening; **no static ring, rim line or ring shadow** anywhere.
- [ ] Turning OFF on home changes only the sphere, the knob and the line under the sphere; turning ON opens the start sheet.
- [ ] Dock shows रास्ता · कॉल · मैसेज · SOS as icons only; SOS works even when OFF.
- [ ] मैसेज never opens a text box; words then reply appear on home and clear after ~5 s.
- [ ] Incoming call: ना (hang-up icon) / हाँ (pick-up icon).
- [ ] Menu grows out of ☰ and shrinks back into it; no Wispr row.
- [ ] Yes/no and start sheets bounce up from the bottom; ना / हाँ pop in turn.
- [ ] S6: search filters live, empty search shows all, + adds, ✕ on a slot removes, + greys out at 3.
- [ ] Picking a language in S3, the start sheet or the menu switches **every** screen; the other two choosers follow.
- [ ] Bike is always the motorcycle icon.
- [ ] `grep -ri wispr src` returns nothing.
- [ ] Works offline (fonts bundled), respects reduced motion, tap targets ≥ 48 px.

---

## Appendix A · String table (hi · mr · kn · en)

Source text is what appears in the design; columns are what to show for each language.

| # | Source (design) | हिन्दी (hi) | मराठी (mr) | ಕನ್ನಡ (kn) | English (en) |
|---|---|---|---|---|---|
| 1 |  मिले · जोड़ने के लिए + दबाइए |  मिले · जोड़ने के लिए + दबाइए |  सापडले · जोडण्यासाठी + दाबा |  ಸಿಕ್ಕಿದೆ · ಸೇರಿಸಲು + ಒತ್ತಿ |  found · tap + to add |
| 2 | Back · Stop | पीछे · रोकें | मागे · थांबवा | ಹಿಂದೆ · ನಿಲ್ಲಿಸಿ | Back · Stop |
| 3 | Calling for help | मदद बुला रहा हूँ | मदत बोलवतोय | ಸಹಾಯ ಕರೆಯುತ್ತಿದ್ದೇನೆ | Calling for help |
| 4 | Demo: crash check | डेमो: क्रैश जाँच | डेमो: अपघात तपासणी | ಡೆಮೊ: ಅಪಘಾತ ಪರೀಕ್ಷೆ | Demo: crash check |
| 5 | DriveSafe से बाहर निकलें | DriveSafe से बाहर निकलें | DriveSafe मधून बाहेर पडा | DriveSafe ನಿಂದ ಹೊರಬನ್ನಿ | Exit DriveSafe |
| 6 | Location goes with it · nobody answers: 112 | लोकेशन साथ जाएगी · कोई न उठाए तो: 112 | लोकेशन सोबत जाईल · कोणी उचलला नाही तर: 112 | ಸ್ಥಳವೂ ಹೋಗುತ್ತದೆ · ಯಾರೂ ಎತ್ತದಿದ್ದರೆ: 112 | Location goes with it · nobody answers: 112 |
| 7 | Orion आराम कर रहा है | Orion आराम कर रहा है | Orion विश्रांती घेत आहे | Orion ವಿಶ್ರಾಂತಿಯಲ್ಲಿದೆ | Orion is resting |
| 8 | Orion खोलें · सुन रहा है | Orion खोलें · सुन रहा है | Orion उघडा · ऐकत आहे | Orion ತೆರೆಯಿರಿ · ಕೇಳುತ್ತಿದೆ | Open Orion · listening |
| 9 | Orion चालू करें | Orion चालू करें | Orion चालू करा | Orion ಆನ್ ಮಾಡಿ | Turn Orion on |
| 10 | Orion बंद करें | Orion बंद करें | Orion बंद करा | Orion ಆಫ್ ಮಾಡಿ | Turn Orion off |
| 11 | Orion, राहुल को मैसेज करो: 10 मिनट में पहुँचूँगा | Orion, राहुल को मैसेज करो: 10 मिनट में पहुँचूँगा | Orion, राहुलला मेसेज कर: 10 मिनिटांत पोहोचतो | Orion, ರಾಹುಲ್‌ಗೆ ಸಂದೇಶ ಕಳುಹಿಸು: 10 ನಿಮಿಷದಲ್ಲಿ ಬರುತ್ತೇನೆ | Orion, message Rahul: reaching in 10 minutes |
| 12 | Orion, शिवाजीनगर चलो | Orion, शिवाजीनगर चलो | Orion, शिवाजीनगरला चल | Orion, ಶಿವಾಜಿನಗರಕ್ಕೆ ಹೋಗೋಣ | Orion, go to Shivajinagar |
| 13 | SMS + call | SMS + कॉल | SMS + कॉल | SMS + ಕರೆ | SMS + call |
| 14 | SMS, then call | SMS, फिर कॉल | SMS, मग कॉल | SMS, ನಂತರ ಕರೆ | SMS, then call |
| 15 | SOS · 3 लोग | SOS · 3 लोग | SOS · 3 लोक | SOS · 3 ಜನ | SOS · 3 people |
| 16 | SOS · मदद बुलाएँ | SOS · मदद बुलाएँ | SOS · मदत बोलवा | SOS · ಸಹಾಯ ಕರೆ | SOS · Call for help |
| 17 | SOS के लिए तीन लोग चुनिए | SOS के लिए तीन लोग चुनिए | SOS साठी तीन लोक निवडा | SOS ಗೆ ಮೂವರನ್ನು ಆರಿಸಿ | Pick three people for SOS |
| 18 | Say “no” to stop | रोकने के लिए “ना” बोलिए | थांबवायला “नाही” म्हणा | ನಿಲ್ಲಿಸಲು “ಇಲ್ಲ” ಎನ್ನಿ | Say “no” to stop |
| 19 | Send now | अभी भेजें | आत्ता पाठवा | ಈಗಲೇ ಕಳುಹಿಸಿ | Send now |
| 20 | Step 2 of 7 | चरण 2 / 7 | पायरी 2 / 7 | ಹಂತ 2 / 7 | Step 2 of 7 |
| 21 | Step 3 of 7 | चरण 3 / 7 | पायरी 3 / 7 | ಹಂತ 3 / 7 | Step 3 of 7 |
| 22 | Step 4 of 7 | चरण 4 / 7 | पायरी 4 / 7 | ಹಂತ 4 / 7 | Step 4 of 7 |
| 23 | Step 5 of 7 | चरण 5 / 7 | पायरी 5 / 7 | ಹಂತ 5 / 7 | Step 5 of 7 |
| 24 | Step 6 of 7 | चरण 6 / 7 | पायरी 6 / 7 | ಹಂತ 6 / 7 | Step 6 of 7 |
| 25 | Step 7 of 7 | चरण 7 / 7 | पायरी 7 / 7 | ಹಂತ 7 / 7 | Step 7 of 7 |
| 26 | Stop | रोकें | थांबवा | ನಿಲ್ಲಿಸಿ | Stop |
| 27 | अनजान नंबर हो तो “अनजान नंबर” बोलेगा | अनजान नंबर हो तो “अनजान नंबर” बोलेगा | अनोळखी नंबर असेल तर “अनोळखी नंबर” म्हणेल | ಗೊತ್ತಿಲ್ಲದ ನಂಬರ್ ಆದರೆ “ಗೊತ್ತಿಲ್ಲದ ನಂಬರ್” ಎನ್ನುತ್ತದೆ | Unknown number? It will say “unknown number” |
| 28 | आगे | आगे | पुढे | ಮುಂದೆ | Next |
| 29 | आगे बढ़ें | आगे बढ़ें | पुढे चला | ಮುಂದುವರಿಯಿರಿ | Continue |
| 30 | आपका शहर? | आपका शहर? | तुमचं शहर? | ನಿಮ್ಮ ನಗರ? | Your city? |
| 31 | आपके “हाँ” बिना कुछ नहीं होगा | आपके “हाँ” बिना कुछ नहीं होगा | तुमच्या “हो” शिवाय काहीही होणार नाही | ನಿಮ್ಮ “ಹೌದು” ಇಲ್ಲದೆ ಏನೂ ಆಗುವುದಿಲ್ಲ | Nothing happens without your “yes” |
| 32 | इमरजेंसी | इमरजेंसी | आपत्कालीन | ತುರ್ತು | Emergency |
| 33 | इमरजेंसी लोग · 2 | इमरजेंसी लोग · 2 | आपत्कालीन लोक · 2 | ತುರ್ತು ಸಂಪರ್ಕ · 2 | Emergency contacts · 2 |
| 34 | उठाऊँ? | उठाऊँ? | उचलू? | ಎತ್ತಲೇ? | Answer? |
| 35 | ऊपर बीच का गोला दबाएँ = Orion खोलें · तीन तारे चमकें = सुन रहा है | ऊपर बीच का गोला दबाएँ = Orion खोलें · तीन तारे चमकें = सुन रहा है | वरचा मधला गोळा दाबा = Orion उघडा · तीन तारे चमकले = ऐकत आहे | ಮೇಲಿನ ಮಧ್ಯದ ಗೋಳ ಒತ್ತಿ = Orion ತೆರೆಯಿರಿ · ಮೂರು ನಕ್ಷತ್ರ ಮಿನುಗಿದರೆ = ಕೇಳುತ್ತಿದೆ | Tap the ball at top centre = open Orion · three stars glow = listening |
| 36 | एक दबाइए या नाम बोलिए | एक दबाइए या नाम बोलिए | एक दाबा किंवा नाव बोला | ಒಂದನ್ನು ಒತ್ತಿ ಅಥವಾ ಹೆಸರು ಹೇಳಿ | Tap one or say its name |
| 37 | एक बार, फिर सब बोलकर | एक बार, फिर सब बोलकर | एकदाच, मग सगळं बोलून | ಒಮ್ಮೆ ಮಾತ್ರ, ನಂತರ ಎಲ್ಲಾ ಮಾತಿನಿಂದ | Once, then everything by voice |
| 38 | एम्बुलेंस | एम्बुलेंस | रुग्णवाहिका | ಆಂಬ್ಯುಲೆನ್ಸ್ | Ambulance |
| 39 | कार | कार | कार | ಕಾರ್ | Car |
| 40 | कार वाला रास्ता | कार वाला रास्ता | कारचा रस्ता | ಕಾರ್ ದಾರಿ | Car route |
| 41 | कैब | कैब | कॅब | ಕ್ಯಾಬ್ | Cab |
| 42 | कॉन्टैक्ट | कॉन्टैक्ट | संपर्क | ಸಂಪರ್ಕ | Contacts |
| 43 | कॉल | कॉल | कॉल | ಕರೆ | Call |
| 44 | कॉल आ रहा है | कॉल आ रहा है | कॉल येतोय | ಕರೆ ಬರುತ್ತಿದೆ | Incoming call |
| 45 | कॉल और कॉन्टैक्ट | कॉल और कॉन्टैक्ट | कॉल आणि संपर्क | ಕರೆ ಮತ್ತು ಸಂಪರ್ಕ | Calls & contacts |
| 46 | कोई नहीं मिला · दूसरा नाम लिखिए | कोई नहीं मिला · दूसरा नाम लिखिए | कोणी सापडलं नाही · दुसरं नाव लिहा | ಯಾರೂ ಸಿಗಲಿಲ್ಲ · ಬೇರೆ ಹೆಸರು ಬರೆಯಿರಿ | No one found · try another name |
| 47 | कौन सी भाषा? | कौन सी भाषा? | कोणती भाषा? | ಯಾವ ಭಾಷೆ? | Which language? |
| 48 | खाली | खाली | रिकामं | ಖಾಲಿ | Empty |
| 49 | खोज | खोज | शोध | ಹುಡುಕು | Search |
| 50 | गाड़ी | गाड़ी | गाडी | ವಾಹನ | Vehicle |
| 51 | चालू | चालू | चालू | ಆನ್ | On |
| 52 | चालू करके “ | चालू करके “ | चालू करून “ | ಆನ್ ಮಾಡಿ “ | Turn on and say “ |
| 53 | चालू करें | चालू करें | चालू करा | ಆನ್ ಮಾಡಿ | Turn on |
| 54 | चालू है | चालू है | चालू आहे | ಆನ್ ಆಗಿದೆ | On |
| 55 | जुड़ा | जुड़ा | जोडलेला | ಸಂಪರ್ಕಿತ | Connected |
| 56 | जैसे: “Orion, मम्मी को कॉल करो” | जैसे: “Orion, मम्मी को कॉल करो” | जसं: “Orion, आईला कॉल कर” | ಉದಾ: “Orion, ಅಮ್ಮನಿಗೆ ಕರೆ ಮಾಡು” | Like: “Orion, call Mom” |
| 57 | दिल्ली | दिल्ली | दिल्ली | ದೆಹಲಿ | Delhi |
| 58 | दूसरा | दूसरा | दुसरं | ಬೇರೆ | Other |
| 59 | नमस्ते! मैं | नमस्ते! मैं | नमस्कार! मी | ನಮಸ್ಕಾರ! ನಾನು | Hello! I am |
| 60 | ना | ना | नाही | ಇಲ್ಲ | No |
| 61 | नागपुर | नागपुर | नागपूर | ನಾಗಪುರ | Nagpur |
| 62 | नाम खोजें | नाम खोजें | नाव शोधा | ಹೆಸರು ಹುಡುಕಿ | Search name |
| 63 | नाम बोलिए | नाम बोलिए | नाव बोला | ಹೆಸರು ಹೇಳಿ | Say a name |
| 64 | नाम बोलिए या दबाइए | नाम बोलिए या दबाइए | नाव बोला किंवा दाबा | ಹೆಸರು ಹೇಳಿ ಅಥವಾ ಒತ್ತಿ | Say a name or tap |
| 65 | नाशिक | नाशिक | नाशिक | ನಾಸಿಕ್ | Nashik |
| 66 | पीछे | पीछे | मागे | ಹಿಂದೆ | Back |
| 67 | पुणे | पुणे | पुणे | ಪುಣೆ | Pune |
| 68 | पुणे · बाइक · 12 मिनट | पुणे · बाइक · 12 मिनट | पुणे · बाईक · 12 मिनिटं | ಪುಣೆ · ಬೈಕ್ · 12 ನಿಮಿಷ | Pune · bike · 12 min |
| 69 | पुलिस | पुलिस | पोलीस | ಪೊಲೀಸ್ | Police |
| 70 | फ़ाइलें | फ़ाइलें | फाइल्स | ಫೈಲ್‌ಗಳು | Files |
| 71 | फ़ोन | फ़ोन | फोन | ಫೋನ್ | Phone |
| 72 | बंद करें | बंद करें | बंद करा | ಮುಚ್ಚಿ | Close |
| 73 | बाइक | बाइक | बाईक | ಬೈಕ್ | Bike |
| 74 | बाइक या कार? | बाइक या कार? | बाईक की कार? | ಬೈಕ್ ಅಥವಾ ಕಾರ್? | Bike or car? |
| 75 | बाइक वाला रास्ता | बाइक वाला रास्ता | बाईकचा रस्ता | ಬೈಕ್ ದಾರಿ | Bike route |
| 76 | बाद में | बाद में | नंतर | ನಂತರ | Later |
| 77 | बेंगलुरु | बेंगलुरु | बेंगळुरू | ಬೆಂಗಳೂರು | Bengaluru |
| 78 | बोल रहा हूँ… | बोल रहा हूँ… | बोलतोय… | ಮಾತನಾಡುತ್ತಿದ್ದೇನೆ… | Speaking… |
| 79 | बोलने के लिए चालू करें | बोलने के लिए चालू करें | बोलण्यासाठी चालू करा | ಮಾತನಾಡಲು ಆನ್ ಮಾಡಿ | Turn on to talk |
| 80 | भाषा | भाषा | भाषा | ಭಾಷೆ | Language |
| 81 | भाषा और गाड़ी चुनिए | भाषा और गाड़ी चुनिए | भाषा आणि गाडी निवडा | ಭಾಷೆ ಮತ್ತು ವಾಹನ ಆರಿಸಿ | Pick language and vehicle |
| 82 | माइक | माइक | माइक | ಮೈಕ್ | Microphone |
| 83 | मुंबई | मुंबई | मुंबई | ಮುಂಬೈ | Mumbai |
| 84 | मुझे ये अनुमति चाहिए | मुझे ये अनुमति चाहिए | मला या परवानग्या हव्यात | ನನಗೆ ಈ ಅನುಮತಿಗಳು ಬೇಕು | I need these permissions |
| 85 | मुसीबत में किसे बुलाऊँ? | मुसीबत में किसे बुलाऊँ? | अडचणीत कोणाला बोलवू? | ತೊಂದರೆಯಲ್ಲಿ ಯಾರನ್ನು ಕರೆಯಲಿ? | Who should I call in trouble? |
| 86 | मेन्यू | मेन्यू | मेनू | ಮೆನು | Menu |
| 87 | मैप | मैप | मॅप | ಮ್ಯಾಪ್ | Maps |
| 88 | मैप के ऊपर दिखना | मैप के ऊपर दिखना | मॅपवर दिसणे | ಮ್ಯಾಪ್ ಮೇಲೆ ತೋರಿಸು | Show over Maps |
| 89 | मैसेज | मैसेज | मेसेज | ಸಂದೇಶ | Message |
| 90 | मैसेज ऐप खुला · भेजें आप दबाइए | मैसेज ऐप खुला · भेजें आप दबाइए | मेसेज ॲप उघडलं · पाठवा तुम्ही दाबा | ಸಂದೇಶ ಆಪ್ ತೆರೆದಿದೆ · ಕಳುಹಿಸಿ ನೀವೇ ಒತ್ತಿ | Messages opened · you tap Send |
| 91 | म्यूज़िक | म्यूज़िक | म्युझिक | ಸಂಗೀತ | Music |
| 92 | यहाँ खींचें = बंद | यहाँ खींचें = बंद | इथे ओढा = बंद | ಇಲ್ಲಿ ಎಳೆಯಿರಿ = ಮುಚ್ಚು | Drag here = close |
| 93 | या बोलिए: “मराठी” | या बोलिए: “मराठी” | किंवा म्हणा: “हिंदी” | ಅಥವಾ ಹೇಳಿ: “English” | Or say: “ಕನ್ನಡ” |
| 94 | रविवार, 6 दिसंबर | रविवार, 6 दिसंबर | रविवार, 6 डिसेंबर | ಭಾನುವಾರ, 6 ಡಿಸೆಂಬರ್ | Sunday, 6 December |
| 95 | रात की थीम | रात की थीम | रात्रीची थीम | ರಾತ್ರಿ ಥೀಮ್ | Night theme |
| 96 | रास्ता | रास्ता | रस्ता | ದಾರಿ | Route |
| 97 | रास्ता उसी हिसाब से | रास्ता उसी हिसाब से | रस्ता त्यानुसार | ದಾರಿ ಅದರಂತೆ | Routes to match |
| 98 | रास्ते का साथी · बोलकर रास्ता, कॉल और मदद | रास्ते का साथी · बोलकर रास्ता, कॉल और मदद | रस्त्यावरचा साथी · बोलून रस्ता, कॉल आणि मदत | ದಾರಿಯ ಜೊತೆಗಾರ · ಮಾತಿನಿಂದ ದಾರಿ, ಕರೆ ಮತ್ತು ಸಹಾಯ | Your road buddy · route, calls and help by voice |
| 99 | लोकेशन · सिर्फ़ SOS में | लोकेशन · सिर्फ़ SOS में | लोकेशन · फक्त SOS मध्ये | ಸ್ಥಳ · SOS ಗೆ ಮಾತ್ರ | Location · SOS only |
| 100 | शहर | शहर | शहर | ನಗರ | City |
| 101 | शिवाजीनगर | शिवाजीनगर | शिवाजीनगर | ಶಿವಾಜಿನಗರ | Shivajinagar |
| 102 | शिवाजीनगर · 12 मिनट | शिवाजीनगर · 12 मिनट | शिवाजीनगर · 12 मिनिटं | ಶಿವಾಜಿನಗರ · 12 ನಿಮಿಷ | Shivajinagar · 12 min |
| 103 | शिवाजीनगर चलें? | शिवाजीनगर चलें? | शिवाजीनगरला जायचं? | ಶಿವಾಜಿನಗರಕ್ಕೆ ಹೋಗೋಣವೇ? | Go to Shivajinagar? |
| 104 | शुरू करने से पहले | शुरू करने से पहले | सुरू करण्याआधी | ಶುರು ಮಾಡುವ ಮೊದಲು | Before we start |
| 105 | शुरू करें | शुरू करें | सुरू करा | ಶುರು ಮಾಡಿ | Start |
| 106 | शॉर्टकट | शॉर्टकट | शॉर्टकट | ಶಾರ್ಟ್‌ಕಟ್ | Shortcuts |
| 107 | सब अनुमति दें | सब अनुमति दें | सगळ्या परवानग्या द्या | ಎಲ್ಲಾ ಅನುಮತಿ ಕೊಡಿ | Allow all |
| 108 | सब तैयार! | सब तैयार! | सगळं तयार! | ಎಲ್ಲಾ ಸಿದ್ಧ! | All set! |
| 109 | सभी कॉन्टैक्ट ·  | सभी कॉन्टैक्ट ·  | सगळे संपर्क ·  | ಎಲ್ಲಾ ಸಂಪರ್ಕಗಳು ·  | All contacts ·  |
| 110 | सुन रहा हूँ | सुन रहा हूँ | ऐकतोय | ಕೇಳುತ್ತಿದ್ದೇನೆ | Listening |
| 111 | सुन रहा हूँ… | सुन रहा हूँ… | ऐकतोय… | ಕೇಳುತ್ತಿದ್ದೇನೆ… | Listening… |
| 112 | सुन रहा हूँ… बोलिए “बाइक” | सुन रहा हूँ… बोलिए “बाइक” | ऐकतोय… म्हणा “बाईक” | ಕೇಳುತ್ತಿದ್ದೇನೆ… ಹೇಳಿ “ಬೈಕ್” | Listening… say “bike” |
| 113 | सेटअप फिर से | सेटअप फिर से | पुन्हा सेटअप | ಮತ್ತೆ ಸೆಟಪ್ | Setup again |
| 114 | हमेशा एक टैप पर | हमेशा एक टैप पर | नेहमी एका टॅपवर | ಯಾವಾಗಲೂ ಒಂದು ಟ್ಯಾಪ್‌ನಲ್ಲಿ | Always one tap away |
| 115 | हाँ | हाँ | हो | ಹೌದು | Yes |
| 116 | हाँ या ना बोलिए | हाँ या ना बोलिए | हो किंवा नाही म्हणा | ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎನ್ನಿ | Say yes or no |
| 117 | हाँ या ना बोलिए · “Orion” की ज़रूरत नहीं | हाँ या ना बोलिए · “Orion” की ज़रूरत नहीं | हो किंवा नाही म्हणा · “Orion” ची गरज नाही | ಹೌದು ಅಥವಾ ಇಲ್ಲ ಎನ್ನಿ · “Orion” ಬೇಡ | Say yes or no · no need for “Orion” |
| 118 | हाईवे | हाईवे | हायवे | ಹೆದ್ದಾರಿ | Highway |
| 119 | हेडसेट | हेडसेट | हेडसेट | ಹೆಡ್‌ಸೆಟ್ | Headset |
| 120 | हैदराबाद | हैदराबाद | हैदराबाद | ಹೈದರಾಬಾದ್ | Hyderabad |
| 121 | ಅಥವಾ ಹೇಳಿ: “ಚೆನ್ನಾಗಿದ್ದೀನಿ” / “ಸಹಾಯ” | या बोलिए: “ठीक हूँ” / “मदद” | किंवा म्हणा: “ठीक आहे” / “मदत” | ಅಥವಾ ಹೇಳಿ: “ಚೆನ್ನಾಗಿದ್ದೀನಿ” / “ಸಹಾಯ” | Or say: “I’m okay” / “help” |
| 122 | ಉತ್ತರ ಸಿಗದಿದ್ದರೆ ಸಹಾಯ ಕರೆಯುತ್ತೀನಿ | जवाब न मिला तो मदद बुलाऊँगा | उत्तर नाही मिळालं तर मदत बोलवेन | ಉತ್ತರ ಸಿಗದಿದ್ದರೆ ಸಹಾಯ ಕರೆಯುತ್ತೀನಿ | No answer and I will call for help |
| 123 | ಚೆನ್ನಾಗಿದ್ದೀನಿ | ठीक हूँ | ठीक आहे | ಚೆನ್ನಾಗಿದ್ದೀನಿ | I’m okay |
| 124 | ಜೋರಾದ ಧಕ್ಕೆ ಆಗಿದೆ | ज़ोर का झटका लगा | जोराचा धक्का बसला | ಜೋರಾದ ಧಕ್ಕೆ ಆಗಿದೆ | Hard jolt detected |
| 125 | ನೀವು ಚೆನ್ನಾಗಿದ್ದೀರಾ? | क्या आप ठीक हैं? | तुम्ही ठीक आहात का? | ನೀವು ಚೆನ್ನಾಗಿದ್ದೀರಾ? | Are you okay? |
| 126 | ಸಹಾಯ ಬೇಕು | मदद चाहिए | मदत हवी | ಸಹಾಯ ಬೇಕು | I need help |
| 127 | ಹಿಂದೆ · ಚೆನ್ನಾಗಿದ್ದೀನಿ | पीछे · ठीक हूँ | मागे · ठीक आहे | ಹಿಂದೆ · ಚೆನ್ನಾಗಿದ್ದೀನಿ | Back · I’m okay |
| 128 | “Orion, शिवाजीनगर चलो” | “Orion, शिवाजीनगर चलो” | “Orion, शिवाजीनगरला चल” | “Orion, ಶಿವಾಜಿನಗರಕ್ಕೆ ಹೋಗೋಣ” | “Orion, go to Shivajinagar” |
| 129 | “Orion” पहले | “Orion” पहले | आधी “Orion” | ಮೊದಲು “Orion” | “Orion” first |
| 130 | “हाँ” बोलें = कॉल उठेगी · “ना” = कॉल कटेगी | “हाँ” बोलें = कॉल उठेगी · “ना” = कॉल कटेगी | “हो” म्हणा = कॉल उचलेल · “नाही” = कॉल कट | “ಹೌದು” = ಕರೆ ಎತ್ತುತ್ತೇನೆ · “ಇಲ್ಲ” = ಕರೆ ಕಟ್ | Say “yes” = answer · “no” = decline |
| 131 | ” बोलिए | ” बोलिए | ” म्हणा | ” ಎನ್ನಿ | ” |
| 132 | ” बोलिए, फिर काम बताइए | ” बोलिए, फिर काम बताइए | ” म्हणा, मग काम सांगा | ” ಎನ್ನಿ, ನಂತರ ಕೆಲಸ ಹೇಳಿ | ”, then say the task |

*Leading/trailing spaces matter for the two fragments used to build sentences (" मिले · …", "सभी कॉन्टैक्ट · ").*
