#!/usr/bin/env python3
"""Graphic design poster & editorial layout generator for the insta-design skill.

Styles:
  swiss      International Typographic Style (asymmetric grid, bold sans, hairline rules)
  japanese   Washi-paper minimalist gallery poster with vermilion hanko stamp seal
  bauhaus    Constructivist geometric accents (circle/bar blocks + clean typography)
  editorial  Kinfolk / Cereal museum mat with refined serif typography
  zine       Dark indie 35mm / brutalist street zine layout with monospace metadata
"""

from __future__ import annotations

import argparse
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps


def load_image(path: Path) -> Image.Image:
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


GOOGLE_FONT_FALLBACKS: dict[str, tuple[str, str, int | None]] = {
    "sans_bold": (
        "Inter-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
        700,
    ),
    "sans": (
        "Inter-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/inter/Inter%5Bopsz%2Cwght%5D.ttf",
        400,
    ),
    "serif_bold": (
        "EBGaramond-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/ebgaramond/EBGaramond%5Bwght%5D.ttf",
        700,
    ),
    "serif": (
        "EBGaramond-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/ebgaramond/EBGaramond%5Bwght%5D.ttf",
        400,
    ),
    "serif_italic": (
        "EBGaramond-Italic-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/ebgaramond/EBGaramond-Italic%5Bwght%5D.ttf",
        400,
    ),
    "mono": (
        "JetBrainsMono-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
        400,
    ),
    "mono_bold": (
        "JetBrainsMono-Variable.ttf",
        "https://github.com/google/fonts/raw/main/ofl/jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf",
        700,
    ),
}


def _download_google_font(kind: str) -> Path | None:
    entry = GOOGLE_FONT_FALLBACKS.get(kind)
    if not entry:
        return None
    filename, url, _ = entry
    cache_dir = Path.home() / ".cache" / "insta-design" / "fonts"
    cache_dir.mkdir(parents=True, exist_ok=True)
    target = cache_dir / filename
    if target.exists() and target.stat().st_size > 0:
        return target
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "insta-design/1.2"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = resp.read()
        target.write_bytes(data)
        return target
    except Exception:
        return None


def pick_font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    pools = {
        "sans_bold": [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/bahnschrift.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial Bold.ttf",
            "DejaVuSans-Bold.ttf",
        ],
        "sans": [
            "C:/Windows/Fonts/arial.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial.ttf",
            "DejaVuSans.ttf",
        ],
        "serif_bold": [
            "C:/Windows/Fonts/georgiab.ttf",
            "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
            "DejaVuSerif-Bold.ttf",
        ],
        "serif": [
            "C:/Windows/Fonts/georgia.ttf",
            "/System/Library/Fonts/Supplemental/Georgia.ttf",
            "DejaVuSerif.ttf",
        ],
        "serif_italic": [
            "C:/Windows/Fonts/georgiai.ttf",
            "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
            "DejaVuSerif-Italic.ttf",
        ],
        "mono": [
            "C:/Windows/Fonts/consola.ttf",
            "/System/Library/Fonts/Menlo.ttc",
            "DejaVuSansMono.ttf",
        ],
        "mono_bold": [
            "C:/Windows/Fonts/consolab.ttf",
            "/System/Library/Fonts/Menlo.ttc",
            "DejaVuSansMono-Bold.ttf",
        ],
    }
    for path in pools.get(kind, pools["sans"]):
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue

    # Fallback: fetch and cache Google Font (Inter, EB Garamond, JetBrains Mono)
    gfont_path = _download_google_font(kind)
    if gfont_path is not None:
        try:
            font = ImageFont.truetype(str(gfont_path), size)
            weight = GOOGLE_FONT_FALLBACKS[kind][2]
            if weight is not None and hasattr(font, "set_variation_by_axes"):
                try:
                    axes = font.get_variation_axes()
                    vals = [weight if a.get("name", b"") in (b"Weight", "Weight") else a.get("default", 0) for a in axes]
                    if vals:
                        font.set_variation_by_axes(vals)
                except Exception:
                    pass
            return font
        except OSError:
            pass

    return ImageFont.load_default()


def extract_accent(im: Image.Image) -> tuple[int, int, int]:
    """Extract a rich, non-muddy dominant accent color from the photo."""
    small = im.resize((64, 64), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32).reshape(-1, 3) / 255.0
    mx = arr.max(axis=1)
    mn = arr.min(axis=1)
    sat = np.where(mx > 1e-5, (mx - mn) / mx, 0.0)
    # Prefer saturated, mid-luminance pixels
    score = sat * (1.0 - np.abs(mx - 0.58))
    best_idx = int(np.argmax(score))
    if score[best_idx] < 0.12:
        return (217, 56, 41)  # Classic vermilion fallback
    rgb = (arr[best_idx] * 255.0).round().astype(int)
    return int(rgb[0]), int(rgb[1]), int(rgb[2])


def parse_hex_color(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Invalid hex color '{hex_str}'. Use #RRGGBB.")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def fit_cover(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    """Center-crop and resize image cleanly to fill target_w x target_h."""
    sw, sh = im.size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        new_w = round(sh * target_ratio)
        left = (sw - new_w) // 2
        box = (left, 0, left + new_w, sh)
    else:
        new_h = round(sw / target_ratio)
        top = (sh - new_h) // 2
        box = (0, top, sw, top + new_h)
    return im.crop(box).resize((target_w, target_h), Image.Resampling.LANCZOS)


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    tracking: int = 0,
    align: str = "left",
) -> None:
    if tracking == 0:
        if align == "right":
            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            draw.text((xy[0] - tw, xy[1]), text, font=font, fill=fill)
        elif align == "center":
            bbox = draw.textbbox((0, 0), text, font=font)
            tw = bbox[2] - bbox[0]
            draw.text((xy[0] - tw // 2, xy[1]), text, font=font, fill=fill)
        else:
            draw.text(xy, text, font=font, fill=fill)
        return

    widths = [draw.textlength(ch, font=font) for ch in text]
    total_w = sum(widths) + max(0, len(text) - 1) * tracking
    x, y = xy
    if align == "right":
        x -= total_w
    elif align == "center":
        x -= total_w / 2.0

    for ch, cw in zip(text, widths):
        draw.text((round(x), y), ch, font=font, fill=fill)
        x += cw + tracking


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, max_w: int) -> list[str]:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if draw.textlength(cand, font=font) <= max_w or not cur:
            cur = cand
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def add_subtle_grain(im: Image.Image, amount: float) -> Image.Image:
    if amount <= 0:
        return im
    rng = np.random.default_rng(42)
    arr = np.asarray(im, dtype=np.float32)
    noise = rng.normal(0.0, 5.5 * amount, size=(arr.shape[0], arr.shape[1], 1)).astype(np.float32)
    arr = np.clip(arr + noise, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(arr)


def render_swiss(
    photo: Image.Image,
    W: int,
    H: int,
    title: str,
    subtitle: str,
    tag: str,
    accent: tuple[int, int, int],
    dark: bool,
) -> Image.Image:
    bg = (18, 18, 20) if dark else (244, 241, 234)
    fg = (242, 240, 234) if dark else (20, 20, 22)
    muted = (165, 162, 156) if dark else (105, 102, 98)
    rule_c = (65, 65, 70) if dark else (205, 200, 192)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.065)

    # Top metadata bar
    f_meta = pick_font("mono", round(W * 0.020))
    draw_tracked_text(draw, (pad, pad), tag.upper(), f_meta, muted, tracking=2)
    draw_tracked_text(draw, (W - pad, pad), "SWISS GRID // 01", f_meta, muted, tracking=2, align="right")

    rule_y1 = pad + round(W * 0.038)
    draw.line([(pad, rule_y1), (W - pad, rule_y1)], fill=rule_c, width=2)

    # Bold Swiss headline
    f_title = pick_font("sans_bold", round(W * 0.070))
    title_lines = wrap_text(draw, title.upper(), f_title, W - 2 * pad - round(W * 0.09))
    ty = rule_y1 + round(W * 0.022)
    line_h = round(W * 0.076)
    for ln in title_lines[:2]:
        draw.text((pad, ty), ln, font=f_title, fill=fg)
        ty += line_h

    # Signature Swiss accent dot on right of headline
    dot_r = round(W * 0.026)
    dot_cx = W - pad - dot_r
    dot_cy = rule_y1 + round(W * 0.022) + dot_r + 4
    draw.ellipse([dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r], fill=accent)

    # Inset photo frame
    photo_top = ty + round(W * 0.020)
    footer_h = round(W * 0.095)
    photo_bottom = H - pad - footer_h
    pw = W - 2 * pad
    ph = max(200, photo_bottom - photo_top)
    fitted = fit_cover(photo, pw, ph)
    canvas.paste(fitted, (pad, photo_top))

    # Bottom hairline & asymmetric caption
    rule_y2 = photo_bottom + round(W * 0.022)
    draw.line([(pad, rule_y2), (W - pad, rule_y2)], fill=rule_c, width=2)

    f_sub = pick_font("sans", round(W * 0.024))
    sub_lines = wrap_text(draw, subtitle, f_sub, round(pw * 0.72))
    sy = rule_y2 + round(W * 0.018)
    for ln in sub_lines[:2]:
        draw.text((pad, sy), ln, font=f_sub, fill=fg)
        sy += round(W * 0.030)

    # Tiny accent bar on bottom-right
    bar_w = round(W * 0.07)
    bar_h = round(W * 0.012)
    draw.rectangle([W - pad - bar_w, rule_y2 + round(W * 0.022), W - pad, rule_y2 + round(W * 0.022) + bar_h], fill=accent)
    return canvas


def render_japanese(
    photo: Image.Image,
    W: int,
    H: int,
    title: str,
    subtitle: str,
    tag: str,
    accent: tuple[int, int, int],
    dark: bool,
    accent_explicit: bool = False,
) -> Image.Image:
    bg = (22, 22, 21) if dark else (246, 243, 235)
    fg = (238, 234, 226) if dark else (32, 30, 28)
    muted = (155, 150, 142) if dark else (120, 115, 108)
    hair = (60, 58, 54) if dark else (212, 206, 195)
    seal_c = accent if accent_explicit else (200, 62, 43)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    margin_x = round(W * 0.095)
    margin_top = round(H * 0.085)
    footer_space = round(H * 0.21)

    pw = W - 2 * margin_x
    ph = H - margin_top - footer_space
    fitted = fit_cover(photo, pw, ph)
    canvas.paste(fitted, (margin_x, margin_top))

    # Delicate gallery hairline around photo
    draw.rectangle([margin_x - 1, margin_top - 1, margin_x + pw, margin_top + ph], outline=hair, width=1)

    # Vermilion hanko-style square seal on bottom-right
    seal_s = round(W * 0.068)
    sx = W - margin_x - seal_s
    sy = margin_top + ph + round(H * 0.042)
    draw.rectangle([sx, sy, sx + seal_s, sy + seal_s], fill=seal_c)
    f_seal = pick_font("serif_bold", round(seal_s * 0.42))
    seal_txt = (tag.strip()[:2] or "01").upper()
    sb = draw.textbbox((0, 0), seal_txt, font=f_seal)
    stw, sth = sb[2] - sb[0], sb[3] - sb[1]
    draw.text((sx + (seal_s - stw) // 2, sy + (seal_s - sth) // 2 - 2), seal_txt, font=f_seal, fill=(250, 247, 240))

    # Refined quiet typography on bottom-left
    f_title = pick_font("serif", round(W * 0.044))
    f_sub = pick_font("serif_italic", round(W * 0.025))
    f_tag = pick_font("mono", round(W * 0.018))

    tx = margin_x
    ty = margin_top + ph + round(H * 0.036)
    draw.text((tx, ty), title, font=f_title, fill=fg)
    draw.text((tx, ty + round(W * 0.056)), subtitle, font=f_sub, fill=muted)
    draw_tracked_text(draw, (tx, ty + round(W * 0.098)), tag.upper(), f_tag, muted, tracking=3)
    return canvas


def render_bauhaus(
    photo: Image.Image,
    W: int,
    H: int,
    title: str,
    subtitle: str,
    tag: str,
    accent: tuple[int, int, int],
    dark: bool,
) -> Image.Image:
    bg = (20, 21, 24) if dark else (245, 240, 228)
    fg = (242, 238, 228) if dark else (22, 22, 24)
    ochre = (229, 169, 60)
    cobalt = (34, 78, 157)
    red = (217, 56, 41)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.065)

    # Top geometric Bauhaus header strip
    bar_h = round(W * 0.032)
    draw.rectangle([pad, pad, pad + round(W * 0.24), pad + bar_h], fill=cobalt)
    draw.rectangle([pad + round(W * 0.26), pad, pad + round(W * 0.36), pad + bar_h], fill=ochre)
    draw.ellipse([W - pad - bar_h, pad, W - pad, pad + bar_h], fill=red)

    # Bold geometric headline
    f_title = pick_font("sans_bold", round(W * 0.066))
    ty = pad + bar_h + round(W * 0.024)
    for ln in wrap_text(draw, title.upper(), f_title, W - 2 * pad)[:2]:
        draw.text((pad, ty), ln, font=f_title, fill=fg)
        ty += round(W * 0.072)

    # Photo area with geometric accent block behind bottom-left corner
    photo_top = ty + round(W * 0.018)
    footer_h = round(H * 0.11)
    pw = W - 2 * pad - round(W * 0.03)
    ph = max(200, H - pad - footer_h - photo_top)
    block_off = round(W * 0.025)
    draw.rectangle([pad, photo_top + block_off, pad + pw, photo_top + ph + block_off], fill=ochre)
    fitted = fit_cover(photo, pw, ph)
    canvas.paste(fitted, (pad + block_off, photo_top))

    # Footer
    fy = photo_top + ph + block_off + round(W * 0.025)
    f_sub = pick_font("sans", round(W * 0.024))
    f_tag = pick_font("mono_bold", round(W * 0.020))
    draw.text((pad, fy), subtitle, font=f_sub, fill=fg)
    draw_tracked_text(draw, (W - pad, fy + 2), tag.upper(), f_tag, accent, tracking=2, align="right")
    return canvas


def render_editorial(
    photo: Image.Image,
    W: int,
    H: int,
    title: str,
    subtitle: str,
    tag: str,
    accent: tuple[int, int, int],
    dark: bool,
) -> Image.Image:
    bg = (24, 24, 25) if dark else (250, 249, 246)
    fg = (242, 240, 236) if dark else (28, 28, 28)
    muted = (160, 158, 154) if dark else (125, 122, 118)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    mx = round(W * 0.10)
    mt = round(H * 0.085)
    bottom_area = round(H * 0.20)

    pw = W - 2 * mx
    ph = H - mt - bottom_area
    fitted = fit_cover(photo, pw, ph)
    canvas.paste(fitted, (mx, mt))

    # Centered refined magazine typography
    f_tag = pick_font("sans", round(W * 0.018))
    f_title = pick_font("serif", round(W * 0.044))
    f_sub = pick_font("serif_italic", round(W * 0.024))

    cy = mt + ph + round(H * 0.032)
    draw_tracked_text(draw, (W // 2, cy), tag.upper(), f_tag, muted, tracking=4, align="center")
    draw_tracked_text(draw, (W // 2, cy + round(W * 0.034)), title, f_title, fg, align="center")
    draw_tracked_text(draw, (W // 2, cy + round(W * 0.092)), subtitle, f_sub, muted, align="center")
    return canvas


def render_zine(
    photo: Image.Image,
    W: int,
    H: int,
    title: str,
    subtitle: str,
    tag: str,
    accent: tuple[int, int, int],
    dark: bool,
) -> Image.Image:
    bg = (14, 14, 16)
    fg = (244, 244, 242)
    muted = (165, 165, 170)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.055)

    # Top accent pill + mono frame stamp
    f_mono = pick_font("mono_bold", round(W * 0.021))
    pill_txt = f" {tag.upper()} "
    tb = draw.textbbox((0, 0), pill_txt, font=f_mono)
    pw_tag, ph_tag = tb[2] - tb[0], tb[3] - tb[1]
    draw.rectangle([pad, pad, pad + pw_tag + 14, pad + ph_tag + 12], fill=accent)
    draw.text((pad + 7, pad + 5), pill_txt, font=f_mono, fill=(15, 15, 15))
    draw_tracked_text(draw, (W - pad, pad + 5), "ISSUE // 35MM", f_mono, muted, tracking=2, align="right")

    # Main photo
    ptop = pad + ph_tag + round(W * 0.032)
    pbot = H - pad - round(H * 0.145)
    fitted = fit_cover(photo, W - 2 * pad, max(200, pbot - ptop))
    canvas.paste(fitted, (pad, ptop))

    # Bold street-zine headline + subtitle
    f_title = pick_font("sans_bold", round(W * 0.058))
    f_sub = pick_font("mono", round(W * 0.021))
    ty = pbot + round(W * 0.022)
    draw.text((pad, ty), title.upper(), font=f_title, fill=fg)
    draw.text((pad, ty + round(W * 0.068)), subtitle, font=f_sub, fill=muted)
    return canvas


RENDERERS = {
    "swiss": render_swiss,
    "japanese": render_japanese,
    "bauhaus": render_bauhaus,
    "editorial": render_editorial,
    "zine": render_zine,
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Create editorial & poster designs around a photo.")
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", required=True, help="Output JPG path.")
    parser.add_argument("--style", choices=sorted(RENDERERS.keys()), default="swiss", help="Design style.")
    parser.add_argument("--ratio", choices=("1:1", "4:5"), default="1:1", help="Instagram aspect ratio.")
    parser.add_argument("--theme", choices=("light", "dark"), default="light", help="Canvas theme.")
    parser.add_argument("--title", default="UNTITLED MOMENT", help="Main poster headline.")
    parser.add_argument("--subtitle", default="Captured on location — quiet light and geometry.", help="Subtitle text.")
    parser.add_argument("--tag", default="NO. 01", help="Short metadata/edition tag.")
    parser.add_argument("--accent", default="auto", help="Accent color (#RRGGBB) or 'auto'.")
    parser.add_argument("--grain", type=float, default=0.35, help="Subtle paper/film grain (0.0-1.0).")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)

        photo = load_image(src)
        W = 1080
        H = 1080 if args.ratio == "1:1" else 1350
        accent = extract_accent(photo) if args.accent == "auto" else parse_hex_color(args.accent)

        kwargs = {
            "photo": photo,
            "W": W,
            "H": H,
            "title": args.title,
            "subtitle": args.subtitle,
            "tag": args.tag,
            "accent": accent,
            "dark": (args.theme == "dark"),
        }
        if args.style == "japanese":
            kwargs["accent_explicit"] = (args.accent != "auto")
        result = RENDERERS[args.style](**kwargs)
        result = add_subtle_grain(result, max(0.0, min(1.0, args.grain)))
        result.save(out, "JPEG", quality=95, subsampling=0)
        print(f"DESIGN_PATH={out}")
        print(f"STYLE={args.style} RATIO={args.ratio} SIZE={W}x{H} ACCENT=#{accent[0]:02X}{accent[1]:02X}{accent[2]:02X}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
