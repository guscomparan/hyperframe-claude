#!/usr/bin/env python3
"""FINAL PRE-DELIVERY CHECKUP for videos/<name> — MANDATORY before you present the video or
suggest titles (SKILL.md Step 6). It INDEPENDENTLY double-checks two things, so a bug in the
builders can't slip through:

  (A) VOICE — every kept word is spoken correctly: no clipped voice, no dropped words, no
      surviving silence, and the captions match the audio. Re-derived here from the built
      artifacts + the raw source/cut AUDIO (not just trusting build_cut's own printout).
  (B) IMAGES — every sticker obeys the rules: present, freshly keyed (transparent bg + white
      die-cut border), correctly sized, and — via the contact sheet it writes — on-topic and in
      the right KIND for the moment (logo-mark / superhero-for-power / real-photo-for-person /
      cartoon-flag / concept-scene). The mechanical checks are automated; the semantic ones you
      confirm by EYE on videos/<name>/_checkup_stickers.png against the printed checklist.

Usage: python3 edit/checkup.py <name>
Exit code 0 = all HARD checks pass; non-zero = a hard check failed (do NOT present the video).
Run edit/build.sh <name> first so cut.mp4 + the *.json artifacts exist.
"""
import importlib.util, json, math, os, struct, subprocess, sys

if len(sys.argv) < 2 or sys.argv[1].startswith("-"):
    raise SystemExit("usage: checkup.py <name>")
NAME = sys.argv[1]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "videos", NAME)
SRC = os.path.join(BASE, "source.MOV")
CUT = os.path.join(BASE, "cut.mp4")
FFMPEG = os.environ.get("FFMPEG_TONEMAP") or os.path.expanduser("~/.local/bin/ffmpeg-tonemap")
if not os.path.exists(FFMPEG):
    FFMPEG = "ffmpeg"

def load(fn, d=None):
    p = os.path.join(BASE, fn)
    return json.load(open(p)) if os.path.exists(p) else d

spec = importlib.util.spec_from_file_location("cfg", os.path.join(BASE, "config.py"))
cfg = importlib.util.module_from_spec(spec); spec.loader.exec_module(cfg)
MAX_GAP = getattr(cfg, "MAX_GAP", 0.40)
MAX_WORD_TAIL = getattr(cfg, "MAX_WORD_TAIL", 0.60)
SEGS = cfg.SEGS
tr = load("transcript.json")
words = [w for w in (tr["words"] if isinstance(tr, dict) else tr)
         if w.get("type", "word") == "word" and "start" in w]
edl = load("edl.json", {"segments": []})["segments"]
cut_words = load("cut_words.json", [])
mentions = load("mentions.json", [])

HARD_FAILS, SOFT_FLAGS = [], []
def hard(ok, msg):
    print(("  ✓ " if ok else "  ✗ ") + msg)
    if not ok:
        HARD_FAILS.append(msg)
def soft(msg):
    print("  ⚠ " + msg); SOFT_FLAGS.append(msg)

def envelope(path, win_s=0.01, sr=16000):
    raw = subprocess.run([FFMPEG, "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr),
                          "-f", "f32le", "-"], capture_output=True).stdout
    s = struct.unpack("<%df" % (len(raw) // 4), raw)
    w = int(sr * win_s)
    return [math.sqrt(sum(v * v for v in s[i:i + w]) / w) for i in range(0, len(s) - w, w)], win_s

print(f"\n================  CHECKUP: {NAME}  ================")

# ---------------- (A) VOICE ----------------
print("\n[A] VOICE — every kept word spoken correctly")
if not edl:
    hard(False, "edl.json missing — run edit/build.sh first");
# 1) silence audit (from cut_words gaps)
gaps = [(cut_words[i + 1]["start"] - cut_words[i]["end"], cut_words[i]["text"], cut_words[i + 1]["text"])
        for i in range(len(cut_words) - 1)]
bad = [g for g in gaps if g[0] > MAX_GAP + 0.05]
hard(not bad, f"silence audit: {len(bad)} surviving pause(s) > {MAX_GAP + 0.05:.2f}s")
for g, a, b in sorted(bad, reverse=True)[:5]:
    print(f"      {g:.2f}s  …{a!r} | {b!r}…")

# 2) dropped-final-word audit (from SEGS + transcript)
def word_at(t):
    return min(words, key=lambda x: abs(x["start"] - t))
dropped = []
for first, last in SEGS:
    wo = word_at(last); j = words.index(wo)
    if j + 1 < len(words) and (words[j + 1]["start"] - wo["end"]) < MAX_GAP:
        dropped.append((wo["text"], words[j + 1]["text"], round(words[j + 1]["start"], 2)))
hard(not dropped, f"dropped-word audit: {len(dropped)} SEG end(s) truncating a continuing phrase")
for a, b, ns in dropped:
    print(f"      ends on {a!r} but {b!r}@{ns} follows — extend the SEG (or confirm retake seam)")

# 3) boundary-clip audit (voiced word-endings vs cut point, from the SOURCE audio)
senv, sw = envelope(SRC)
def emax(a, b):
    ka, kb = max(0, int(a / sw)), min(len(senv), int(b / sw))
    return max(senv[ka:kb]) if kb > ka else 0.0
clips = []
for tin, tout in [(s["src_in"], s["src_out"]) for s in edl]:
    c = [w for w in words if tin - 0.02 <= w["start"] < tout - 0.005]
    if not c:
        continue
    bw = c[-1]
    nx = min((w for w in words if w["start"] > bw["start"] + 0.001), key=lambda x: x["start"], default=None)
    hi = min(bw["end"] + 0.10, (nx["start"] - 0.02 if nx else bw["end"] + 0.10))
    pk = emax(bw["start"], hi) or 1e-9
    thr = max(0.16 * pk, 0.03)
    ve, k = bw["start"], int(bw["start"] / sw)
    while k * sw <= hi:
        if k < len(senv) and senv[k] > thr:
            ve = k * sw
        k += 1
    ms = int(max(0, ve - tout) * 1000)
    if ms >= 60:
        clips.append((round(bw["start"], 2), bw["text"], ms))
hard(not clips, f"boundary-clip audit: {len(clips)} word(s) clipped mid-voice")
if clips:
    print(f"      WORD_TAIL_FULL += {[c[0] for c in clips]}")
    for st, tx, ms in clips:
        print(f"      {tx!r}@{st} voiced ~{ms}ms past the cut")

# 4) RMS silence audit (dead air in the rendered cut)
if os.path.exists(CUT):
    cenv, cw_ = envelope(CUT, 0.05)
    TH, MINLEN = 0.02, int(0.5 / cw_)
    runs, i = [], 0
    while i < len(cenv):
        if cenv[i] < TH:
            j = i
            while j < len(cenv) and cenv[j] < TH:
                j += 1
            if j - i >= MINLEN:
                runs.append((round(i * cw_, 2), round(j * cw_, 2)))
            i = j
        else:
            i += 1
    hard(not runs, f"RMS silence audit: {len(runs)} dead-air run(s) > 0.5s in the cut")
    for a, b in runs[:5]:
        print(f"      {a}-{b}s")
else:
    soft("cut.mp4 missing — RMS silence audit skipped (run edit/build.sh)")

# 5) completeness — every word inside a kept segment window is actually in the captions
kept = set()
for s in edl:
    for w in words:
        if s["src_in"] <= w["start"] < s["src_out"] - 0.04:
            kept.add(id(w))
missing = [w["text"] for w in words if id(w) in kept and
           not any(abs(cwx["src_start"] - w["start"]) < 0.03 for cwx in cut_words)]
hard(not missing, f"completeness: {len(missing)} spoken word(s) missing from captions")
for t in missing[:8]:
    print(f"      missing caption for {t!r}")

# 6) caption-confidence — low-logprob kept words are likely mishears; eyeball vs the audio
low = [(round(w["start"], 2), w["text"], round(w["logprob"], 2)) for w in words
       if id(w) in kept and w.get("logprob", 0) < -0.85]
if low:
    soft(f"caption-confidence: {len(low)} low-confidence word(s) — verify text vs audio, add CAPTION_FIXES if wrong:")
    for st, tx, lp in low[:10]:
        print(f"      {tx!r}@{st} (logprob {lp})")

# ---------------- (B) IMAGES ----------------
print("\n[B] IMAGES — every sticker obeys the rules")
from PIL import Image, ImageDraw, ImageFont
sticker_ids, seen = [], set()
for m in mentions:
    if m["brand"] not in seen:
        seen.add(m["brand"]); sticker_ids.append(m["brand"])

def key_stats(p):
    im = Image.open(p).convert("RGBA"); w, h = im.size; px = im.load()
    corners = [px[0, 0][3], px[w - 1, 0][3], px[0, h - 1][3], px[w - 1, h - 1][3]]
    sx, sy = max(1, w // 40), max(1, h // 40)
    al = [px[x, y][3] for x in range(0, w, sx) for y in range(0, h, sy)]
    transp = sum(1 for a in al if a < 20) / len(al)
    opaque = sum(1 for a in al if a > 235) / len(al)
    return (w, h), max(corners), transp, opaque

shared = os.path.join(ROOT, "assets", "stickers")
shared_bytes = {}
if os.path.isdir(shared):
    for f in os.listdir(shared):
        fp = os.path.join(shared, f)
        if f.endswith(".png"):
            shared_bytes[f] = os.path.getsize(fp)

for sid in sticker_ids:
    p = os.path.join(BASE, "stickers", sid + ".png")
    if not os.path.exists(p):
        hard(False, f"sticker '{sid}': PNG missing in videos/{NAME}/stickers/")
        continue
    (w, h), ca, transp, opaque = key_stats(p)
    ok = ca < 30 and transp > 0.05 and opaque > 0.08 and 200 <= max(w, h) <= 1400
    hard(ok, f"sticker '{sid}': {w}x{h} keyed(corner_a={ca},transp={transp:.2f},opaque={opaque:.2f})")
    # freshness: a content sticker must live in the per-video folder, not be a shared asset copy
    if os.path.getsize(p) in shared_bytes.values():
        soft(f"sticker '{sid}': same size as a shared assets/stickers file — confirm it's FRESH, not recycled")

# contact sheet for the by-EYE semantic review (kind / on-topic / style)
rows = []
for m in mentions:
    p = os.path.join(BASE, "stickers", m["brand"] + ".png")
    if os.path.exists(p):
        rows.append((p, f"{m['time']:.1f}s {m['brand']}  «{m['word']}»"))
if rows:
    cols = 4; tw = 300
    ims = [Image.open(p).convert("RGBA") for p, _ in rows]
    th = tw; L = 24
    nrows = (len(rows) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, nrows * (th + L)), (24, 24, 28))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 17)
    except Exception:
        font = ImageFont.load_default()
    for i, ((p, lab), im) in enumerate(zip(rows, ims)):
        r, c = divmod(i, cols); x, y = c * tw, r * (th + L)
        bg = Image.new("RGB", (tw, th), (245, 245, 245))
        im2 = im.copy(); im2.thumbnail((tw - 16, th - 16))
        bg.paste(im2, ((tw - im2.width) // 2, (th - im2.height) // 2), im2)
        sheet.paste(bg, (x, y + L))
        d.text((x + 5, y + 3), lab, fill=(255, 255, 120), font=font)
    out = os.path.join(BASE, "_checkup_stickers.png")
    sheet.save(out)
    print(f"\n  → contact sheet: {out}")
    print("  EYEBALL each sticker against the rules (SKILL.md Hard Rule 9/10):")
    print("     • FRESH for THIS video + on-topic to its spoken word (not recycled/off-topic)")
    print("     • BRAND → faithful logo-MARK, no wordmark, NO tint (recolor); GENUINELY-white marks stay white")
    print("     • POWER / 'how good' / 'superpower' framing → a SUPERHERO-style cartoon character in that")
    print("       brand's identity (the claude-hero technique — same STYLE, not the same drawing)")
    print("     • real NAMED person → real photo in a ring (never a caricature)")
    print("     • country → cartoon waving flag; action/analogy → 1–3 char concept scene")
    print("     • never over the face; caption suppressed while it's up")

# ---------------- SUMMARY ----------------
print("\n================  RESULT  ================")
if HARD_FAILS:
    print(f"✗ CHECKUP FAILED — {len(HARD_FAILS)} hard issue(s). Fix before presenting:")
    for m in HARD_FAILS:
        print(f"   - {m}")
else:
    print("✓ VOICE + IMAGE hard checks PASS.")
if SOFT_FLAGS:
    print(f"⚠ {len(SOFT_FLAGS)} thing(s) to review by eye (see above) — resolve, then present.")
print("Remember: also EYEBALL _checkup_stickers.png before you say the video is ready.\n")
sys.exit(1 if HARD_FAILS else 0)
