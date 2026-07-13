#!/usr/bin/env python3
"""Reusable brand-logo helpers for the sticker pipeline — the fix for recurring WRONG-LOGO output.

Why this exists (three failure modes it removes, all reported by the user):
  1. WRONG/outdated reference marks (Coinbase 'C' app-tile, old Uber circle). -> official-ref
     fetchers below + `simple-icons returns a WORDMARK for some slugs` warning (coinbase, uber, ...).
  2. nano-banana MANGLES two logos crammed into ONE image (the old combined MAC_LINUX / OPENAI_GOOGLE
     prompts). -> generate EACH brand as its own single die-cut sticker, then `compose_pair()` two of
     them side-by-side for a "Kimi y GLM" / "Uber y Airbnb" enumeration beat.
  3. NO fidelity check on the generated mark. -> `verify_sheet()` writes real-ref | generated
     side-by-side so you EYEBALL each mark against the real logo and regenerate any that don't
     match BEFORE compositing/rendering. Abstract marks diffusion can't match (e.g. Zhipu's
     molecular cluster) fall back to `frame_logo()` (the real mark on a die-cut card).

Import from a per-video gen_stickers.py:
    sys.path.insert(0, ".../.claude/skills/tiktok-studio/scripts")
    from logo_kit import si_ref, wiki_ref, app_icon_ref, frame_logo, compose_pair, verify_sheet
"""
import io, json, os, subprocess, urllib.parse, urllib.request
from PIL import Image, ImageDraw

UA = "Mozilla/5.0"

# simple-icons ships a WORDMARK (text), not an icon, for these slugs — do NOT feed them to
# nano-banana (it will reproduce the text and mangle it). Use app_icon_ref()/wiki_ref() instead.
SIMPLE_ICON_IS_WORDMARK = {"coinbase", "uber", "airbnbb"}  # (airbnb slug IS the Belo — fine)


def _req(url, data=None, headers=None):
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    with urllib.request.urlopen(urllib.request.Request(url, data=data, headers=h), timeout=120) as r:
        return r.read()


# ---------------- reference fetchers (download locally; Kie can't pull these hosts) -------------
def si_ref(slug, color, out_dir):
    """simple-icons brandmark -> white-bg PNG recolored to the brand color. WARNS if the slug is a
    known wordmark (see SIMPLE_ICON_IS_WORDMARK) — those need app_icon_ref/wiki_ref + a verify."""
    if slug in SIMPLE_ICON_IS_WORDMARK:
        print(f"    ⚠ simple-icons '{slug}' is a WORDMARK, not an icon — use app_icon_ref/wiki_ref instead")
    svg = os.path.join(out_dir, f"{slug}.svg"); png = os.path.join(out_dir, f"{slug}_ref.png")
    if not os.path.exists(png):
        data = _req(f"https://cdn.jsdelivr.net/npm/simple-icons@latest/icons/{slug}.svg").decode()
        data = data.replace("<path", f'<rect width="24" height="24" fill="white"/><path fill="{color}"', 1)
        open(svg, "w").write(data)
        env = dict(os.environ)
        env["DYLD_FALLBACK_LIBRARY_PATH"] = "/opt/homebrew/lib:/opt/homebrew/opt/cairo/lib"
        subprocess.run(["cairosvg", svg, "-o", png, "-W", "768", "-H", "768", "-b", "white"],
                       check=True, env=env)
    return png


def wiki_ref(filename, name, out_dir, width=800, crop=None):
    """Wikimedia File: -> flattened white-bg PNG. `crop`=(l,t,r,b) trims a wordmark off a
    mark+wordmark logo (the emblem is usually the leftmost square)."""
    png = os.path.join(out_dir, f"{name}_ref.png")
    if not os.path.exists(png):
        api = ("https://commons.wikimedia.org/w/api.php?action=query&titles=File:"
               + urllib.parse.quote(filename) + f"&prop=imageinfo&iiprop=url&iiurlwidth={width}&format=json")
        thumb = list(json.loads(_req(api))["query"]["pages"].values())[0]["imageinfo"][0]["thumburl"]
        im = Image.open(io.BytesIO(_req(thumb))).convert("RGBA")
        if crop:
            im = im.crop(crop)
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        Image.alpha_composite(bg, im).convert("RGB").save(png)
    return png


def app_icon_ref(url, name, out_dir):
    """Download an app-icon/brandmark PNG straight from a URL (e.g. a favicon). Flattens onto white.
    Use for brands whose only clean mark is their app tile and simple-icons gives the wordmark."""
    png = os.path.join(out_dir, f"{name}_ref.png")
    raw = _req(url)
    im = Image.open(io.BytesIO(raw)).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    Image.alpha_composite(bg, im).convert("RGB").save(png)
    return png


# ---------------- pixel-faithful fallbacks (no diffusion) ----------------------------------------
def frame_logo(src_png, out_png, pad=80, white_to_alpha=True):
    """Composite the REAL logo onto a white rounded die-cut card (trim margin, center, thin dark
    outline). For pure WORDMARKS (Uber) and abstract marks diffusion can't match (Zhipu cluster)."""
    im = Image.open(src_png).convert("RGBA")
    if white_to_alpha:
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if r > 238 and g > 238 and b > 238:
                    px[x, y] = (r, g, b, 0)
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    w, h = im.size
    cw, ch = w + pad * 2, h + pad * 2
    card = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    ImageDraw.Draw(card).rounded_rectangle([6, 6, cw - 6, ch - 6], radius=46,
                                           fill=(255, 255, 255, 255), outline=(20, 20, 20, 255), width=8)
    card.alpha_composite(im, (pad, pad))
    card.save(out_png)
    return card.size


def compose_pair(left_png, right_png, out_png, gap=-40, target_h=620, max_dim=1300):
    """Place two already-keyed single stickers side-by-side on one transparent canvas. Longest side
    capped at max_dim (checkup rejects stickers whose max(w,h) > 1400; wide wordmark pairs need this)."""
    def fit(p):
        im = Image.open(p).convert("RGBA")
        s = target_h / im.height
        return im.resize((max(1, int(im.width * s)), target_h), Image.LANCZOS)
    a, b = fit(left_png), fit(right_png)
    W = a.width + b.width + gap; H = max(a.height, b.height)
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(a, (0, (H - a.height) // 2))
    canvas.alpha_composite(b, (a.width + gap, (H - b.height) // 2))
    canvas = canvas.crop(canvas.getbbox())
    if max(canvas.size) > max_dim:
        s = max_dim / max(canvas.size)
        canvas = canvas.resize((int(canvas.width * s), int(canvas.height * s)), Image.LANCZOS)
    canvas.save(out_png)
    return canvas.size


# ---------------- the MANDATORY fidelity gate ----------------------------------------------------
def verify_sheet(pairs, out_png, thumb=300):
    """pairs = [(real_ref_png, generated_png, label), ...]. Writes a real|generated grid you MUST
    eyeball: if a generated mark isn't unmistakably the SAME logo (shape/color/identity), reject it
    — regenerate with a stricter prompt, or frame_logo() the real mark. Returns out_png."""
    rows = []
    for real, gen, label in pairs:
        def load(p):
            im = Image.open(p).convert("RGBA")
            bg = Image.new("RGBA", im.size, (235, 235, 235, 255))
            im = Image.alpha_composite(bg, im).convert("RGB"); im.thumbnail((thumb, thumb)); return im
        r, g = load(real), load(gen)
        row = Image.new("RGB", (thumb * 2 + 40, thumb + 34), (255, 255, 255))
        d = ImageDraw.Draw(row)
        row.paste(r, (10, 28)); row.paste(g, (thumb + 30, 28))
        d.text((10, 8), f"REAL: {label}", fill=(0, 0, 0)); d.text((thumb + 30, 8), "GENERATED", fill=(180, 0, 0))
        rows.append(row)
    W = max(x.width for x in rows); H = sum(x.height for x in rows)
    sheet = Image.new("RGB", (W, H), (255, 255, 255)); y = 0
    for x in rows:
        sheet.paste(x, (0, y)); y += x.height
    sheet.save(out_png)
    return out_png
