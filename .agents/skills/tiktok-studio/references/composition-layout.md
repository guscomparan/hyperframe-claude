# Composition layout — title, captions, intro, follow, audio

Exact patterns `build_comp.py` emits. All overlays are `class="clip"` on tracks **above** the
video (track 0). Tracks: 0 video, 1 video-audio, 2 stickers + screen overlays, 3 captions,
4 title, 5 SFX (pop-click), 6 music, 7 camera SFX, 8 callout (its OWN track — must not share
track 4 with the persistent title clip, or they overlap-lint), 9 callout writing-blackboard SFX
(own track so it never overlaps the callout visual on track 8).

## Title card (persistent, editable, dark glass)

- **Band height = the hairline, measured per video — never hardcode.** Run
  `python3 edit/detect_head_bounds.py <name>` → writes `videos/<name>/hairline.txt` (top of hair)
  and `videos/<name>/chin.txt` (chin floor for stickers); `build_comp.py` reads the hairline.
  `#title-card { position:absolute; top:0; height:<hairline>px; display:flex; align-items:center;
  justify-content:center }` centers the card in the band between the top of frame and where the
  hair starts. Verify on a rendered frame that it never touches the hair; re-measure for every
  new video (different framing → different hairline).
- Card: **centered text**, two lines allowed, square corners, auto-fit base **66px** (0.75×).
  Dark glass — translucent but a near-black fill (not the old gray), faint rim.
  ```css
  #title-card .card {
    display:inline-block; color:#fff; font-weight:800; text-transform:uppercase;
    letter-spacing:1px; line-height:1.12; padding:22px 36px; border-radius:0;
    max-width:880px; font-size:66px; text-align:center;
    background: rgba(3,4,7,0.46);                      /* DARK translucent (not gray) */
    border: 1.5px solid rgba(255,255,255,0.12);        /* faint rim */
    backdrop-filter: blur(18px) saturate(125%);        /* liquid glass */
    -webkit-backdrop-filter: blur(18px) saturate(125%);
    box-shadow: 0 10px 34px rgba(0,0,0,.4), inset 0 1px 0 rgba(255,255,255,.14);
    text-shadow: 0 2px 12px rgba(0,0,0,.7);
  }
  ```
  Auto-fit loop: start 66px, shrink by 3 until height ≤ `font*1.12*2 + 48` (≤2 lines), floor 40.
- Editable via composition variables on `<html data-composition-variables=...>`:
  `title` (string) and `accent` (color). Read with `window.__hyperframes.getVariables()`.
  Override at render: `--variables '{"title":"...","accent":"#487d00"}'`.
- **Note:** if `backdrop-filter` doesn't sample the video in render, the translucent fill
  still shows the video through — verify on a real rendered frame.

## Captions (karaoke, white-on-block house style)

- Band centered at chest (`#captions { top:1180px; height:440px; display:flex; align-items:center;
  justify-content:center }`), same zone as stickers.
- White fill + black outline, no container box:
  ```css
  .cgroup .cbg { display:inline-block; max-width:920px; text-align:center; }   /* no background */
  .cgroup .w {
    display:inline-block; padding:2px 10px; color:#fff;
    -webkit-text-stroke:5px #000; paint-order:stroke fill;     /* black outline behind white */
    background-color:transparent; border-radius:0;             /* square block when highlighted */
    text-shadow:0 2px 6px rgba(0,0,0,.35);
  }
  ```
- Active (karaoke) word: a **square accent block appears behind it** —
  `tl.set(ws,{backgroundColor:ACCENT,scale:1.05})`, revert to
  `tl.set(ws,{backgroundColor:"transparent",scale:1})`. **Transient**: only the current word is
  lit; the block clears as the next word activates. ACCENT (`#487d00` green default) is the
  editable `accent` variable. (Previous styles — black fill + white outline w/ green active fill,
  and a black pill + white text — in git history.)
- **Mutual exclusion with stickers AND screen overlays** (the load-bearing rule): `blocked_ivals`
  = sticker windows `[start-0.05, start+dur+0.05]` **plus** screen windows `[start-0.05, end+0.05]`;
  for each caption group compute the largest free sub-window via `free_window(gs,ge)` (drop if <
  0.4s left). Verify zero real overlap before render:
  ```python
  for s in sticks:
    a,b = s['start']-.05, s['start']+s['dur']+.05
    for g in groups:
      assert not (g['start']<b and g['end']>a) or (min(b,g['end'])-max(a,g['start']))<=0  # boundary touch ok
  ```
- Every group gets a hard `tl.set(el,{opacity:0,visibility:"hidden"}, g.end)` kill + a
  self-lint pass.

## Intro (zoom + camera SFX)

```js
tl.fromTo("#intro-wrap", {scale:1.18,opacity:0}, {scale:1,opacity:1,duration:1.3,ease:"power2.out"}, 0);
```
`#intro-wrap` is a **non-timed** div wrapping the video (animate the wrapper, not the clip —
the framework forces clip opacity to 1). Camera SFX clip at `data-start="0.05"`.

## Follow / CTA scene

Special-cased in `sticker_html()` when `brand=="follow"`: a `.follow-scene` flex column with
the user's circular avatar (`<user>-avatar.png`), an `@handle` pill, and a **CSS** SÍGUEME
button (red pill, white border, white "+" in a circle). Reuses the `#stk-{i}` id so the
generic scale-pop + pop-click apply. Avatar built by `scripts/make_avatar.py` (center-square
crop, circular mask, white ring + thin dark outline).

## Screen-recording overlays (`.scr`)

B-roll that replaces the FACE VIDEO (not the voice) for a window — see SKILL.md Step 2b. Config:
`SCREENS = [(first_word_start, last_word_start, "clip.mov")]` (SOURCE seconds). `build_cut.py`
remaps the word span → cut-timeline window (`screens.json`), tone-maps the clip **only if HDR**
(`color_transfer` arib-std-b67/smpte2084), fits it into 4K with
`scale=2160:3840:force_original_aspect_ratio=decrease`, **drops audio (`-an`)**, and writes
`videos/<name>/screens/<id>.mp4`. `build_comp.py` emits one muted, full-frame `<video>` per window:

```html
<video class="clip scr" id="scr-0" src="videos/<name>/screens/<id>.mp4"
       data-start="<cut_start>" data-duration="<window>" data-track-index="2" muted playsinline></video>
```
```css
.scr { position:absolute; inset:0; width:1080px; height:1920px;
       object-fit:contain; background:#000; z-index:6; }   /* black bg occludes the face + letterboxes */
```
The voice keeps playing from `#base-audio` (unchanged). The **title fades OUT while a screen clip
is showing and fades back IN when it ends** (GSAP tweens on `#title-card .card` at each window's
`[start,end]`, driven by `__SCREENS_JSON__`) — the screen recording is the focus, so nothing
overlays it. Captions/stickers in the window are dropped (`blocked_ivals`, above; stickers filtered
out before HTML emit). The clip plays from its start for `data-duration` — `build_cut.py` warns if a
clip is shorter than its window (it would freeze/blank at the tail).

## "comenta la palabra X" callout (`#callout`)

Auto-detected by `build_cut.py` (scan `cut_words` for `coment…` then `palabra` → next word; synced
to the `comenta` start) → `callout.json` `{word, time}`; `CALLOUT_WORD`/`CALLOUT_AT` in config.py
override. A clip in the **title band**, bottom-aligned so it never reaches the face. Style: a
**distinct monospace "typewriter" font** (JetBrains Mono, embedded locally via `@font-face` from the
committed `assets/fonts/JetBrainsMono-Bold.ttf` — no network fetch in the sandboxed renderer;
falls back to `monospace`) on the **same dark liquid-glass box as the title** (NOT the caption
accent-block style) — deliberately different from captions/title so the "comment this word" CTA
reads as its own element:

```css
#callout { position:absolute; top:0; left:0; right:0; height:<hairline>px; z-index:8;
           display:flex; align-items:flex-end; justify-content:center; padding:0 70px 10px; }
#callout .callout-chip {                       /* dark glass box, mono font, fit to the word */
  font-family:"JetBrains Mono",ui-monospace,monospace; font-weight:700; font-size:40px;
  text-transform:uppercase; color:#fff; background:rgba(3,4,7,.46);
  border:1.5px solid rgba(255,255,255,.12); backdrop-filter:blur(18px) saturate(125%);
  padding:10px 24px; transform-origin:50% 100%; }
#callout .callout-chip .cguard{opacity:.6}  #callout .callout-chip .cchar{display:inline-block}
```
```js
// chip built in JS as «  + per-char spans (opacity 0) + »  so it can TYPE in, then fade out.
tl.fromTo("#callout .callout-chip",{scale:.6,opacity:0,y:-12},{scale:1,opacity:1,y:0,duration:.45,ease:"back.out(1.5)"},t0);
tl.to(cchars,{opacity:1,duration:.01,stagger:.085,ease:"none"},t0+0.22);      // typewriter reveal
var outAt=Math.max(t0+0.22+cchars.length*0.085+2.6, TOTAL-1.1);               // hold to read, then
tl.to("#callout .callout-chip",{opacity:0,y:-16,duration:.6,ease:"power2.in"},outAt);  // fade out
```
A **chalk-on-chalkboard writing SFX** (`assets/sfx/writing-blackboard.mp3`) is **synced to the
typing**: an `<audio>` clip on its **own track 9** with `data-start = callout.time + 0.22` (the
first letter) and `data-duration = (n-1)·0.085 + 0.1` (ends just after the last).
`writing-blackboard.mp3` is a continuous ~5 s chalkboard-writing recording (Mixkit "Writing on
blackboard" #2366); `data-duration` clips it so the scratching stops exactly when the word finishes
writing. The `0.22`/`0.085` constants are `TYPE_LEAD`/`TYPE_STEP` in `build_comp.py` and **must
match** the JS typewriter above.

The chip text is `«WORD»` (guards dimmed, letters type in left-to-right). It must stay within
`[0, hairline]` — bottom-aligned at the band edge, which `detect_head_bounds.py` keeps above the hair.

## Audio levels

```html
<audio id="base-audio" ... data-track-index="1" data-volume="1"></audio>
<audio id="bg-music" src="music/background-music.mp3" ... data-track-index="6" data-volume="0.178"></audio> <!-- -15 dB -->
<audio id="sfx-camera" src="assets/sfx/camera.mp3" data-start="0.05" data-duration="0.35" data-track-index="5" data-volume="0.7"></audio>
<!-- one pop-click per sticker on track 5, volume 0.6 -->
```
MUSIC/MUSIC_DB come from `config.py` (**default −15 dB**). `volume = 10^(dB/20)`: −15 dB → 0.178.
Music spans full `TOTAL` and hard-cuts at the end. `TOTAL` is read from `edit/edl.json` so it
tracks the cut automatically.
