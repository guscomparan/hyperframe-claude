# Sticker pipeline — Kie AI generation + keying

Cartoon "sticker" overlays in one consistent flat die-cut style. Two models, same style.

## Fresh per video — never recycle (read first)

Every video gets its OWN images, generated from ITS transcript. Do **not** reuse the sticker
PNGs sitting in `assets/stickers/` from a previous video just because the names match — they
were drawn for different content and will look off-topic (the #1 quality failure). Workflow for
a new video: read the transcript → list the moments worth an image → generate each one fresh →
map them in `MENTIONS`. If you're reusing the project folder, treat `assets/stickers/` as the
previous video's and regenerate from scratch (ideally work in a fresh folder — see SKILL.md
Hard Rule 8).

## Everything is a CARTOON grounded in the REAL asset (no plain logos, no blind generation)

The house style is flat cartoon die-cut stickers — BUT each is a cartoon **redraw of the real
thing**, fed to `nano-banana-edit` as an `image_urls` reference so it stays faithful:

- **Real brand** → download the real logo, upload to Kie, `nano-banana-edit` → cartoon die-cut
  sticker (faithful shape/colors/lettering). Plain downloaded logos read as "stock"; blind
  `nano-banana` guesses go off-model — **both were rejected by the user.**
- **Real, named person** → a **REAL photo, NOT a cartoon** (SKILL.md Hard Rule 10). Fetch a
  portrait (Wikimedia `Special:FilePath/<Name>.jpg?width=600`, or via the Commons API
  `generator=search` with a descriptive User-Agent — `Mozilla/5.0` gets 429'd) and frame it as a
  circle with `scripts/make_avatar.py` (white sticker ring). Do not cartoonize a named individual.
- **Country** → download the real flag, `nano-banana-edit` → cute cartoon waving flag.
- **Concept / action / analogy** → minimal cartoon **scene, 1–3 characters** (`nano-banana`).

A full upload-ref → `nano-banana-edit` → key generator for a sticker set lives at
`videos/<name>/gen_stickers.py` (write one per video; see git history for a worked example with
LOGO / FLAG / emblem prompts). Reference PNGs, in order of preference: **Simple Icons**
(`cdn.jsdelivr.net/npm/simple-icons@latest/icons/<slug>.svg` — a curated, verified brand-mark set;
check the slug exists at simpleicons.org first, e.g. `claude`, `openai`, `x`, `googlegemini`) is
usually the most accurate and least ambiguous source; fall back to GitHub org avatars
(`github.com/<Org>.png?size=600`) or the Wikimedia API `thumburl` for flags/seals/SVGs:
`commons.wikimedia.org/w/api.php?action=query&titles=File:<F>&prop=imageinfo&iiprop=url&iiurlwidth=600&format=json`.
**A company's GitHub org avatar is NOT always its product's icon** — Anthropic's org avatar is
their corporate wordmark-adjacent "A" mark, which is a *different* symbol from Claude's actual
product icon (the sunburst/asterisk — `simple-icons` slug `claude`). Verify by eye against the
real product (app icon, favicon) before generating; don't assume the company org avatar equals
the product logo.

## Kie AI API (key in `.env` as `KIEAI_API_KEY`)

- **Create task**: `POST https://api.kie.ai/api/v1/jobs/createTask`
  ```json
  { "model": "google/nano-banana",
    "input": { "prompt": "...", "output_format": "png", "aspect_ratio": "1:1" } }
  ```
- **Poll**: `GET https://api.kie.ai/api/v1/jobs/recordInfo?taskId=...` → wait for
  `data.state == "success"`; image URL at `JSON.parse(data.resultJson).resultUrls[0]`.
  States: `waiting | queuing | generating | success | fail`.
- **Gotchas (verified):**
  - Send `User-Agent: Mozilla/5.0` on **every** call and download the result with
    `curl -A "Mozilla/5.0"` — the result CDN 403s the default Python urllib UA.
  - File upload host is `https://kieai.redpandaai.co/api/file-base64-upload`
    (the `api.kie.ai/api/file-base64-upload` path 404s). **Send the `Authorization: Bearer
    $KIEAI_API_KEY` header here too** — without it the host 401s
    ("Missing Authorization header or invalid API_KEY format"). Body:
    `{"base64Data":"data:image/png;base64,...","uploadPath":"images/refs","fileName":"x.png"}`
    → use `data.downloadUrl` (expires ~3 days).

## Brands — redraw the LOGOMARK / BRANDMARK only (`google/nano-banana-edit`), NOT the wordmark

A brand sticker is the **icon only, with NO wordmark/lettering**, cartoon-redrawn into the same
flat die-cut style as the concept scenes. Feeding ONLY the icon (no text) keeps diffusion away
from lettering — the failure that got cartoon-redrawn *wordmarks* rejected — while making the
brand marks match the rest of the stickers instead of reading as flat stock logos.

**Get the logomark, not the full logo.** Prefer a Wikimedia symbol/icon file; if the brand only
publishes a horizontal logo (mark + wordmark side by side), **crop the mark off it** (the emblem
is usually the leftmost square — `crop((0,0,h,h))` of the trimmed logo; re-fetch at a large
`iiurlwidth` first so the crop isn't tiny). Verified icon files used here:

```
Claude    simple-icons `claude`                       # the 13-ray sunburst/asterisk — NOT
                                                        # Anthropic's org "A" mark, a different symbol
OpenAI    simple-icons `openai` (or File:OpenAI logo 2025 (symbol).svg)  # the blossom, no "OpenAI" text
Google    File:Google "G" logo.svg                    # the multicolor G
Meta      File:Meta Platforms Inc. logo (cropped).svg # the blue infinity loop, no "Meta"
Microsoft File:Microsoft icon.svg                     # the 4 colored squares
Amazon    File:Amazon icon.svg                         # the smile arrow
Broadcom  crop the red emblem off File:Broadcom logo (2016-present).svg
Nvidia    crop the green EYE off the github.com/NVIDIA avatar (eye+wordmark): mask green-dominant
          pixels (g>110, g>r+25, g>b+50), bbox-crop -> the eye alone; the wordmark is black so it
          drops out. (Wikimedia has only the NVIDIA wordmark SVG — no standalone eye file.)
X         simple-icons `x` — the bold crossing-bars mark is correct, but a bare X reads as a
          generic close/cancel icon out of context. Redraw it INSIDE its real app-icon tile (a
          black rounded-square, white X centered) rather than floating alone, so it's
          unambiguously "the X app" and not just an X shape.
Coinbase  File:Coinbase Icon.png = the OFFICIAL blue circle-in-circle "coin" mark. NOT the old
          blue "C" app-tile (outdated — shipped wrong once). ⚠ simple-icons `coinbase` is a
          WORDMARK, not the icon.
Uber      genuinely a WORDMARK now (no separable icon) -> frame the real "Uber" wordmark
          (`frame_logo`), never redraw it. ⚠ simple-icons `uber` is the wordmark too.
Airbnb    simple-icons `airbnb` = the coral Bélo loop (correct), or crop it off File:Airbnb Logo
          Bélo.svg.
Kimi      black app-tile, white "K" + blue dot (kimi.com favicon.ico, largest frame; crop the
          low-res smudge off the bottom). Redraw as a TILE.
GLM/Zhipu File:Zhipu AI.png -> crop the blue molecular-sphere mark off the left (drop "ZHIPU·AI").
          The abstract dot-cluster is one diffusion CAN'T reliably match (it turns it into a
          symmetric snowflake) -> `frame_logo` the real sphere.
ref API:  commons API ...&titles=File:<F>&prop=imageinfo&iiprop=url&iiurlwidth=1200
          -> imageinfo[0].thumburl is a rasterized PNG (Special:FilePath returns raw SVG)
```

**⚠ simple-icons returns a WORDMARK (plain text) for some brands** (`coinbase`, `uber`, and
others) — feeding that to nano-banana reproduces the lettering and mangles it. Always EYEBALL the
ref: if it's text, use the official icon file (Wikimedia) or the app-icon tile, or `frame_logo`
the wordmark. Helper: `logo_kit.si_ref()` prints a warning for known-wordmark slugs.

**Verify every ref by EYE before spending a generation.** Kie's fetcher can't pull Wikimedia or
jsdelivr — download locally, upload (`file-base64-upload`), then edit. **Abstract monogram marks**
(xAI's `𝕏`) make nano-banana invent garbage lettering — the prompt below already says *"do NOT add
any letters, words or text"*, which also stops it re-adding the wordmark.

```json
{ "model": "google/nano-banana-edit",
  "input": { "prompt": "<LOGOMARK_PROMPT>", "image_urls": ["<uploaded downloadUrl>"],
             "output_format": "png", "aspect_ratio": "1:1" } }
```

LOGOMARK_PROMPT: *"Redraw this brand symbol as a single flat cartoon die-cut sticker. Reproduce
the EXACT shape, proportions and brand colors faithfully from the reference; do NOT add any
letters, words or text. Bold thick dark outlines, soft cel shading, vibrant saturated colors.
Enclose the whole symbol in one thick white die-cut sticker border with a thin dark outline.
Centered, plain solid white background, no shadows, no extra elements."* Then corner-key it
(`key_sticker.py`) like the scenes.

### MANDATORY: verify the GENERATED mark against the REAL logo (this is the fix for the recurring "wrong logo" failures)

Generating from the right ref is NOT enough — **nano-banana drifts** (recolors a black mark teal,
invents a center shape, or restructures an abstract mark). **After generating every brand mark,
put the real reference next to the output and confirm it is UNMISTAKABLY the same logo** (shape,
color, identity). Use `logo_kit.verify_sheet([(real_ref, generated, label), ...], out)` → eyeball
the real|generated grid. If a mark doesn't match:
1. **Regenerate** with a stricter prompt naming the specific drift ("keep it SOLID BLACK, do NOT
   recolor; do NOT add a center hexagon"). Real fixes seen: OpenAI came back teal+hexagon → forced
   black; Claude came back as a paint-splat → named "13-ray sunburst".
2. If it still won't match after ~2 tries (**abstract/organic marks** like the Zhipu cluster are
   the usual offenders), **`frame_logo` the real mark** — pixel-exact beats a pretty-but-wrong
   cartoon. Accuracy always wins over style here; the user rejects wrong logos every time.

Never ship a brand sticker whose generated mark you haven't eyeballed against the real one.

### Two brands named together (enumeration) → generate SINGLES, then COMPOSE — never one prompt

Cramming two logos into ONE nano-banana call mangles BOTH (they blend, swap colors, lose shape).
For a "Kimi y GLM" / "Uber y Airbnb" / "OpenAI o Anthropic" beat: generate **each brand as its own
single die-cut sticker** (single redraws stay faithful — DeepSeek, OpenAI, Lindy all came out
right), verify each, then **`logo_kit.compose_pair(a_keyed, b_keyed, out)`** places the two
side-by-side on one transparent canvas (longest side auto-capped at 1300 so it clears checkup's
1400 limit — a wide framed wordmark like Uber needs this). A cartoon mark + a framed-real mark
(e.g. cartoon Kimi + framed Zhipu) in one pair is fine — both correct beats both cartoon.

## Pure wordmarks (no separable icon) — frame the real logo (`frame_logo`, PIL fallback)

**First assume a mark exists and hunt for it** — most "wordmark" brands actually ship a separable
app-icon/brandmark (Nvidia's green eye, cropped as above; the emblem beside a horizontal logo).
Only when a brand is GENUINELY plain text with no mark at all do you fall back here: **composite
the REAL downloaded logo onto a white rounded die-cut card with PIL** (`frame_logo` in
`gen_stickers.py`) — trim the transparent margin, scale, center on a rounded white rectangle with a
thin dark outline. Pixel-faithful, no keying, no diffusion on the lettering. Refs come in
transparent (Wikimedia SVG thumbs are RGBA; some are grayscale `LA`). Default to the icon redraw
above; this card is the rare exception. (Mistaking Nvidia for wordmark-only shipped a flat card
that got rejected — look harder for the mark.)

## Situations — multi-character scenes (`google/nano-banana`)

Don't stop at brands. For any action/analogy/example the speaker gives, generate a
**2–3 character cartoon scene** that acts it out. Base style appended to every prompt:

> *Flat cartoon sticker illustration, bold thick dark outlines, thick white die-cut sticker
> border with a thin dark outline, vibrant saturated colors, soft cel shading, expressive cute
> cartoon characters, centered scene, plain solid white background, no shadows, no background
> scenery, no text unless specified.*

Examples that worked: money "scientists shoveling dollar bundles into a robot's open head";
distillation "big robot pouring glowing liquid through a funnel into a small robot's head";
chef "master chef cooking while a sneaky apprentice copies his recipe"; export controls
"suited bald eagle with a USA badge holding a chip crate from a reaching panda with a China
armband". For a wordmark inside a scene, say the icon AND text are "enclosed together inside
one single thick white die-cut border" or the text comes out borderless.

## Power framing — the REAL logo mark, glowing/empowered (`google/nano-banana-edit`)

When a model/company/brand is described by its **power or how good it is** — "el más poderoso",
"superpoder", "el mejor", "una bestia", strongest/fastest/smartest — a flat plain logo-mark
undersells the beat. **The fix is NOT to invent an unrelated character** — the real logo mark
stays the star of the sticker, drawn faithfully from the same reference as any logomark, just
rendered as dramatically powerful: a radiating glow, crackling energy bolts and a bright
light-burst aura around the mark. The recognizable brand shape itself never turns into a
body/robot/figure. (An earlier version of this — full muscular superhero characters, brand colors
as a "suit" — was rejected by the user for not actually showing the real logo; always base the
cartoon on the real mark, not just its colors.) Prompt shape, `google/nano-banana-edit` grounded
on the real reference:

> *"Redraw this brand symbol as a single flat cartoon die-cut sticker, reproducing its EXACT
> shape and proportions faithfully from the reference, in the brand's real color. Surround it
> with a dramatic radiating glow, crackling energy bolts and bright light rays to convey immense
> power. Do NOT turn the symbol into a character, body, robot or figure — only the symbol itself
> glows and radiates energy. Bold thick dark outline on the mark, enclosed in one thick white
> die-cut sticker border with a thin dark outline, centered, plain solid white background."*
> Then corner-key like any logomark.

A brand named **neutrally** (just mentioned, not hyped) uses the plain logomark with no glow —
the energy treatment is specifically for the "it's powerful/amazing" moment.

## Command / UI cards — RENDER them, don't AI-generate (exact text)

When a moment needs **exact text** — a terminal command (`.claude/hooks/`), a file path, a
GitHub/editor file list — **do NOT use nano-banana**: diffusion models garble code/paths. Render
these deterministically with PIL onto a **transparent** canvas (rounded card + the same thick
**white die-cut border + thin dark outline** as the AI stickers), so the text is pixel-exact and
**no keying step is needed** (you control the alpha). Worked example:
`videos/<name>/gen_ui_stickers.py` (terminal cards with traffic-light dots + a `$ ls .claude/…`
listing; a GitHub file-explorer card with a highlighted `CLAUDE.md` row). macOS fonts: Menlo
(`/System/Library/Fonts/Menlo.ttc`) for mono, Arial Bold for sans. Supersample ×2 then LANCZOS
down for clean edges.

**Slash-mention pairing (house convention).** Every time the creator names a `/`-folder or
slash-command (`/hooks`, `/agents`, `/commands`, `/skills`, `.claude/`, `/commit`), pair TWO
images a few seconds apart: the **concept cartoon** (the idea) **AND a terminal command card**
showing that exact path/command. Place the command card ~2–4 s after the concept on a following
word in the same explanation. These tight pairs trip the `<5 s` sticker audit — that's expected;
relay them as the intentional concept+command pairs.

## Background keying (NOT u2net)

u2net is human-tuned and eats the white sticker border. Use corner flood-fill:
`scripts/key_sticker.py <raw.png> <out.png>` — flood-fills from the 4 corners + edge
midpoints (tolerance ~28/channel), softens the alpha (MinFilter 3 + GaussianBlur 1.2), crops
to bbox. Keeps the white die-cut border intact. For scenes with white *inside* enclosed
shapes that should stay, that's fine — flood-fill only removes background-connected white.

**Do not** put a button/CTA with a large white "sticker paper" field through keying — the
enclosed white can't be reached and shows as a box. Build CTAs (e.g. the SÍGUEME button) in
CSS instead.

## Placement

In `build_comp.py`, `stk_geom(brand)` sizes each sticker to ~450×450 visual area scaled by
aspect ratio and centers it at chest height (`top = 1400 - height/2`, floored at 1120). Map
mentions in `build_cut.py`'s `MENTIONS = [(src_word_start, sticker_id)]`. Every pop fires
`assets/sfx/pop-click.mp3` on the same frame.
