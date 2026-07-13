---
name: tiktok-studio
description: >-
  Turn a vertical talking-head recording (raw .MOV/.mp4 with retakes + a word-level
  transcript) into a finished TikTok edit: cut to the best takes with whispers/gaze-aways
  removed, AI cartoon "sticker" overlays synced to spoken brands/actions, karaoke captions,
  a persistent editable glass title card, intro zoom + SFX, and a ducked music bed. Built
  on HyperFrames (HTML compositions). Use whenever the user wants to edit one of their
  talking-head/TikTok videos in this studio format, add synced cartoon images, restyle the
  captions/title, swap sound effects, or re-cut to tighten pauses. NEVER block the build on the
  title/handle: run the whole pipeline with sensible defaults and produce the first viewable
  video, THEN as the very last step suggest 5 short catchy titles and confirm the @handle.
---

# TikTok Studio Edit

A repeatable pipeline for the user's vertical talking-head TikToks. The face and 9:16 ratio
are **never** altered — everything is overlay, timing, and audio on top of the original frame.

> Read the `hyperframes`, `hyperframes-cli`, and `hyperframes-media` skills for framework
> mechanics. This skill is the **house format** layered on top of them.

## HARD RULES (do these every time)

1. **Never stop and wait for the title or the @handle — they are the LAST step, never a gate.**
   `TITLE` and `FOLLOW_HANDLE` are editable composition variables, so picking them later costs
   nothing. Run the **entire** pipeline (cut, stickers, captions, intro, SFX, music, build,
   export, QC) using the config defaults — a sensible working title drawn from the transcript and
   the existing `FOLLOW_HANDLE` default — and **deliver the first viewable video first**. Then,
   as the very last step, **suggest 5 short, catchy titles** (≤ ~6 words each) in the **video's
   spoken language** (detect from the transcript — Spanish for the current project) and **confirm
   the @handle**; let the user pick or tweak. Apply the choice with a variable swap / cheap
   re-render — do NOT hold up the build, the stickers, or the export waiting for this answer.
   **Then STAGE the upload-ready copy (mandatory):** once the title + @handle are confirmed and the
   final master is exported, run `edit/ready.sh <name>` — it copies `videos/<name>/<name>_REC709.mp4`
   to the `ready-to-upload/` folder beside the repo (override with `READY_DIR=…`). Do this **BEFORE any cleanup** so an
   upload-ready copy survives `edit/finish.sh`. (Never run `finish.sh` until this copy exists.)
2. **Never crop, zoom, or reframe the person.** Keep the original 9:16 frame and the
   face exactly as shot. Overlays go in the margins (title above the head, images/captions at
   chest height).
3. **Cut quality first — this is where you fail most, so be paranoid.** (a) **Transcribe with
   ElevenLabs Scribe, never whisper-small** — whisper mangles proper nouns (Claude→"Cloth",
   DeepSeek→"Dipsick", Qwen→"Juan"). `new.sh` defaults to Scribe. (b) **Read the full transcript
   and cut every spoken edit instruction** — this creator dictates retakes out loud ("Claude,
   elimínalo", "eso está mal, el bueno es este"); cut the flub AND the instruction. (c) **No
   silence is acceptable, but no JUMP CUTS either** — `MAX_GAP=0.40` (NOT lower: 0.22/0.30 cut
   mid-phrase, e.g. between "Fable" and "5"), `PRE_PAD=0.04`, `POST_PAD=0.06`,
   `MAX_WORD_TAIL=0.60` in `config.py`. Then **obey ALL FOUR audits** `build_cut.py` prints —
   `silence`, `dropped-word`, `boundary-clip` (voiced word-endings — the one that catches "you cut
   my voice"), and `RMS silence` — each MUST be **0** before you preview or render. The
   `boundary-clip` audit prints `WORD_TAIL_FULL += [...]` for any long word (e.g. "gubernamentales")
   the cap chopped; paste those in and re-cut. Build `SEGS`/`MENTIONS` from THIS video's transcript
   every time. See "Cut" for the pause-vs-jump-cut valley.
   (d) **The final edit MUST be under 3:00** (≤ ~180s). If the clean takes run longer, cut content
   (drop the weakest digressions) — never ship ≥ 3 min. Confirm via `build_cut.py`'s reported total.
4. **Captions and chest-height images are mutually exclusive in time.** When an image pops,
   the caption for that moment is suppressed; captions only fill the gaps. Verify zero
   overlap before rendering.
5. **Determinism + clips.** No `Math.random`/`Date.now`. Every overlay (captions container,
   title, stickers, SFX, music) MUST be a `class="clip"` element on a track **above** the
   video — non-clip elements render *under* the video and vanish. (See
   [references/hyperframes-gotchas.md](references/hyperframes-gotchas.md).)
6. After any change: `npm run check` (lint + validate + inspect) must pass, then render and
   **QC actual frames** (extract with ffmpeg and look at them).
7. **Deliver SDR Rec.709, never raw HDR.** The iPhone source is HDR (BT.2020/HLG/Dolby
   Vision); uploading HDR makes IG/FB look dark and TikTok look gray. Always tone-map to SDR
   and tag Rec.709 (1-1-1) on export — see [references/color-and-export.md](references/color-and-export.md).
8. **One subfolder per video — `videos/<name>/`.** Each video is fully self-contained
   (source, transcript, `config.py`, cut, stickers, `index.html`, render). Use the helper
   scripts (below) which take a `<name>`; never edit two videos' shared files. Do NOT copy the
   whole project per video — just make a new `videos/<name>/` via `edit/new.sh`.
   **Parallel sessions:** several Claude sessions can run this pipeline at once, each on a
   **different** `<name>`. Only ever build/export/`finish` **your own** `<name>` (never another
   session's); ingest by explicit path when the shared `raw-inbox/`/`screen-inbox/` may hold other
   drops (`edit/new.sh <name> path/to/clip.MOV`); and don't edit shared pipeline code (`edit/*`, the
   skills, root `CLAUDE.md`) mid-job. See CLAUDE.md → "Concurrent sessions".
9. **Generate ALL images fresh for each video; never recycle another video's stickers.** The
   sticker PNGs in `assets/stickers/` belong to the video they were made for. For a new video,
   regenerate every image from THAT transcript's mentions — do not reuse `claude.png`,
   `money-big.png`, etc. just because they exist. Reused, off-topic images are the #1 quality
   failure. If a brand/object recurs across videos, still re-generate (or deliberately re-map)
   it for the new context. **Use a measured number of images — at most 15 per video** (a mix of
   company logos and concept/situation scenes), **spread across the runtime with ≥5 s between
   sticker moments**. The 5 s spacing is WAIVED only for **enumerations** — naming several
   companies/people/examples in a row, each warranting its own sticker back-to-back — but for
   **3+ items named within well under a second of each other** (e.g. "Sol, Terra y Luna"), prefer
   **ONE combined image showing all of them together** over 3+ separate rapid pops: it reads far
   better than a flicker of near-simultaneous stickers, and it frees up budget under the 15-image
   cap for other moments (rejected by the user once as "almost altogether", fixed by combining).
   `build_comp.py` prints a **sticker audit** (count + sub-5 s-gap warnings, auto-allowing tight
   enumeration runs <2 s apart); **relay any flagged inconsistency to the user before
   rendering**, exactly like the silence audit. Captions must still fit in the gaps. **Before
   calling the sticker set done, compute the gap between every consecutive pair of mentions (in
   cut-timeline seconds) and look for long caption-only stretches with no visual support** — as a
   guide, >12–15 s bare is worth a look. Re-read the transcript for a moment worth illustrating in
   each such stretch (a brand mentioned neutrally, a concept, an action) rather than only
   illustrating the first obvious pass; this was missed in a real video (several 15–33 s bare
   stretches) until the user pointed it out.
10. **Every image is a CARTOON, but grounded in the REAL thing as a reference — never blind,
   never the plain logo.** Download the real asset first (brand mark, person's photo, flag,
   emblem) and feed it to `google/nano-banana-edit` as `image_urls` so the cartoon stays
   faithful (shape, colors, likeness). Plain downloaded logos read as "stock" and a
   blind `nano-banana` generation goes off-model — both got rejected. Scenes are allowed when a
   moment is an action/analogy: keep them to **1–3 cartoon characters**, same flat die-cut
   style. So: **brand → use its LOGOMARK / BRANDMARK ONLY** — download the icon **without the
   wordmark** (the OpenAI blossom, Google "G", Meta loop, Microsoft squares, Amazon smile, the
   Broadcom emblem; crop the mark off a horizontal logo if there's no standalone file) and
   `nano-banana-edit` it into the **same flat cartoon die-cut style as the other stickers**.
   Feeding ONLY the icon keeps diffusion away from lettering, so the marks match the concept
   scenes instead of reading as flat stock logos. **Never redraw a wordmark** (diffusion mangles
   text — rejected). **MANDATORY fidelity gate (this is how the recurring "wrong logo" complaint
   gets fixed): after generating each brand mark, put the REAL reference next to the output
   (`logo_kit.verify_sheet`) and confirm it's UNMISTAKABLY the same logo** — nano-banana drifts
   (recolors a black mark, invents a center shape, restructures an abstract mark). Regenerate
   naming the drift; if it still won't match in ~2 tries (abstract marks like Zhipu's cluster),
   **`frame_logo` the real mark — accuracy beats a pretty-but-wrong cartoon.** **Two brands named
   together → generate each as its OWN single sticker, verify each, then `logo_kit.compose_pair`
   them side-by-side — NEVER cram two logos into one nano-banana prompt (it mangles both).** And
   **eyeball every ref**: `simple-icons` returns a WORDMARK for some slugs (`coinbase`, `uber`) and
   an outdated/wrong mark for others (Coinbase is a blue circle-in-circle coin, not a "C" tile) —
   use the official Wikimedia icon or `frame_logo` instead. **Assume a mark EXISTS and hunt for it first** — check **Simple Icons**
   (`cdn.jsdelivr.net/npm/simple-icons@latest/icons/<slug>.svg`, verify the slug at
   simpleicons.org) before anything else — it's a curated, verified brand-mark set and covers
   most "wordmark" brands' separable app-icon/brandmark too (Nvidia's green eye, cropped from the
   github.com/NVIDIA avatar; the emblem beside a horizontal logo). **A company's GitHub org
   avatar is NOT always its product's icon** — e.g. Anthropic's org avatar (an "A" mark) is a
   *different symbol* from Claude's actual product icon (the sunburst/asterisk, `simple-icons`
   slug `claude`); verify by eye against the real product before generating. A bare single-glyph
   mark that could read as a generic UI symbol (X's crossing bars looking like a close/cancel
   icon) should be drawn inside its real app-icon tile (X's black rounded-square, white X
   centered) rather than floating alone. Only a brand with GENUINELY no icon — plain text and
   nothing else — falls back to the framed REAL logo card (`frame_logo`). Country → cartoon
   waving flag from the real flag; concept → minimal cartoon scene. **POWER framing → the REAL
   logo mark, glowing/empowered, NOT a generic character:** when a model/company/brand is
   described by its *power or how good it is* ("el más poderoso", "superpoder", "el mejor", "una
   bestia", strongest/fastest), don't settle for the plain flat logo-mark, but don't invent an
   unrelated character either — **redraw the real mark faithfully** (same reference + prompt as
   any logomark) with a dramatic radiating glow, crackling energy bolts and a bright light-burst
   aura around it; the recognizable brand shape itself never turns into a body/robot/figure.
   (An earlier version of this — full muscular superhero characters using only the brand's colors
   — was rejected by the user for not actually showing the real logo.) Generate with
   `google/nano-banana-edit`, grounded on the real reference. (A brand named neutrally still uses
   the plain logo-mark with no glow; the energy treatment is specifically for the "it's
   powerful/amazing" beat.) **Exception — a real, NAMED person is the one thing you do NOT
   cartoonize:** use a REAL photo framed in a ring (`scripts/make_avatar.py`, which **centers the
   crop on the face** — same ring/outline as the creator's own avatar), never a caricature.
11. **Run the FULL CHECKUP before you EVER present the video or suggest titles — it is a gate, not
   optional.** `python3 edit/checkup.py <name>` independently double-checks (A) that **all the voice
   is spoken correctly** — re-deriving the silence, dropped-word, **boundary-clip** (voiced
   word-endings — the "you cut my voice" failure) and RMS audits from the raw source/cut AUDIO, plus
   a completeness check that every kept word made it into the captions — and (B) that **every image
   obeys the rules** (present, freshly keyed, right size; + a `_checkup_stickers.png` contact sheet
   you MUST eyeball for on-topic + correct KIND per Rule 9/10, incl. the power-framing rule). It must
   exit **PASS** (0 hard fails) and you must resolve its review flags AND eyeball the sheet **before**
   telling the user the video is ready. Never present a cut whose checkup hasn't passed. (This is how
   the recurring "cuts in my voice" / off-topic-image failures get caught every time, not by luck.)

## Pipeline overview — per-video subfolders + helper scripts

Each video lives in `videos/<name>/`. Drive it with the scripts (all take `<name>`); the Python
builders read `videos/<name>/config.py` (per-video `SEGS`, `MENTIONS`, `TITLE`, `ACCENT`) and
write into that subfolder. **Preview is free; the slow render is only the final step.**

```
1. drop recording in raw-inbox/    →  edit/new.sh <name>      (ingest + transcribe + scaffold config.py)
       new.sh transcribes with ElevenLabs Scribe (accurate proper nouns), --lang es by default.
       Override: edit/new.sh <name> --lang <code>. Whisper-small is only the fallback.
       Optional: drop phone-of-screen clips in screen-inbox/ first — new.sh ingests them too.
2. fill SEGS+MENTIONS (+ SCREENS) in videos/<name>/config.py ; FRESH stickers → videos/<name>/stickers/
       Leave TITLE + FOLLOW_HANDLE at their working defaults — they are confirmed LAST (Hard Rule 1), not now.
3. edit/build.sh <name>            →  cut.mp4 + hairline + index.html   (FAST — no full render)
4. npm run dev                     →  preview videos/<name>/index.html in the studio (scrub/iterate)
5. edit/checkup.py <name>          →  MANDATORY GATE (Hard Rule 11): double-checks ALL voice + ALL images.
                                      Must PASS + eyeball _checkup_stickers.png BEFORE presenting/titles.
6. edit/export.sh <name>           →  videos/<name>/<name>_REC709.mp4   (SLOW — only once checkup passes + approved)
7. confirm TITLE + @handle, then  edit/ready.sh <name>  →  copy master to sibling ready-to-upload/ (MANDATORY, before cleanup)
8. upload it, then  edit/finish.sh <name>   →  delete everything for that video (manual)
```

`edit/build.sh` = `build_cut.py <name> --cut` → `detect_head_bounds.py <name>` → `build_comp.py <name>`.
Shared/reused across videos (not per-video): `assets/sfx/`, `music/` (drop tracks here),
`assets/stickers/gustavo.jpeg` + `gustavo-avatar.png`. Never hand-edit `index.html` (regenerated).

## Step 1 — Cut to the best takes

Input: `videos/<name>/transcript.json` (ElevenLabs Scribe via `edit/new.sh` — the only
transcriber). **First read the full transcript text**: find repeated lines
(keep the last clean take) AND spoken edit instructions ("Claude, elimínalo", "eso está mal, el
bueno es este") — drop the flub AND the instruction. ElevenLabs tags long pauses as
`audio_event`s, so they map every silence for you.

In `videos/<name>/config.py` (read by `build_cut.py <name>`) — **set the TIGHT knobs**:
- `SEGS` = list of `(first_word_start, last_word_start)` source-second blocks, retakes/instructions dropped.
- `PRE_PAD=0.04`, `POST_PAD=0.06`, `MAX_GAP=0.40` — cuts inter-phrase pauses, keeps intra-phrase rhythm (no jump cuts).
- `MAX_WORD_TAIL=0.60` — cap each word's effective end to trim trailing murmur/whisper.
- **Spelled-out punctuation is auto-exempt.** Tokens the creator pronounces the punctuation of
  aloud — `skill.md` ("skill punto eme de"), `Claude.md`, `sappiai.com` ("punto com"), `src/app`
  ("barra") — run long, so `build_cut` automatically keeps their FULL end (regex `\w[./]\w`: a
  `.`/`/` with a word char on both sides). Without this the cap chops the spoken suffix ("…eme de")
  and splits the segment mid-word. A trailing `.` (sentence end) or `...` (ellipsis) is NOT exempt.
- `WORD_TAIL_FULL=[src_word_start, ...]` — manual version of the above for any other genuinely-long
  word (e.g. "automáticamente") the cap would clip mid-pronunciation. Surgical; prefer over raising
  `MAX_WORD_TAIL`. See cut-tuning.md.
- `OUT_OVERRIDES={src_word_start: hard_src_out}` — trim a HELD sentence-final word whose Scribe
  token is inflated ~0.3-0.5s into true silence ("díaaa", "parteees", "mandooo"). Set the out just
  after the voiced end (verify by RMS). Do this at the SOURCE instead of a cut-time `CUT_KILL`: it
  removes the dead air without clipping the word AND can't overrun the next segment's onset (a
  cut-time kill that ends past a join WILL clip the next line's first word — a real failure mode).
- `CAPTION_FIXES` — `{lowercased_word: replacement}` for any residual mishears (e.g.
  `{"queed":"Qwen","kimi":"Kimi"}`); applied to captions by `build_comp.py`, timing untouched.
- `OUT_OVERRIDES` / `CUT_KILL` — hard out-points / cut-timeline ranges for stubborn tails.
- **Silence audit**: `build_cut.py` prints `max inter-word gap` + `gaps > MAX_GAP+0.05`. It MUST
  be **0** — if not, it lists each surviving pause; split the SEGS block at that pause.
- **Dropped-final-word audit**: `build_cut.py` also prints `dropped-word audit: N SEG end(s)…`. It
  MUST be **0**. A SEG is `(first, LAST_word_start)`; if your `last` lands on the second-to-last
  word, the real final word is silently dropped (ending on `"que"` drops `"aprendió"`; on `"lo"`
  drops `"ejecute"`). When flagged, push that SEG's `last` to the NEXT word's start it names.
  **One legit exception — a deliberate retake boundary:** when the kept word ends a complete clause
  and the word the audit names next is a *dropped flubbed take* sitting ~0s after it (e.g. keep
  "…una serie de preguntas:" then cut to a clean re-take of the questions, dropping the stuttered
  first attempt), the flag is a false positive — do NOT extend (that re-adds the flub). Verify by
  reading the transcript and note it; don't blindly obey the auto-suggestion at take seams.
- **Boundary-clip audit** (catches "you cut my voice" — the silence/RMS audits do NOT): `build_cut.py`
  prints `boundary-clip audit: N boundary word(s) clipped mid-voice`. It MUST be **0**. It decodes
  the SOURCE audio and, for each kept segment's last word, checks whether the word is still VOICED
  past the cut point — i.e. the `MAX_WORD_TAIL=0.60` cap chopped a long word's final syllables (and
  usually fabricated a mid-phrase split too). When flagged it names the words and prints
  `WORD_TAIL_FULL += [...]` — paste those `src_word_start`s into `config.py` and re-cut. (Long
  5-syllable words — "gubernamentales", "seleccionados", "justificación", "artificiales",
  "tecnológico" — are the usual offenders.) A held-onset word (Scribe tags its start early, e.g.
  "Estamos") can also show here: fix it at the SOURCE by anchoring the SEG's `first` to the word's
  true voiced onset (and correct the word's `start` in `transcript.json`) rather than a fragile `CUT_KILL`.
- **Gaze audit**: extract a face crop every ~0.35s per segment (`crop=1000:1000:580:850`) and
  drop any sub-range where the speaker looks away (remove from `SEGS` or add a `CUT_KILL`).

Joints use 12ms audio fades to avoid clicks. Output is **2160×3840 (4K vertical) @60fps**, CRF
18, and the HDR source is **tone-mapped HLG→SDR Rec.709 here** (needs a zscale ffmpeg — see
color-and-export.md; the tone-map is resolution-independent, so 4K is identical color to the old
1080p path). iPhone HDR sources are 4K so this is a passthrough scale; `build_cut.py` warns if a
source is smaller (it would be a fake upscale). Run `python3 edit/build_cut.py <name>` (dry run, prints stats) then
`--cut` — or just `edit/build.sh <name>` for cut+hairline+index in one go.

See [references/cut-tuning.md](references/cut-tuning.md) for the exact knobs and the
energy-analysis recipe.

## Step 2 — Sticker images (synced, FRESH per video)

> **Generate every image fresh for this video** (Hard Rule 9). First read the transcript and
> list the moments worth an image — brands, objects, actions, analogies, named people — then
> create assets for *those*. Never assume an existing PNG fits; off-topic recycled images are
> the top complaint. Map each to the spoken word in `build_cut.py`'s
> `MENTIONS = [(src_word_start, sticker_id)]`, built from THIS transcript.

Image kinds:

- **Brand logomarks** → faithful cartoon of the **ICON ONLY, no wordmark**. Download the
  brandmark (Wikimedia symbol/icon files — e.g. `OpenAI logo 2025 (symbol).svg`, `Google "G"
  logo.svg`, `Meta Platforms Inc. logo (cropped).svg` = loop only, `Microsoft icon.svg`, `Amazon
  icon.svg`; or crop the emblem/app-icon off a fuller logo — e.g. Nvidia's green **eye** from the
  `github.com/NVIDIA` avatar, mask the green pixels' bbox), upload to Kie, redraw with
  **`google/nano-banana-edit`** so it matches the concept-scene die-cut style. Only a brand with
  GENUINELY no mark (plain text) → PIL `frame_logo` card instead (never diffuse a wordmark — it
  mangles the text).
- **Situations / actions / examples** → **multi-character cartoon scenes** (2–3 characters
  acting out the moment, e.g. "scientists shoveling money into a robot's head"). Generate with
  **`google/nano-banana`**. Whenever the speaker describes an action or analogy, make an image.
- **Brand/model framed by its POWER** ("el más poderoso", "superpoder", "el mejor", how
  good/strong it is) → **the real logo mark, glowing/empowered** — same faithful redraw as a
  normal logomark, surrounded by a radiating glow, energy bolts and light rays; the mark itself
  never becomes a character/body/robot (Hard Rule 10). `google/nano-banana-edit`, grounded on the
  real reference. Use this over the plain (non-glowing) logo-mark whenever the beat is "it's
  powerful/amazing".
- **Real, named people** → **a real photo, NOT a cartoon** (Hard Rule 10). Fetch a portrait
  (Wikimedia `Special:FilePath/<Name>.jpg?width=600`, or an official source), frame it as a
  circle with `scripts/make_avatar.py` — which **centers the crop on the face** (skin-tone
  centroid) so an off-center/side-glance portrait still lands the face in the ring, same
  ring/outline as the creator's avatar. Do not cartoonize a real individual.

Place images **centered at chest height (y≈1400)**, adaptive size (explicit `width`+`height`,
`object-fit:contain` — never `height:auto`, the renderer stretches it), never over the face.
**An image must NEVER touch or block the head — not the hair (top) nor the chin (bottom).**
`build_comp.py` floors every sticker's TOP edge below `chin.txt` (the per-video chin floor from
`detect_head_bounds.py`), shrinking a too-tall image to fit between the chin and the frame
bottom, and the pop grows from the bottom (`transform-origin:50% 100%`) so the overshoot can't
rise into the chin. Re-run `detect_head_bounds.py` per video and **verify on a frame that no
sticker reaches the chin** (raise `chin.txt` by eye if needed). Each pop plays the **pop-click**
SFX on the exact frame.

Style prompt, Kie endpoints, the 403/User-Agent workaround, the upload host, and background
keying (corner flood-fill, not u2net — preserves the white sticker border) are in
[references/sticker-pipeline.md](references/sticker-pipeline.md). Helper:
`scripts/key_sticker.py`.

## Step 2b — Screen-recording B-roll (optional)

> **Opt-in — skip this entire step by default.** Only do it when the user explicitly asks for
> screen recordings OR there are clips in `screen-inbox/`. With `SCREENS` empty and no clips, the
> pipeline behaves exactly as if this feature didn't exist (no screen folders, no overlays, every
> caption/sticker as normal). Don't add screen overlays unprompted.

For segments where Gustavo reads off his Mac (phone-of-screen clips) instead of looking at the
camera. The screen footage **replaces the FACE VIDEO only for that segment** — his face-cam
**voice keeps playing underneath** (the clip's own audio is dropped), and the **title + music stay
unchanged**. Captions and stickers are **auto-hidden** during the window.

1. Drop the clip(s) in `screen-inbox/` (parallel to `raw-inbox/`) **before** `edit/new.sh` — it
   ingests them to `videos/<name>/screens/raw/`. (Or place them there by hand later.)
2. Map each in `config.py`: `SCREENS = [(first_word_start, last_word_start, "clip.mov")]` —
   SOURCE-second word anchors (same convention as `SEGS`/`MENTIONS`). The span of those spoken
   words defines the window; the swap is frame-synced to the cut.
3. `build_cut.py` tone-maps each clip (only if it's HDR), fits it into the 4K 9:16 frame
   (`object-fit:contain` over black, so a landscape Mac screen letterboxes and the face is fully
   occluded), **drops the audio**, and writes `videos/<name>/screens/<id>.mp4` + the cut-timeline
   window to `screens.json`. It **warns if a clip is shorter than its window** (it would
   freeze/blank at the tail — re-record longer or tighten the span).
4. The clip plays from its start for the window length. The face-cam shot ends the instant the
   screen begins and resumes the instant it ends — verify the two boundaries on rendered frames.

## Step 3 — Compose (build_comp.py)

- **Title card**: persistent, **centered text**, two lines allowed, **square corners (no
  bevels)**, **dark liquid-glass** background (`rgba(3,4,7,.46)` + `backdrop-filter: blur(18px)
  saturate(125%)` + faint white rim — kept dark, not gray). Auto-fit base **66px** (0.75× the
  old 88px). Editable via the `title` composition variable. **It fades OUT while a screen
  recording is on screen and fades back IN when each screen clip ends** (the screen B-roll is the
  focus — nothing overlays it).
  - **Vertical position is dynamic — measured per video, never hardcoded.** The card is
    centered in the band between the top of frame (y=0) and **where the hair starts**. Run
    `python3 edit/detect_head_bounds.py <name>` → writes `videos/<name>/hairline.txt` (top of
    hair) **and** `videos/<name>/chin.txt` (a safe floor below the chin — see Stickers);
    `build_comp.py` reads hairline and sets `#title-card { height: <hairline>px }`. Re-run it for
    every video (different framing = different bounds) and **verify on a rendered frame that
    the card never touches the hair**. If detection looks off, set the txt files by eye
    from an extracted frame.
- **Captions**: karaoke, chest zone, **mutually exclusive with stickers AND screen overlays**
  (drop/trim any caption window that overlaps a sticker or screen-recording window + small guard).
  Current house style:
  **white-filled letters with a 5px black outline** (`-webkit-text-stroke` +
  `paint-order: stroke fill`), no container box. The active (karaoke) word gets a **square
  accent-colored block behind it** (`#487d00` green default, set as the `accent` variable) —
  **transient**: only the currently-spoken word is lit, clearing as the next word activates.
  (Earlier styles — black fill + white outline w/ green active fill, and a black pill with
  white text — live in git history.)
- **Intro**: 1.3s zoom-out + fade-in on a non-timed `#intro-wrap` around the video; **camera
  shutter** SFX at 0.05s.
- **Stickers**: scale-pop in (`back.out(1.7)`), pop-click SFX, auto-truncate before the next
  mention.
- **Screen overlays**: full-frame muted `<video>` (`.scr`, z-index 6) over the face for each
  `SCREENS` window; **title fades out for the window** (returns after), captions/stickers
  suppressed. Voice continues from `#base-audio`. See Step 2b.
- **"comenta la palabra X" callout**: auto-detected from the transcript by `build_cut.py`
  (override with `CALLOUT_WORD`/`CALLOUT_AT` in config.py — auto-detect needs the literal word
  "palabra"; for "Comenta CLAUDE" set them explicitly). Anchored to the **bottom of the title
  band** (its OWN track-index 8 — never share track 4 with the title clip) so it **never covers
  the face**. Style is deliberately **distinct from captions/title**: a `«WORD»` chip in a
  **monospace typewriter font** (JetBrains Mono) on the **dark liquid-glass box** (same as the
  title), that **types in char-by-char**, holds long enough to read, then **fades out** before the
  end. A **chalk-on-chalkboard writing SFX** (`assets/sfx/writing-blackboard.mp3`, track 9) is
  **synced to the typing** — it starts with the first letter and stops exactly when the last letter
  is written (`data-duration` clips the continuous recording to the typing span). (Earlier style — a green
  accent-block chip in the caption font held to the end, no SFX — is in git history.)
- **Follow/CTA scene**: the user's circular avatar (`scripts/make_avatar.py` from a photo,
  white sticker ring) + `@handle` + a **CSS** SÍGUEME button (build the button in CSS, not as
  an AI sticker — AI sticker "paper" leaves an un-keyable white box).
- **Audio**: separate `<audio>` for the video's own track (volume 1) + a **music bed at
  −15 dB** (`volume = 10^(-15/20) ≈ 0.178`), full length, hard-cut at the end. SFX on their
  own track.

`TOTAL` is read from `edit/edl.json` so it always matches the cut.

## Step 4 — SFX & music

- Image pop: `assets/sfx/pop-click.mp3` (Mixkit "Hard pop click", #2364).
- Intro: `assets/sfx/camera.mp3` (Mixkit camera shutter).
- Callout typing: `assets/sfx/writing-blackboard.mp3` — a continuous chalkboard-writing recording
  (Mixkit "Writing on blackboard" #2366), synced to the callout's typewriter reveal (Step 3).
- Source/audition more from Mixkit (free, no attribution): build an HTML audition page of
  candidates so the user picks by ear. Categories: golf, camera, pop, whoosh. Paste any
  `assets.mixkit.co/active_storage/sfx/<id>/<id>-preview.mp3` to add one.
- Music: drop tracks into `music/`; pick per video in `config.py` (`MUSIC = "music/track.mp3"`,
  default `music/background-music.mp3`, `""` = none) and `MUSIC_DB` (**default -15**). If quiet
  lines get buried, lower `MUSIC_DB` or offer speech-ducking.

## Step 5 — Build, PREVIEW, then export, QC

**Preview before rendering.** The full render is slow; don't run it to check the edit. Build
(fast) then scrub the live preview; only export once it's approved.

```bash
edit/build.sh <name>     # build_cut --cut + detect_head_bounds + build_comp  (FAST, no full render)
npm run check            # lint + validate + inspect — must pass
npm run dev              # preview: open videos/<name>/index.html in the studio (localhost:3002)
# iterate: edit videos/<name>/config.py or stickers → edit/build.sh <name> → refresh preview
python3 edit/checkup.py <name>   # MANDATORY GATE (Hard Rule 11) — voice + images. Must PASS, and
                                 # you must EYEBALL videos/<name>/_checkup_stickers.png, BEFORE export/present.
edit/export.sh <name>    # ONLY once checkup passes + approved — render @60fps + 2-pass Rec.709 master (SLOW)
```
`checkup.py` is your last line of defense before the user ever sees the video (Step 6 confirms
title/handle *after*). It re-derives every voice audit from the raw audio (so a clipped word or a
dropped word is caught independently of the builders) and mechanically vets every sticker, then
writes a contact sheet you review by eye for on-topic + correct KIND (logo-mark / glowing-logo-for-power
/ real-photo-for-person / flag / scene). If it FAILS or flags anything, fix and re-run — never
present a video whose checkup isn't green.
`export.sh` writes `videos/<name>/<name>_REC709.mp4` — the single universal **Rec.709 (1-1-1),
H.264 High, 60fps, AAC 48kHz** master. **Default is 2K (1080×1920)** via `--resolution portrait`
(1× DPR, default bitrate 16M) — it renders **~4× faster than 4K** (4K was too slow for the time it
took). For a true 4K (2160×3840) master, pass `4k`: `edit/export.sh <name> "" 4k` (2× DPR, ~40M,
slow). The HLG→SDR tone-map already happened in `build_cut.py` (zscale + `hable`); see
[references/color-and-export.md](references/color-and-export.md) (Chrome `--sdr` alone washed out —
don't use it as the tone-map).

QC the exported master: extract frames at the title, a caption-only beat, several sticker
beats, any screen-recording window (+ its two boundaries), the callout, and the CTA, and **look
at them**. Verify: face never covered; captions legible over shirt and dark areas; glass title
shows video through it; no caption under any sticker; **screen footage occludes the face with the
title still on top, no caption/sticker over it, and voice continuing**; the callout chip sits near
the title and never on the face; **color natural — not dark, not gray**. `ffprobe` must show
**`1080×1920`** (or `2160×3840` if exported with `4k`), `bt709` primaries/transfer/space,
`yuv420p`, `60/1`, `aac/48000/2`.

**Change the title without editing code:** `edit TITLE in videos/<name>/config.py`, or at
render: `npx hyperframes render -c videos/<name>/index.html --variables '{"title":"NUEVO"}' --fps 60 -o videos/<name>/out.mp4`

**Stage the upload-ready copy FIRST (mandatory, after title/@handle confirmed):**
`edit/ready.sh <name>` copies the final `<name>_REC709.mp4` to the `ready-to-upload/` folder
beside the repo (override with `READY_DIR=…`). This must run before
any cleanup so the finished video survives the wipe.

**Delete when done (manual):** `edit/finish.sh <name>` removes the whole `videos/<name>/`
(add `--keep-inputs` to keep source+transcript+config for a later re-edit). **Never run `finish.sh`
until `ready.sh` has staged the master** — otherwise the only upload copy is gone.

## Project layout

```
raw-inbox/                     # drop raw face-cam recordings here  (edit/new.sh picks them up)
screen-inbox/                  # OPTIONAL phone-of-screen B-roll clips (edit/new.sh ingests them if present)
videos/<name>/                 # one self-contained subfolder per video:
  source.MOV, transcript.json, config.py   # inputs (config = SEGS, MENTIONS, SCREENS, TITLE, ACCENT)
  edl.json, cut_words.json, mentions.json, screens.json, callout.json, hairline.txt, chin.txt, cut.mp4   # built
  stickers/<id>.png (+ raw/)   # FRESH per video; real people = real photo
  screens/<id>.mp4 (+ raw/)    # screen B-roll: muted SDR clip (raw/ = the ingested original)
  gen_stickers.py              # per-video sticker generator (refs→nano-banana(-edit)/frame_logo→key)
  _checkup_stickers.png        # contact sheet written by checkup.py (eyeball before presenting)
  index.html, <name>_REC709.mp4
edit/                          # shared builders + scripts (new/build/checkup/export/ready/finish, *.py)
../ready-to-upload/            # sibling of the repo: upload-ready masters (edit/ready.sh copies here before cleanup; override READY_DIR)
assets/sfx/{pop-click,camera}.mp3 ; music/*.mp3 (drop tracks here)   # shared, reused
assets/stickers/gustavo.jpeg (+ gustavo-avatar.png)       # shared avatar
~/.local/bin/ffmpeg-tonemap    # zscale ffmpeg for HLG→SDR (see color-and-export.md)
.env → KIEAI_API_KEY           # Kie AI image generation
```

## Reference docs (load when needed)

- [references/cut-tuning.md](references/cut-tuning.md) — EDL knobs, silence/whisper RMS recipe, gaze audit.
- [references/sticker-pipeline.md](references/sticker-pipeline.md) — Kie AI endpoints + models, logo refs, prompts, keying.
- [references/composition-layout.md](references/composition-layout.md) — exact CSS/JS for title, captions, intro, follow scene, audio levels.
- [references/hyperframes-gotchas.md](references/hyperframes-gotchas.md) — clip-over-video rule and other traps.
- [references/color-and-export.md](references/color-and-export.md) — HDR→SDR fix, Rec.709 delivery spec, `export.sh`, color QC.
