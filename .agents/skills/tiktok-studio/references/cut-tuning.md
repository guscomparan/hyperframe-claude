# Cut tuning — transcription, silences, whispers, spoken edit-cues, gaze

The cut is the highest-leverage step **and the one that fails most** — every round of feedback
on this channel has been about **silences/pauses that survived** or **garbled words**. Both
have specific, fixable causes. Be paranoid here.

## 0. Transcribe with ElevenLabs Scribe — the ONLY transcriber (whisper is banned here)

Whisper mangles every proper noun and that poisons both the captions and your own reasoning
about the cut: Claude→"Cloth", Anthropic→"Antropi", DeepSeek→"Dipsick", Qwen→"Juan/QuEED",
Kimi→"Kimmy", Ascend→"Ascent", guardrails→"Gargills". **ElevenLabs Scribe is the only
transcription method** in this project (`scripts/transcribe_elevenlabs.py`, requires
`ELEVENLABS_API_KEY`); `new.sh` errors out rather than fall back to whisper. Scribe also tags
every long pause as an `audio_event` (`"(pausa de N segundos)"`) — a free map of exactly where
the silences are. `build_cut.py` filters to `type=="word"`, so events don't reach the cut, but
READ them to spot pauses and retakes.

## 0b. Listen for SPOKEN edit instructions (this speaker narrates his retakes)

Read the FULL transcript text before cutting. This creator dictates his own edits out loud:
"Esto último está incorrecto, **Claude, elimínalo**. Este que voy a decir ahora es el correcto.",
"Eso está mal, **Claude, también elimínalo. El bueno es este.**" Each marks a flubbed take.
**Cut the flub AND the instruction phrase** (the instruction is not content). Grep the text for
`elimínalo|está mal|el bueno es este|incorrecto|otra vez|déjame` and resolve every one.

**A correction often replaces only the TAIL of a sentence — split mid-sentence.** Don't assume
the retake re-says the whole line. E.g. "Claude solo lee lo que llegó, filtra lo que le importa,
*escribe un párrafo de contexto como historia y lo manda a correr.* Eso último, Claude, está
incorrecto… *escribe un párrafo de contexto por historia y lo manda por correo.*" — keep the
clean head ("Claude solo lee… le importa,") as one SEG, **drop the flubbed tail + the
instruction**, then add the corrected tail as a **separate SEG**. So one spoken sentence becomes
two SEGS with the bad middle excised. **Merged stutter words:** Scribe sometimes lumps a stutter
+ its pause into one multi-second "word" (e.g. `los--los--los` spanning 86–97 s). Don't anchor a
SEG on it — start the block on the **next clean word** (the article loss is inaudible) so the
11 s phantom gap never enters the cut.

## EDL knobs (`edit/build_cut.py`, all overridable in the video's `config.py`)

| Knob | Shared default | Tight default (use this) | Purpose |
|------|------|------|---------|
| `SEGS` | — | — | `(first_word_start, last_word_start)` per kept block. Drop retakes + spoken instructions. |
| `PRE_PAD` / `POST_PAD` | 0.10 / 0.15 | **0.04 / 0.06** | breathing room before/after each take |
| `MAX_GAP` | 0.50 | **0.40** | in-take pauses longer than this are split out (a SEGMENT BOUNDARY) |
| `MAX_WORD_TAIL` | 0.90 | **0.60** | cap each word's effective end — trims trailing murmur/whisper |
| `WORD_TAIL_FULL` | `[]` | — | `[src_word_start, ...]` — exempt genuinely-long words from `MAX_WORD_TAIL` so they keep their full end (fixes a phantom mid-word split — see below) |
| `OUT_OVERRIDES` | `{}` | — | `{last_word_start: hard_src_out}` for stubborn tails |
| `CUT_KILL` | `[]` | — | cut-timeline `(start,end)` ranges to excise post-assembly |
| `IN_EXTEND` | `{}` | — | `{first_word_start: extra_lead_sec}` — pull a segment IN earlier into the preceding silence so a hard-onset name (xAI, OpenAI) isn't eaten by the 12ms fade-in |

With accurate ElevenLabs word-ends, **set in `config.py`**: `MAX_GAP=0.40`, `PRE_PAD=0.04`,
`POST_PAD=0.06`, `MAX_WORD_TAIL=0.60`.

**Why 0.40 and NOT lower (the two-sided trap):** every gap > `MAX_GAP` becomes a *segment
boundary*, i.e. a visible **jump cut**. Setting it too low (0.22, 0.30) cut *inside* phrases —
it split "Fable" from "5", a jump cut mid-brand-name that the user flagged as "kind of cut".
But too high leaves long dead-air silences (the original complaint). The split that works:
**inter-phrase pauses are ≥~0.45s (cut them); intra-phrase rhythm is 0.2–0.4s (KEEP it)** —
`MAX_GAP=0.40` sits in that valley. The huge inter-sentence pauses are already gone because each
SEGS block is one sentence/idea, so 0.40 only governs micro-rhythm. Word inclusion uses
**start** time and clamps inflated ends to the segment out-point.

**Phantom mid-word split (long words) — `WORD_TAIL_FULL`:** `MAX_WORD_TAIL` caps *every* word's
effective end, so a genuinely long word whose real end exceeds the cap (Spanish is full of them —
"automáticamente" ≈1.3s, "reconcentrándote" ≈1.0s) looks like it ends early; the leftover real
audio before the next word then reads as a >`MAX_GAP` gap and the segment is split **mid-word**,
chopping the word. Symptom: a word audibly cut off even though there was no pause. Fix: add that
word's `src_word_start` to `WORD_TAIL_FULL` in `config.py` — it then keeps its full transcript
end and isn't split. This is surgical (only the listed words change); prefer it over raising
`MAX_WORD_TAIL` globally, which loosens murmur-trimming at *every* boundary.

You do **not** have to hunt for these by ear: the **boundary-clip audit** (below) decodes the source
audio and auto-detects every clipped boundary word, printing `WORD_TAIL_FULL += [...]` to paste in.
A **held-onset** word (Scribe tags its start well before the voiced onset — e.g. "Estamos"@25.96
voiced at 26.84) shows up the same way; fix that one at the SOURCE — anchor the SEG's `first` to the
true onset and correct the word's `start` in `transcript.json` — not with a fragile cut-time `CUT_KILL`
(which drifts when any upstream edit changes segment lengths).

Same failure, different trigger: a **multi-word number spoken but transcribed as one token** (e.g.
"cinco punto seis" spoken → Scribe emits a single `"5.6,"` token). If Scribe's `start` for that
token lands late — after the digit has already started being spoken — the internal-gap splitter
reads the gap to the PRECEDING word as `> MAX_GAP` and slices off the token's own onset (symptom:
"the first word of the number gets cut"). Diagnose with the same fine-grained source-audio RMS
envelope (~10ms steps) around the boundary to find the true onset, then correct that token's
`start` in `transcript.json` — same fix as a held-onset word, just on a numeral token instead of a
regular word.

## The audits are MANDATORY — all four must be 0

`build_cut.py` prints four audits every run — **silence**, **dropped-word**, **boundary-clip**
(voiced word-endings), and **RMS silence** (after `--cut`). Each MUST be **0** before you preview
or render. The **boundary-clip audit** is the one that catches "you cut my voice": it measures each
kept segment's last word against the source audio and flags any still voiced past the cut, printing
the exact `WORD_TAIL_FULL += [...]` fix. `silence` catches "too many silences"; the `MAX_GAP` valley
catches the opposite "choppy" failure; `boundary-clip` catches clipped words. Check them ALL.

### Silence audit — detail

`build_cut.py` prints a **silence audit** every run: `silence audit: max inter-word gap X.XXs,
N gap(s) > <MAX_GAP+0.05>s`. The threshold scales with `MAX_GAP`, so it flags only *dead air
that survived* (a SEGS block spanning a real pause) — not the intentional intra-phrase rhythm.
It MUST be **0**. If it flags any, it lists them with cut-timeline timestamps — split the
offending SEGS block at the pause. **Never present or render a cut whose audit is non-zero.**
This catches the "too many silences" failure; the `MAX_GAP` valley (above) catches the opposite
"choppy / kind of cut" failure. Check BOTH every time.

### Dropped-final-word audit — don't end a SEG on the second-to-last word
A SEG is `(first_word_start, LAST_word_start)`. `build_comp`/`build_cut` keep words up to the
word AT `last`, so if `last` lands on the second-to-last word of a phrase, the real final word is
**silently dropped** — ending a SEG on `"que"` drops `"aprendió"`, on `"lo"` drops `"ejecute"`,
on `"estoy"` drops `"contestando»"`. `build_cut.py` prints a `dropped-word audit: N SEG end(s)…`
(MUST be **0**); each flag names the next word and the start to extend the SEG's `last` to. This
is separate from `MAX_WORD_TAIL` chopping (a kept final word losing its tail, e.g. "Claude.**md**"
→ ".md" cut) — that's fixed with `WORD_TAIL_FULL`. Verify word *endings* by ear/envelope, not
just that the word appears: the 0.02 RMS threshold can read a soft ending ("-cias", "-s") as
silence, so a `CUT_KILL` derived from it can clip the tail — cushion each kill start ~0.1s late.

### The word-gap audit has a BLIND SPOT — the RMS audit (after `--cut`) catches it
The gap audit trusts transcript timestamps, but Scribe routinely tags a word's **start** ~0.8s
*before* its real onset right after a long pause (a held "Eeees", "¿Túuu") — so ~1s of silence
hides **inside** that word's span and the gap audit sees a 0.1s gap. The user hears it as a
"small stop". So `build_cut.py --cut` also runs an **RMS silence audit** on the rendered cut and
prints any near-silent run `> 0.5s` with its position. Treat a non-zero RMS audit like a
non-zero gap audit: fix it. Fix = add the run to `CUT_KILL` (dropping the held silent word is
fine — it's inaudible anyway). **Gotcha:** the RMS audit prints **post-kill** positions but
`CUT_KILL` is read in the **pre-kill** timeline — when adding a 2nd/3rd range, add back the
seconds removed by earlier ranges that precede it (or re-derive all ranges in one no-kill pass).

## Whisper hunt (energy analysis)

The user gives a timestamp like "0:09". Find the exact dead/whisper window by RMS on the
**voice-only** cut (not the rendered video — music masks it):

```bash
ffmpeg -v error -ss 8.4 -t 2.0 -i IMG_<name>_cut.mp4 \
  -af astats=metadata=1:reset=1:length=0.1,ametadata=print:key=lavfi.astats.Overall.RMS_level \
  -f null - 2>&1
```

Speech sits around −10 to −25 dB; whisper/dead air drops to −35 dB and below. Cut the
low-energy span between the last audible word and the next word. Add it as a `CUT_KILL`
in **cut-timeline** seconds (stable as long as it precedes any removed segment).

`CUT_KILL` is applied by `apply_kills(edl, kills)`: it maps each cut-time range back to source
per interval and splits/trims, dropping any word that lands in the gap.

## Gaze audit (looking at camera)

A clip where the speaker looks away is not acceptable even if the audio is clean. Sample face
crops across each kept segment and inspect:

```python
# every ~0.35s, tight face crop, into a contact sheet
ffmpeg -ss T -i IMG_<name>.MOV -frames:v 1 -vf crop=1000:1000:580:850,scale=170:170 -y face.png
```

Build a labeled grid (PIL) and scan for eyes-off-camera / head-turned frames. Remove the
offending segment from `SEGS` or carve it out with a `CUT_KILL`. The two we caught in this
project were turn-away tails on "…amenaza teórica" and "…hacia China".

## Run

```bash
python3 edit/build_cut.py          # dry run — prints segments, total, mentions, long-tail flags
python3 edit/build_cut.py --cut    # encode IMG_<name>_cut.mp4
```

Joints get 12ms in/out audio fades. Always re-derive `cut_words.json` / `mentions.json` from
the same run so caption/sticker timings stay in sync.
