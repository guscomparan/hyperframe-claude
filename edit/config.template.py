# Per-video edit config — fill from THIS video's transcript.
# See the tiktok-studio skill: references/cut-tuning.md + references/sticker-pipeline.md.

TITLE = "TÍTULO DEL VIDEO"   # glass title card text — LEAVE as a working default; confirmed LAST, never a gate (editable at render via --variables)
ACCENT = "#487d00"           # karaoke highlight block color (square block behind the active word)
FOLLOW_HANDLE = "@tuusuario"  # your @handle for the SÍGUEME / follow CTA scene — LEAVE default; confirmed LAST with the title, never a gate
# FOLLOW_AVATAR = "assets/stickers/gustavo-avatar.png"  # swap in your own avatar (regen from your photo)
FOLLOW_AVATAR_RIGHT = False   # True = avatar circle on the right side (handle+button stay centered)

# Music: a file under music/ (root-relative path). Default = the shared track.
# Drop more tracks into music/ and point MUSIC at one. Set MUSIC = "" for no music.
MUSIC = "music/background-music.mp3"
MUSIC_DB = -15               # music bed level in dB (-15 default; lower = quieter)

# Sticker spread guard (Hard Rule 9) — at most STICKER_MAX images, >= STICKER_MIN_GAP apart.
# The min-gap is WAIVED for enumerations (back-to-back stickers tighter than STICKER_ENUM_GAP =
# naming several companies/people/examples in a row). build_comp.py prints an audit; override here
# only if this video legitimately needs different thresholds.
# STICKER_MAX = 15
# STICKER_MIN_GAP = 5.0
# STICKER_ENUM_GAP = 2.0

# Silence removal — TIGHT defaults (no pause/silence should survive). Loosen only if choppy.
PRE_PAD = 0.04
POST_PAD = 0.06
MAX_GAP = 0.40               # cuts inter-phrase pauses; DON'T go lower (0.22/0.30 jump-cut mid-phrase)
MAX_WORD_TAIL = 0.60         # cap held final syllables / trailing murmur
# After build_cut.py, the silence audit MUST print "0 gap(s) > ...".

# (first_word_start, last_word_start) per kept block, in SOURCE seconds.
# Keep the LAST clean take of each line; DROP retakes/false starts AND spoken edit instructions
# ("Claude, elimínalo", "eso está mal, el bueno es este").
SEGS = [
    # (0.28, 13.66),
]

# (src_word_start, sticker_id) — FRESH per video. Cartoon images grounded in the REAL asset as
# a nano-banana-edit reference (logo/photo/flag) — never the plain logo, never blind generation.
MENTIONS = [
    # (3.11, "anthropic"),
]

# Screen-recording B-roll. Each entry replaces the FACE VIDEO (NOT the voice) for the span of
# spoken words [first_word_start, last_word_start] (SOURCE seconds, like SEGS) — used where
# Gustavo reads off his Mac instead of looking at the camera. Drop the clips in screen-inbox/
# (new.sh ingests them to videos/<name>/screens/raw/); build_cut tone-maps + MUTES each one and
# remaps the window to the cut timeline. Captions + stickers are auto-hidden during the window;
# the title and music keep playing. The clip is trimmed to the window length.
SCREENS = [
    # (42.10, 55.30, "claude-demo.mov"),
]

# "comenta la palabra X" end callout — a chip showing «X» in the title band (never over the face),
# synced to when it's spoken. AUTO-DETECTED from the transcript by default; set these only to
# override (e.g. detection missed, or you want a different word/time).
# CALLOUT_WORD = "CLAUDE"   # the word to show (auto-detected if unset)
# CALLOUT_AT   = 92.4       # cut-timeline seconds to show it (auto = when "comenta" is spoken)

# Caption text fixes for residual transcription mishears in KEPT blocks (matches audio):
CAPTION_FIXES = {
    # "queed": "Qwen", "kimi": "Kimi",
}

# Optional fine-tuning (leave empty unless needed):
OUT_OVERRIDES = {}   # {last_word_start: hard_src_out}  — trim a stubborn trailing tail
# [(cut_start, cut_end)] dead-air windows to cut — TAKE THESE FROM build_cut's RMS SILENCE AUDIT
# (it catches silence the word-gap audit can't: Scribe tags held "Eeees"/"¿Túuu" ~0.8s before the
# real onset). NB: CUT_KILL is in the PRE-kill timeline; the audit prints POST-kill positions, so
# when you add a 2nd/3rd range, add back the seconds removed by earlier ranges that precede it.
CUT_KILL = []
# {first_word_start: extra_lead_sec} — pull a segment's IN-point earlier into the preceding silence
# so a hard-onset name after a long pause (e.g. "xAI", "OpenAI") isn't clipped by the fade-in.
IN_EXTEND = {}
