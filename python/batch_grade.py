#!/usr/bin/env python3
"""
BatchGrade — batch photo editor (companion to the BatchGrade Studio web app)

Usage examples:
  python batch_grade.py in out --preset-file pack.json --preset wedding-airy
  python batch_grade.py input_folder output_folder --preset cinematic
  python batch_grade.py in out --preset goldenhour --width 1920 --quality 85 --watermark "© Your Name 2026"
  python batch_grade.py in out --preset bw --sharpen 40 --brightness 10 --contrast 15

Requires: pip install pillow numpy
"""

import argparse, sys, time
from pathlib import Path

try:
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
except ImportError:
    sys.exit("Missing packages. Run:  pip install pillow numpy")

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tiff", ".tif"}

# ---------------- Presets (operate on float RGB array 0-255) ----------------

def _luma(a):
    return a[..., 0]*0.299 + a[..., 1]*0.587 + a[..., 2]*0.114

def _film_curve(a, mix):
    t = a/255.0
    s = t*t*(3-2*t)
    return 255*(s*mix + t*(1-mix))

def _sat(a, f):
    l = _luma(a)[..., None]
    return l + (a-l)*f

def p_hncs(a):  # Hasselblad Natural: film curve + rich-not-oversaturated
    a = _film_curve(a, 0.35)
    a = _sat(a, 1.08)
    a[..., 0] += 2; a[..., 2] -= 1
    return a

def p_hbportrait(a):  # skin-tone priority: soft curve, warm, gentle reds
    a = _film_curve(a, 0.22)
    l = _luma(a)[..., None]
    a[..., 0] = l[..., 0] + (a[..., 0]-l[..., 0])*0.96 + 5
    a[..., 1] = l[..., 0] + (a[..., 1]-l[..., 0])*1.00 + 1
    a[..., 2] = l[..., 0] + (a[..., 2]-l[..., 0])*1.02 - 3
    return a

def p_hbfilm(a):  # medium-format film: S-curve, lifted blacks, soft highlights
    a = _film_curve(a, 0.5)*0.94 + 12
    return _sat(a, 1.04)

def p_hncshdr(a):  # X2D-style: lifted shadows, protected highlights, rich tone
    l = _luma(a)/255.0
    adj = np.maximum(0, 0.55-l)*46 - np.maximum(0, l-0.72)*38
    a += adj[..., None]
    return _sat(a, 1.16)

def p_iphone17(a):  # Smart HDR look: bright shadows, vivid, cool-neutral
    l = _luma(a)/255.0
    a += (np.maximum(0, 0.5-l)*52)[..., None]
    a[..., 0] += 3; a[..., 1] += 3; a[..., 2] += 6
    a = _sat(a, 1.14)
    return 128 + (a-128)*1.05

def p_cinematic(a):
    l = _luma(a)[..., None] / 255.0
    sh = 1 - l
    a[..., 0] = 128 + (a[..., 0]-128)*1.12 + (l[..., 0]*14 - sh[..., 0]*6)
    a[..., 1] = 128 + (a[..., 1]-128)*1.08 + 2
    a[..., 2] = 128 + (a[..., 2]-128)*1.10 + (sh[..., 0]*16 - l[..., 0]*10)
    return a

def p_goldenhour(a):
    a[..., 0] = a[..., 0]*1.10 + 8
    a[..., 1] = a[..., 1]*1.03 + 3
    a[..., 2] = a[..., 2]*0.88
    return a

def p_coolfilm(a):
    m = a.mean(axis=-1, keepdims=True)
    a[..., 0] = a[..., 0]*0.94 + m[..., 0]*0.05
    a[..., 1] = a[..., 1]*1.00 + m[..., 0]*0.03
    a[..., 2] = a[..., 2]*1.08 + 4
    return a

def p_bw(a):
    l = 128 + (_luma(a)-128)*1.15
    return np.repeat(l[..., None], 3, axis=-1)

def p_noir(a):
    l = 128 + (_luma(a)-128)*1.35 - 6
    return np.repeat(l[..., None], 3, axis=-1)

def p_vintage(a):
    m = a.mean(axis=-1, keepdims=True)[..., 0]
    r = a[..., 0]*0.78 + m*0.20 + 16
    g = a[..., 1]*0.80 + m*0.18 + 12
    b = a[..., 2]*0.78 + m*0.18 + 8
    a[..., 0] = 18 + (r*0.96 + 18) * 0.90
    a[..., 1] = 18 + (g*0.94 + 14) * 0.90
    a[..., 2] = 18 + (b*0.92 + 10) * 0.90
    return a

def p_vivid(a):
    m = a.mean(axis=-1, keepdims=True)
    a = 128 + ((a - m)*1.45 + m - 128)*1.10
    return a

def p_matte(a):
    m = a.mean(axis=-1, keepdims=True)
    a = (a*0.88 + m*0.10)*0.86 + 26
    a[..., 2] += 2
    return a

def p_emerald(a):
    a[..., 0] *= 0.92
    a[..., 1] = a[..., 1]*1.06 + 4
    a[..., 2] *= 0.96
    return a

PRESETS = {
    "original": None,
    "hncs": p_hncs, "hbportrait": p_hbportrait, "hbfilm": p_hbfilm,
    "hncshdr": p_hncshdr, "iphone17": p_iphone17,
    "cinematic": p_cinematic, "goldenhour": p_goldenhour,
    "coolfilm": p_coolfilm, "bw": p_bw, "noir": p_noir, "vintage": p_vintage,
    "vivid": p_vivid, "matte": p_matte, "emerald": p_emerald,
}


# ---------------- Preset packs (declarative JSON, no code) ----------------
SPEC_RANGES = {"curve": (0, 1), "shadows": (-60, 60), "highlights": (-60, 60),
               "saturation": (0, 2), "contrast": (0.5, 1.6), "fade": (0, 60)}
SPEC_VEC = {"gain": (0.7, 1.3, 1.0), "offset": (-40, 40, 0.0),
            "shadowTint": (-40, 40, 0.0), "highlightTint": (-40, 40, 0.0)}

def clean_spec(sp):
    if not isinstance(sp, dict):
        raise ValueError("preset has no spec")
    out = {"bw": sp.get("bw") is True, "curve": 0.0, "shadows": 0.0, "highlights": 0.0,
           "saturation": 1.0, "contrast": 1.0, "fade": 0.0}
    for k, (lo, hi) in SPEC_RANGES.items():
        if k in sp:
            v = float(sp[k])
            if not (lo <= v <= hi):
                raise ValueError(f"{k} must be between {lo} and {hi}")
            out[k] = v
    for k, (lo, hi, d) in SPEC_VEC.items():
        out[k] = [d, d, d]
        if k in sp:
            v = sp[k]
            if not (isinstance(v, list) and len(v) == 3):
                raise ValueError(f"{k} must be [r, g, b]")
            v = [float(x) for x in v]
            if any(not (lo <= x <= hi) for x in v):
                raise ValueError(f"{k} values must be between {lo} and {hi}")
            out[k] = v
    return out

def spec_fn(s):
    def fn(a):
        a = a.copy()
        if s["bw"]:
            y = _luma(a)
            a[..., 0] = a[..., 1] = a[..., 2] = y
        if s["curve"]:
            a = _film_curve(np.clip(a, 0, 255), s["curve"])
        l = _luma(a) / 255.0
        t = np.maximum(0, 0.5 - l) * s["shadows"] - np.maximum(0, l - 0.7) * s["highlights"]
        a += t[..., None]
        a = a * np.array(s["gain"]) + np.array(s["offset"])
        m = _luma(a)[..., None]
        a = m + (a - m) * s["saturation"]
        a = 128 + (a - 128) * s["contrast"]
        l = np.clip(_luma(a) / 255.0, 0, 1)[..., None]
        a = a + np.array(s["shadowTint"]) * (1 - l) + np.array(s["highlightTint"]) * l
        if s["fade"]:
            f = s["fade"]
            a = f + np.clip(a, 0, 255) * (255 - f) / 255
        return a
    return fn

def load_pack(path):
    import json
    p = json.loads(Path(path).read_text(encoding="utf-8"))
    if not (isinstance(p, dict) and p.get("format") == "batchgrade-presets"
            and p.get("version") == 1 and isinstance(p.get("presets"), list)):
        raise ValueError("Not a BatchGrade preset pack")
    out = {}
    import re
    for i, x in enumerate(p["presets"][:200]):
        pid, name = str(x.get("id", "")), str(x.get("name", ""))
        if not re.fullmatch(r"[a-z0-9-]{1,40}", pid) or not name:
            raise ValueError(f"Preset {i+1} needs an id (a-z, 0-9, -) and a name")
        out[pid] = spec_fn(clean_spec(x.get("spec")))
    return out

# ---------------- Pipeline ----------------

def auto_levels(a):
    """One-tap fix: percentile stretch + gentle saturation boost."""
    l = _luma(a)
    lo, hi = np.percentile(l, 1), np.percentile(l, 99)
    if hi - lo > 30:
        a = (a - lo) * (255.0/(hi - lo))
        a = _sat(a, 1.08)
    return a

def apply_adjustments(a, args):
    if args.highlights or args.shadows:
        l = _luma(a)/255.0
        adj = (args.highlights/100.0*60)*np.maximum(0, (l-0.55)/0.45) \
            + (args.shadows/100.0*60)*np.maximum(0, (0.5-l)/0.5)
        a += adj[..., None]
    if args.warmth:
        a[..., 0] += args.warmth*0.6
        a[..., 2] -= args.warmth*0.6
    if args.brightness:
        a += args.brightness
    if args.contrast:
        c = 1 + args.contrast/100.0
        a = 128 + (a-128)*c
    if args.saturation:
        a = _sat(a, 1 + args.saturation/100.0)
    if args.grain:
        a += np.random.uniform(-args.grain*0.5, args.grain*0.5, a.shape[:2])[..., None]
    return a

def skin_smooth(img, amt):
    """Blend a blurred copy into skin-tone pixels only (eyes/edges stay sharp)."""
    a = np.asarray(img, dtype=np.float64)
    blur = np.asarray(img.filter(ImageFilter.GaussianBlur(radius=max(2, img.width//350))), dtype=np.float64)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    mx, mn = a.max(axis=-1), a.min(axis=-1)
    mask = (r > 95) & (g > 40) & (b > 20) & ((mx-mn) > 15) & (np.abs(r-g) > 15) & (r > g) & (r > b)
    k = (amt/100.0)*0.85
    a[mask] = a[mask] + (blur[mask] - a[mask])*k
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def add_watermark(img, args):
    if not args.watermark:
        return img
    draw = ImageDraw.Draw(img, "RGBA")
    w, h = img.size
    fs = max(14, int(w * args.wm_size/100))
    font = None
    for name in ("arial.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(name, fs)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), args.watermark, font=font)
    tw, th = bbox[2]-bbox[0], bbox[3]-bbox[1]
    pad = int(fs*0.8)
    pos = {
        "tl": (pad, pad), "tr": (w-tw-pad, pad), "c": ((w-tw)//2, (h-th)//2),
        "bl": (pad, h-th-pad-int(fs*0.3)), "br": (w-tw-pad, h-th-pad-int(fs*0.3)),
    }[args.wm_pos]
    alpha = int(255*args.wm_opacity/100)
    sh = max(1, fs//16)
    draw.text((pos[0]+sh, pos[1]+sh), args.watermark, font=font, fill=(0, 0, 0, int(alpha*0.6)))
    draw.text(pos, args.watermark, font=font, fill=(255, 255, 255, alpha))
    return img

def process_one(path, out_dir, args):
    img = Image.open(path)
    img = ImageOps.exif_transpose(img).convert("RGB")

    if args.width and img.width > args.width:
        nh = round(img.height * args.width / img.width)
        img = img.resize((args.width, nh), Image.LANCZOS)

    a = np.asarray(img, dtype=np.float64)
    if args.auto:
        a = auto_levels(a)
    fn = args.preset_fns[args.preset]
    if fn is not None:
        a = fn(a)
    a = apply_adjustments(a, args)
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

    if args.skin_smooth:
        img = skin_smooth(img, args.skin_smooth)

    if args.sharpen:
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=int(args.sharpen*1.5), threshold=2))

    img = add_watermark(img, args)

    fmt = args.format.upper()
    if fmt == "JPG":
        fmt = "JPEG"
    out = out_dir / (path.stem + "_edited." + args.format.lower())
    save_kw = {"quality": args.quality, "optimize": True} if fmt in ("JPEG", "WEBP") else {}
    img.save(out, fmt, **save_kw)
    return out

# ---------------- CLI ----------------

def main():
    ap = argparse.ArgumentParser(description="Batch photo editor — grade, resize, watermark, export.")
    ap.add_argument("input", nargs="?", help="Input folder (or single image)")
    ap.add_argument("output", nargs="?", help="Output folder")
    ap.add_argument("--preset", default="original", help="Preset id (built-in, or from --preset-file)")
    ap.add_argument("--preset-file", default="", help="Load extra presets from a BatchGrade preset pack (.json)")
    ap.add_argument("--list-presets", action="store_true", help="List available presets and exit")
    ap.add_argument("--auto", action="store_true", help="Auto-enhance (one-tap fix) before grading")
    ap.add_argument("--brightness", type=int, default=0, help="-60..60")
    ap.add_argument("--contrast", type=int, default=0, help="-50..50")
    ap.add_argument("--highlights", type=int, default=0, help="-100..100 (negative recovers blown highlights)")
    ap.add_argument("--shadows", type=int, default=0, help="-100..100 (positive lifts dark areas)")
    ap.add_argument("--saturation", type=int, default=0, help="-100..100")
    ap.add_argument("--warmth", type=int, default=0, help="-40..40")
    ap.add_argument("--sharpen", type=int, default=0, help="0..100")
    ap.add_argument("--skin-smooth", type=int, default=0, help="0..100 portrait skin smoothing")
    ap.add_argument("--grain", type=int, default=0, help="0..60 film grain")
    ap.add_argument("--width", type=int, default=0, help="Max width in px (0 = keep original)")
    ap.add_argument("--quality", type=int, default=88, help="JPEG/WebP quality 40..100")
    ap.add_argument("--format", default="jpg", choices=["jpg", "png", "webp"])
    ap.add_argument("--watermark", default="", help='Watermark text, e.g. "© Your Name 2026"')
    ap.add_argument("--wm-pos", default="br", choices=["tl", "tr", "c", "bl", "br"])
    ap.add_argument("--wm-size", type=float, default=3.0, help="Text size as %% of image width")
    ap.add_argument("--wm-opacity", type=int, default=60, help="10..100")
    args = ap.parse_args()

    fns = dict(PRESETS)
    if args.preset_file:
        try:
            fns.update(load_pack(args.preset_file))
        except Exception as e:
            sys.exit(f"Could not load preset pack: {e}")
    if args.list_presets:
        print("\n".join(sorted(fns)))
        return
    if args.preset not in fns:
        sys.exit(f"Unknown preset '{args.preset}'. Use --list-presets to see options.")
    args.preset_fns = fns
    if not (args.input and args.output):
        ap.error("input and output folders are required")

    src = Path(args.input)
    out_dir = Path(args.output)
    out_dir.mkdir(parents=True, exist_ok=True)

    if src.is_file():
        paths = [src]
    else:
        paths = sorted(p for p in src.iterdir() if p.suffix.lower() in EXTS)
    if not paths:
        sys.exit(f"No images found in {src}")

    print(f"BatchGrade — {len(paths)} photo(s) | preset={args.preset} | width={args.width or 'original'} | q={args.quality}")
    t0 = time.time()
    for i, p in enumerate(paths, 1):
        try:
            out = process_one(p, out_dir, args)
            print(f"  [{i}/{len(paths)}] {p.name}  ->  {out.name}")
        except Exception as e:
            print(f"  [{i}/{len(paths)}] {p.name}  FAILED: {e}")
    print(f"Done in {time.time()-t0:.1f}s -> {out_dir.resolve()}")

if __name__ == "__main__":
    main()
