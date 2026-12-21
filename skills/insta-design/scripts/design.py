#!/usr/bin/env python3
"""Graphic design poster & editorial layout generator for the insta-design skill.

See --help for available styles and options.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

# Known filenames for locally installed or pre-cached fonts. No network I/O.
NAMED_FONTS = {
    "inter": ("Inter-Variable.ttf", "Inter.ttf"),
    "bebas": ("BebasNeue-Regular.ttf",),
    "bebas neue": ("BebasNeue-Regular.ttf",),
    "space grotesk": ("SpaceGrotesk-Variable.ttf", "SpaceGrotesk.ttf"),
    "playfair": ("PlayfairDisplay-Variable.ttf", "PlayfairDisplay-Regular.ttf"),
    "playfair display": ("PlayfairDisplay-Variable.ttf", "PlayfairDisplay-Regular.ttf"),
    "syne": ("Syne-Variable.ttf", "Syne-Regular.ttf"),
    "eb garamond": ("EBGaramond-Variable.ttf", "EBGaramond-Regular.ttf"),
    "jetbrains mono": ("JetBrainsMono-Variable.ttf", "JetBrainsMono-Regular.ttf"),
}
WARNED_FONTS: set[str] = set()


def load_image(path: Path) -> Image.Image:
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def _apply_weight_axis(font: ImageFont.FreeTypeFont, weight: int | None) -> None:
    if weight is None or not hasattr(font, "set_variation_by_axes"):
        return
    try:
        axes = font.get_variation_axes()
        vals = [
            weight if a.get("name", b"") in (b"Weight", "Weight") else a.get("default", 0)
            for a in axes
        ]
        if vals:
            font.set_variation_by_axes(vals)
    except Exception:
        pass


def pick_named_font(name_or_path: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont | None:
    filenames = NAMED_FONTS.get(name_or_path.strip().lower(), ())
    try:
        cache = Path.home() / ".cache" / "insta-design" / "fonts"
    except RuntimeError:
        cache = None
    candidates = [name_or_path]
    for filename in filenames:
        candidates.append(filename)
        if cache is not None:
            candidates.append(str(cache / filename))
    for candidate in candidates:
        try:
            font = ImageFont.truetype(candidate, size)
            if filenames:
                _apply_weight_axis(font, 700 if bold else None)
            return font
        except OSError:
            continue
    return None


def pick_font(
    kind: str,
    size: int,
    override: str = "",
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if override:
        custom = pick_named_font(override, size, bold=("bold" in kind or kind == "display"))
        if custom is not None:
            return custom
        if override not in WARNED_FONTS:
            print(f"WARNING: Font '{override}' unavailable locally; using a fallback.", file=sys.stderr)
            WARNED_FONTS.add(override)

    pools = {
        "display": [
            "BebasNeue-Regular.ttf",
            "C:/Windows/Fonts/impact.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
            "DejaVuSans-Bold.ttf",
        ],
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

    if kind == "display":
        cached = pick_named_font("Bebas Neue", size)
        if cached is not None:
            return cached
    return ImageFont.load_default(size=size)


def extract_accent(im: Image.Image, mode: str = "auto") -> tuple[int, int, int]:
    """Extract an accent color from the photo according to mode (auto|vibrant|muted|monochrome)."""
    if mode == "monochrome":
        return (220, 220, 218)

    small = im.resize((64, 64), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32).reshape(-1, 3) / 255.0
    mx = arr.max(axis=1)
    mn = arr.min(axis=1)
    sat = np.divide(mx - mn, mx, out=np.zeros_like(mx), where=mx > 1e-5)

    if mode == "vibrant":
        score = (sat ** 1.6) * (1.0 - np.abs(mx - 0.62))
    elif mode == "muted":
        score = sat * (1.0 - sat) * (1.0 - np.abs(mx - 0.52))
    else:
        score = sat * (1.0 - np.abs(mx - 0.58))

    best_idx = int(np.argmax(score))
    if score[best_idx] < 0.05:
        return (217, 56, 41)
    rgb = (arr[best_idx] * 255.0).round().astype(int)
    return int(rgb[0]), int(rgb[1]), int(rgb[2])


def parse_hex_color(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Invalid hex color '{hex_str}'. Use #RRGGBB.")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def parse_subject(spec: str) -> tuple[float, float, float, float] | None:
    if not spec.strip():
        return None
    message = "--subject expects normalized x,y,w,h in 0..1 inside the image; did you pass pixels?"
    try:
        x, y, w, h = (float(part) for part in spec.split(","))
    except ValueError:
        raise ValueError(message) from None
    if (not all(math.isfinite(v) for v in (x, y, w, h))
            or not (0 <= x < 1 and 0 <= y < 1 and 0 < w <= 1 and 0 < h <= 1)
            or x + w > 1.0 + 1e-9 or y + h > 1.0 + 1e-9):
        raise ValueError(message)
    return x, y, w, h


def cover_box(size: tuple[int, int], target_w: int, target_h: int) -> tuple[int, int, int, int]:
    sw, sh = size
    target_ratio = target_w / target_h
    src_ratio = sw / sh
    if src_ratio > target_ratio:
        new_w = max(1, round(sh * target_ratio))
        left = (sw - new_w) // 2
        box = (left, 0, left + new_w, sh)
    else:
        new_h = max(1, round(sw / target_ratio))
        top = (sh - new_h) // 2
        box = (0, top, sw, top + new_h)
    return box


def fit_cover(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    return im.crop(cover_box(im.size, target_w, target_h)).resize((target_w, target_h), Image.Resampling.LANCZOS)


def remap_subject(subject_box, source_size, frame):
    if subject_box is None:
        return None
    x, y, w, h = subject_box
    sw, sh = source_size
    left, top, right, bottom = frame
    x0, y0 = max(left, x * sw), max(top, y * sh)
    x1, y1 = min(right, (x + w) * sw), min(bottom, (y + h) * sh)
    if x1 <= x0 or y1 <= y0:
        print("WARNING: The subject box is outside the poster's center crop.", file=sys.stderr)
        return None
    fw, fh = right - left, bottom - top
    return (x0 - left) / fw, (y0 - top) / fh, (x1 - x0) / fw, (y1 - y0) / fh


def fit_font(draw, text, font, max_w, *, tracking=0, min_size=12):
    """Shrink text to its allotted width, or fail without clipping user copy."""
    lines = text.splitlines() or [""]
    if len(lines) > 1:
        raise ValueError("Use single-line text in each poster field.")
    for size in range(font.size, min(min_size, font.size) - 1, -2):
        candidate = font if size == font.size else font.font_variant(size=size)
        if tracking:
            width = sum(draw.textlength(ch, font=candidate) for ch in text) + max(0, len(text) - 1) * tracking
        else:
            bbox = draw.textbbox((0, 0), text, font=candidate)
            width = bbox[2] - bbox[0]
        if width <= max_w:
            return candidate
    raise ValueError("Poster copy is too long for this layout; shorten the text or choose another style.")


def draw_tracked_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    tracking: int = 0,
    align: str = "left",
    max_w: int | None = None,
) -> None:
    if max_w is not None:
        font = fit_font(draw, text, font, max_w, tracking=tracking)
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


def fit_lines(draw, text, font, max_w, max_lines, *, min_size=12):
    for size in range(font.size, min(min_size, font.size) - 1, -2):
        candidate = font if size == font.size else font.font_variant(size=size)
        lines = wrap_text(draw, text, candidate, max_w)
        if len(lines) <= max_lines and all(draw.textlength(line, font=candidate) <= max_w for line in lines):
            return lines, candidate
    raise ValueError("Poster copy is too long for this layout; shorten the text or choose another style.")


def add_subtle_grain(im: Image.Image, amount: float) -> Image.Image:
    if amount <= 0:
        return im
    rng = np.random.default_rng(42)
    arr = np.asarray(im, dtype=np.float32)
    noise = rng.normal(0.0, 5.5 * amount, size=(arr.shape[0], arr.shape[1], 1)).astype(np.float32)
    arr = np.clip(arr + noise, 0.0, 255.0).astype(np.uint8)
    return Image.fromarray(arr)


def scale_mult(type_scale: str) -> float:
    return {"small": 0.84, "medium": 1.0, "large": 1.18}.get(type_scale, 1.0)


def _subject_behind_mask(
    photo_arr: np.ndarray,
    subject_box: tuple[float, float, float, float] | None = None,
    top_frac: float = 0.48,
) -> np.ndarray:
    """Multi-cue [0..1] background mask (1 = background where text shows, 0 = foreground occludes text).

    Combines:
    1) Outer-border/upper-sky color distance (works for both sky and foliage/studio backgrounds)
    2) Local edge energy (smooth/low-variance regions bias toward background)
    3) Optional explicit --subject box protection where foreground stays in front
    """
    H, W, _ = photo_arr.shape
    band_h = max(16, round(H * top_frac))

    # Sample top & outer edges for background reference
    top_strip = photo_arr[:max(8, round(H * 0.06)), :, :].reshape(-1, 3)
    left_strip = photo_arr[:band_h, :max(6, round(W * 0.05)), :].reshape(-1, 3)
    right_strip = photo_arr[:band_h, -max(6, round(W * 0.05)):, :].reshape(-1, 3)
    bg_samples = np.concatenate([top_strip, left_strip, right_strip], axis=0)
    bg_rgb = np.median(bg_samples, axis=0)

    region = photo_arr[:band_h, :, :]
    color_dist = np.linalg.norm(region - bg_rgb[None, None, :], axis=2)

    # Local gradient/edge magnitude (low-detail regions = more likely background)
    gray = 0.299 * region[..., 0] + 0.587 * region[..., 1] + 0.114 * region[..., 2]
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    edge = np.asarray(
        Image.fromarray(np.clip(gx + gy, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=3)),
        dtype=np.float32,
    )

    bg_std = float(np.median(np.std(bg_samples, axis=0)))
    thresh = 30.0 + min(36.0, bg_std * 1.35)
    softness = max(12.0, thresh * 0.45)

    # Score: close to bg color AND low edge energy -> background (1.0)
    color_bg = np.clip((thresh + softness - color_dist) / (2.0 * softness), 0.0, 1.0)
    edge_penalty = np.clip((edge - 10.0) / 24.0, 0.0, 0.65)
    bg_band = np.clip(color_bg - edge_penalty * (1.0 - color_bg * 0.5), 0.0, 1.0)

    full_mask = np.zeros((H, W), dtype=np.float32)
    full_mask[:band_h, :] = bg_band

    # If explicit subject box is supplied, reinforce foreground occlusion inside its core
    if subject_box is not None:
        sx, sy, sw, sh = subject_box
        cx = (sx + sw / 2.0) * W
        cy = (sy + sh / 2.0) * H
        rx = max(8.0, (sw * W) / 2.0)
        ry = max(8.0, (sh * H) / 2.0)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
        # Inside subject core where color differs from bg, push mask toward 0 (keep subject in front)
        fg_protect = np.clip((1.05 - dist) / 0.25, 0.0, 1.0) * np.clip((color_dist_full := np.linalg.norm(photo_arr - bg_rgb[None, None, :], axis=2)) / 24.0, 0.0, 1.0)
        full_mask = np.clip(full_mask * (1.0 - fg_protect), 0.0, 1.0)

    mask_im = Image.fromarray((full_mask * 255.0).round().astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.3))
    return np.asarray(mask_im, dtype=np.float32) / 255.0


# ---------------- RENDERERS ---------------- #

def render_swiss(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    bg = (18, 18, 20) if dark else (244, 241, 234)
    fg = (242, 240, 234) if dark else (20, 20, 22)
    muted = (165, 162, 156) if dark else (105, 102, 98)
    rule_c = (65, 65, 70) if dark else (205, 200, 192)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.065)

    f_meta = pick_font("mono", round(W * 0.020), font_body)
    draw_tracked_text(draw, (pad, pad), tag.upper(), f_meta, muted, tracking=2, max_w=round(W * 0.45))
    draw_tracked_text(draw, (W - pad, pad), "SWISS GRID // 01", f_meta, muted, tracking=2, align="right")

    rule_y1 = pad + round(W * 0.038)
    draw.line([(pad, rule_y1), (W - pad, rule_y1)], fill=rule_c, width=2)

    f_title = pick_font("sans_bold", round(W * 0.068 * sm), font_display)
    title_lines, f_title = fit_lines(draw, title.upper(), f_title, W - 2 * pad - round(W * 0.09), 2)
    ty = rule_y1 + round(W * 0.022)
    line_h = round(W * 0.074 * sm)
    for ln in title_lines[:2]:
        draw.text((pad, ty), ln, font=f_title, fill=fg)
        ty += line_h

    dot_r = round(W * 0.025)
    dot_cx = W - pad - dot_r
    dot_cy = rule_y1 + round(W * 0.022) + dot_r + 4
    draw.ellipse([dot_cx - dot_r, dot_cy - dot_r, dot_cx + dot_r, dot_cy + dot_r], fill=accent)

    photo_top = ty + round(W * 0.020)
    footer_h = round(W * 0.095)
    photo_bottom = H - pad - footer_h
    pw = W - 2 * pad
    ph = max(200, photo_bottom - photo_top)
    canvas.paste(fit_cover(photo, pw, ph), (pad, photo_top))

    rule_y2 = photo_bottom + round(W * 0.022)
    draw.line([(pad, rule_y2), (W - pad, rule_y2)], fill=rule_c, width=2)

    f_sub = pick_font("sans", round(W * 0.023 * sm), font_body)
    sy = rule_y2 + round(W * 0.018)
    sub_lines, f_sub = fit_lines(draw, subtitle, f_sub, round(pw * 0.72), 2)
    for ln in sub_lines:
        draw.text((pad, sy), ln, font=f_sub, fill=fg)
        sy += round(W * 0.029 * sm)

    bar_w, bar_h = round(W * 0.07), round(W * 0.012)
    draw.rectangle([W - pad - bar_w, rule_y2 + round(W * 0.022), W - pad, rule_y2 + round(W * 0.022) + bar_h], fill=accent)
    return canvas


def render_japanese(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", accent_explicit=False, **_):
    bg = (22, 22, 21) if dark else (246, 243, 235)
    fg = (238, 234, 226) if dark else (32, 30, 28)
    muted = (155, 150, 142) if dark else (120, 115, 108)
    hair = (60, 58, 54) if dark else (212, 206, 195)
    seal_c = accent if accent_explicit else (200, 62, 43)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    margin_x = round(W * 0.095)
    margin_top = round(H * 0.085)
    footer_space = round(H * 0.21)

    pw = W - 2 * margin_x
    ph = H - margin_top - footer_space
    canvas.paste(fit_cover(photo, pw, ph), (margin_x, margin_top))
    draw.rectangle([margin_x - 1, margin_top - 1, margin_x + pw, margin_top + ph], outline=hair, width=1)

    seal_s = round(W * 0.068)
    sx = W - margin_x - seal_s
    sy = margin_top + ph + round(H * 0.042)
    draw.rectangle([sx, sy, sx + seal_s, sy + seal_s], fill=seal_c)
    f_seal = pick_font("serif_bold", round(seal_s * 0.42))
    digits = "".join(ch for ch in tag if ch.isdecimal())
    seal_txt = (digits[-2:] or tag.strip()[:2] or "01").upper()
    sb = draw.textbbox((0, 0), seal_txt, font=f_seal)
    draw.text((sx + (seal_s - (sb[2] - sb[0])) // 2, sy + (seal_s - (sb[3] - sb[1])) // 2 - 2), seal_txt, font=f_seal, fill=(250, 247, 240))

    f_title = pick_font("serif", round(W * 0.044 * sm), font_display)
    f_sub = pick_font("serif_italic", round(W * 0.024 * sm), font_body)
    f_tag = pick_font("mono", round(W * 0.018), font_body)

    tx = margin_x
    ty = margin_top + ph + round(H * 0.036)
    draw.text((tx, ty), title, font=fit_font(draw, title, f_title, sx - tx - 12), fill=fg)
    draw.text((tx, ty + round(W * 0.056 * sm)), subtitle, font=fit_font(draw, subtitle, f_sub, sx - tx - 12), fill=muted)
    draw_tracked_text(draw, (tx, ty + round(W * 0.098 * sm)), tag.upper(), f_tag, muted, tracking=3, max_w=sx - tx - 12)
    return canvas


def render_bauhaus(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    bg = (20, 21, 24) if dark else (245, 240, 228)
    fg = (242, 238, 228) if dark else (22, 22, 24)
    ochre, cobalt, red = (229, 169, 60), (34, 78, 157), (217, 56, 41)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.065)

    bar_h = round(W * 0.032)
    draw.rectangle([pad, pad, pad + round(W * 0.24), pad + bar_h], fill=cobalt)
    draw.rectangle([pad + round(W * 0.26), pad, pad + round(W * 0.36), pad + bar_h], fill=ochre)
    draw.ellipse([W - pad - bar_h, pad, W - pad, pad + bar_h], fill=red)

    f_title = pick_font("sans_bold", round(W * 0.064 * sm), font_display)
    ty = pad + bar_h + round(W * 0.024)
    title_lines, f_title = fit_lines(draw, title.upper(), f_title, W - 2 * pad, 2)
    for ln in title_lines:
        draw.text((pad, ty), ln, font=f_title, fill=fg)
        ty += round(W * 0.070 * sm)

    photo_top = ty + round(W * 0.018)
    footer_h = round(H * 0.11)
    pw = W - 2 * pad - round(W * 0.03)
    ph = max(200, H - pad - footer_h - photo_top)
    block_off = round(W * 0.025)
    draw.rectangle([pad, photo_top + block_off, pad + pw, photo_top + ph + block_off], fill=ochre)
    canvas.paste(fit_cover(photo, pw, ph), (pad + block_off, photo_top))

    fy = photo_top + ph + block_off + round(W * 0.025)
    f_sub = pick_font("sans", round(W * 0.023 * sm), font_body)
    f_tag = pick_font("mono_bold", round(W * 0.020), font_body)
    draw.text((pad, fy), subtitle, font=fit_font(draw, subtitle, f_sub, round(pw * 0.70)), fill=fg)
    draw_tracked_text(draw, (W - pad, fy + 2), tag.upper(), f_tag, accent, tracking=2, align="right", max_w=round(pw * 0.25))
    return canvas


def render_editorial(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    bg = (24, 24, 25) if dark else (250, 249, 246)
    fg = (242, 240, 236) if dark else (28, 28, 28)
    muted = (160, 158, 154) if dark else (125, 122, 118)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    mx, mt = round(W * 0.10), round(H * 0.085)
    pw, ph = W - 2 * mx, H - mt - round(H * 0.20)
    canvas.paste(fit_cover(photo, pw, ph), (mx, mt))

    f_tag = pick_font("sans", round(W * 0.018), font_body)
    f_title = pick_font("serif", round(W * 0.044 * sm), font_display)
    f_sub = pick_font("serif_italic", round(W * 0.023 * sm), font_body)

    cy = mt + ph + round(H * 0.032)
    draw_tracked_text(draw, (W // 2, cy), tag.upper(), f_tag, muted, tracking=4, align="center", max_w=pw)
    draw_tracked_text(draw, (W // 2, cy + round(W * 0.034)), title, f_title, fg, align="center", max_w=pw)
    draw_tracked_text(draw, (W // 2, cy + round(W * 0.092 * sm)), subtitle, f_sub, muted, align="center", max_w=pw)
    return canvas


def render_zine(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    bg, fg, muted = (14, 14, 16), (244, 244, 242), (165, 165, 170)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.055)

    f_mono = pick_font("mono_bold", round(W * 0.021), font_body)
    pill_txt = f" {tag.upper()} "
    pill_font = fit_font(draw, pill_txt, f_mono, round(W * 0.48))
    tb = draw.textbbox((0, 0), pill_txt, font=pill_font)
    pw_tag, ph_tag = tb[2] - tb[0], tb[3] - tb[1]
    draw.rectangle([pad, pad, pad + pw_tag + 14, pad + ph_tag + 12], fill=accent)
    alum = 0.2126 * accent[0] + 0.7152 * accent[1] + 0.0722 * accent[2]
    pill_fg = (15, 15, 15) if alum > 140 else (246, 246, 244)
    draw.text((pad + 7, pad + 5), pill_txt, font=pill_font, fill=pill_fg)
    draw_tracked_text(draw, (W - pad, pad + 5), "ISSUE // 35MM", f_mono, muted, tracking=2, align="right")

    ptop = pad + ph_tag + round(W * 0.032)
    pbot = H - pad - round(H * 0.145)
    canvas.paste(fit_cover(photo, W - 2 * pad, max(200, pbot - ptop)), (pad, ptop))

    f_title = pick_font("sans_bold", round(W * 0.056 * sm), font_display)
    f_sub = pick_font("mono", round(W * 0.021 * sm), font_body)
    ty = pbot + round(W * 0.022)
    draw.text((pad, ty), title.upper(), font=fit_font(draw, title.upper(), f_title, W - 2 * pad), fill=fg)
    draw.text((pad, ty + round(W * 0.066 * sm)), subtitle, font=fit_font(draw, subtitle, f_sub, W - 2 * pad), fill=muted)
    return canvas


def render_cover(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", kicker="", notes="", subject_box=None, **_):
    canvas = fit_cover(photo, W, H)
    arr = np.asarray(canvas, dtype=np.float32)
    arr[..., 0] = np.clip(arr[..., 0] * 1.02 + 3.0, 0, 255)
    arr[..., 2] = np.clip(arr[..., 2] * 0.96, 0, 255)
    canvas = Image.fromarray(arr.round().astype(np.uint8))

    pad_x = round(W * 0.045)
    title_txt = title.strip().upper() or "HORIZON"
    sm = scale_mult(type_scale)

    target_w = W - 2 * pad_x
    font_size = min(round(W * 0.28 * sm), round(H * 0.35))
    tmp_draw = ImageDraw.Draw(canvas)
    f_big = pick_font("display" if not font_display else "sans_bold", font_size, font_display)
    f_big = fit_font(tmp_draw, title_txt, f_big, target_w)

    txt_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    tdraw = ImageDraw.Draw(txt_layer)
    tb = tdraw.textbbox((0, 0), title_txt, font=f_big)
    tw = tb[2] - tb[0]
    tx = (W - tw) // 2 - tb[0]
    ty = round(H * 0.115) - tb[1]
    title_rgb = accent if accent != (217, 56, 41) else (24, 128, 152)
    tdraw.text((tx, ty), title_txt, font=f_big, fill=(*title_rgb, 232))

    mapped_box = remap_subject(subject_box, photo.size, cover_box(photo.size, W, H))
    bg_mask = _subject_behind_mask(np.asarray(canvas, dtype=np.float32), subject_box=mapped_box, top_frac=0.48)
    txt_arr = np.asarray(txt_layer, dtype=np.float32)
    txt_alpha = (txt_arr[..., 3] / 255.0) * bg_mask
    base_arr = np.asarray(canvas, dtype=np.float32)
    blended = base_arr * (1.0 - txt_alpha[..., None]) + txt_arr[..., :3] * txt_alpha[..., None]
    canvas = Image.fromarray(np.clip(blended, 0, 255).round().astype(np.uint8))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    kicker_txt = kicker.strip() or "Into The"
    f_kick = pick_font("serif_italic", round(W * 0.048), font_body)
    f_kick = fit_font(odraw, kicker_txt, f_kick, round(W * 0.40))
    kb = odraw.textbbox((0, 0), kicker_txt, font=f_kick)
    kx = W - pad_x - (kb[2] - kb[0]) - round(W * 0.01)
    ky = round(H * 0.052)
    odraw.text((kx + 2, ky + 2), kicker_txt, font=f_kick, fill=(255, 255, 255, 130))
    odraw.text((kx, ky), kicker_txt, font=f_kick, fill=(22, 32, 42, 235))

    f_micro = pick_font("mono", round(W * 0.017), font_body)
    top_notes = [line.strip() for line in notes.split("|") if line.strip()]
    if len(top_notes) > 3:
        raise ValueError("Cover --notes accepts up to three pipe-separated lines.")
    ny = round(H * 0.050)
    for ln in top_notes[:3]:
        note_font = fit_font(odraw, ln.upper(), f_micro, round(W * 0.40))
        odraw.text((pad_x + 1, ny + 1), ln.upper(), font=note_font, fill=(255, 255, 255, 110))
        odraw.text((pad_x, ny), ln.upper(), font=note_font, fill=(28, 36, 44, 215))
        ny += round(W * 0.024)

    f_sub = pick_font("sans", round(W * 0.023), font_body)
    f_tag = pick_font("mono_bold", round(W * 0.020), font_body)
    sub_lines, f_sub = fit_lines(odraw, subtitle, f_sub, round(W * 0.44), 2)
    sy = H - round(H * 0.055) - len(sub_lines[:2]) * round(W * 0.030)
    for ln in sub_lines[:2]:
        odraw.text((pad_x + 1, sy + 1), ln, font=f_sub, fill=(0, 0, 0, 175))
        odraw.text((pad_x, sy), ln, font=f_sub, fill=(250, 248, 242, 245))
        sy += round(W * 0.030)

    tag_txt = f" {tag.upper()} "
    f_tag = fit_font(odraw, tag_txt, f_tag, round(W * 0.40))
    tgb = odraw.textbbox((0, 0), tag_txt, font=f_tag)
    tgw, tgh = tgb[2] - tgb[0], tgb[3] - tgb[1]
    tx0, ty0 = W - pad_x - tgw - 14, H - round(H * 0.055) - tgh - 12
    odraw.rectangle([tx0, ty0, tx0 + tgw + 14, ty0 + tgh + 12], fill=(*accent, 230))
    alum = 0.2126 * accent[0] + 0.7152 * accent[1] + 0.0722 * accent[2]
    odraw.text((tx0 + 7, ty0 + 5), tag_txt, font=f_tag, fill=(15, 15, 15, 255) if alum > 140 else (248, 246, 240, 255))

    return Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")


def render_kinetic(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """Bold oversized overlapping display typography over full-bleed photo with subtle edge scrim."""
    canvas = fit_cover(photo, W, H).convert("RGBA")
    sm = scale_mult(type_scale)
    pad = round(W * 0.055)

    # Top & bottom subtle dark scrims for crisp readability
    scrim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    s_arr = np.zeros((H, W, 4), dtype=np.uint8)
    top_h = round(H * 0.34)
    bot_h = round(H * 0.24)
    s_arr[:top_h, :, 3] = np.linspace(155, 0, top_h, dtype=np.uint8)[:, None]
    s_arr[H - bot_h :, :, 3] = np.linspace(0, 175, bot_h, dtype=np.uint8)[:, None]
    scrim = Image.fromarray(s_arr)
    canvas = Image.alpha_composite(canvas, scrim)

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Stacked giant kinetic display lines
    words = title.upper().split()
    f_big = pick_font("display" if not font_display else "sans_bold", round(W * 0.165 * sm), font_display)
    y = round(H * 0.045)
    stacked = words if len(words) <= 3 else [*words[:2], " ".join(words[2:])]
    for i, w in enumerate(stacked):
        fill = (*accent, 245) if i == len(stacked) - 1 else (248, 246, 240, 240)
        x_off = pad if i % 2 == 0 else pad + round(W * 0.05)
        draw.text((x_off, y), w, font=fit_font(draw, w, f_big, W - pad - x_off), fill=fill)
        y += round(W * 0.135 * sm)

    # Bottom safe-zone metadata & subtitle
    f_tag = pick_font("mono_bold", round(W * 0.020), font_body)
    f_sub = pick_font("sans", round(W * 0.024 * sm), font_body)
    draw_tracked_text(draw, (pad, H - round(H * 0.125)), tag.upper(), f_tag, (*accent, 255), tracking=3, max_w=round(W * 0.86))
    draw_tracked_text(draw, (pad, H - round(H * 0.082)), subtitle, f_sub, (244, 242, 238, 245), max_w=W - 2 * pad)
    return Image.alpha_composite(canvas, overlay).convert("RGB")


def render_luxury(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """Minimalist luxury gallery print — generous breathing room, hairline rule, thin tracked serif."""
    bg = (19, 19, 18) if dark else (251, 250, 247)
    fg = (240, 237, 230) if dark else (26, 25, 23)
    muted = (150, 147, 140) if dark else (130, 127, 121)
    hair = (55, 53, 50) if dark else (220, 216, 208)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    mx = round(W * 0.145)
    mt = round(H * 0.115)
    pw = W - 2 * mx
    ph = H - mt - round(H * 0.24)
    canvas.paste(fit_cover(photo, pw, ph), (mx, mt))

    # Subtle hairline above text block
    ry = mt + ph + round(H * 0.045)
    draw.line([(W // 2 - round(W * 0.06), ry), (W // 2 + round(W * 0.06), ry)], fill=hair, width=1)

    f_title = pick_font("serif", round(W * 0.036 * sm), font_display)
    f_sub = pick_font("serif_italic", round(W * 0.021 * sm), font_body)
    f_tag = pick_font("mono", round(W * 0.016), font_body)

    draw_tracked_text(draw, (W // 2, ry + round(H * 0.026)), title.upper(), f_title, fg, tracking=5, align="center", max_w=pw)
    draw_tracked_text(draw, (W // 2, ry + round(H * 0.075 * sm)), subtitle, f_sub, muted, align="center", max_w=pw)
    draw_tracked_text(draw, (W // 2, H - round(H * 0.055)), tag.upper(), f_tag, muted, tracking=4, align="center", max_w=pw)
    return canvas


def render_retro(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """Analog 35mm film frame with subtle warm border & classic amber date/frame stamp."""
    bg = (22, 20, 19) if dark else (242, 237, 224)
    fg = (235, 230, 218) if dark else (38, 34, 30)
    muted = (155, 148, 136) if dark else (115, 108, 98)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)
    pad_x = round(W * 0.075)
    pad_top = round(H * 0.075)
    pw = W - 2 * pad_x
    ph = H - pad_top - round(H * 0.21)

    # Slight warm analog color fade on photo
    fitted = fit_cover(photo, pw, ph)
    f_arr = np.asarray(fitted, dtype=np.float32)
    f_arr = np.clip(f_arr * 0.94 + np.array([12.0, 9.0, 4.0], dtype=np.float32), 0, 255).astype(np.uint8)
    fitted = Image.fromarray(f_arr)

    # Classic amber LED 35mm date stamp on bottom-right inside photo
    pdraw = ImageDraw.Draw(fitted)
    f_stamp = pick_font("mono_bold", round(W * 0.022))
    stamp = "35MM"
    sb = pdraw.textbbox((0, 0), stamp, font=f_stamp)
    sx = pw - (sb[2] - sb[0]) - round(W * 0.028)
    sy = ph - (sb[3] - sb[1]) - round(W * 0.028)
    pdraw.text((sx + 1, sy + 1), stamp, font=f_stamp, fill=(40, 15, 0))
    pdraw.text((sx, sy), stamp, font=f_stamp, fill=(255, 148, 42))

    canvas.paste(fitted, (pad_x, pad_top))

    f_title = pick_font("serif", round(W * 0.042 * sm), font_display)
    f_sub = pick_font("mono", round(W * 0.020 * sm), font_body)
    ty = pad_top + ph + round(H * 0.036)
    draw.text((pad_x, ty), title, font=fit_font(draw, title, f_title, round(pw * 0.72)), fill=fg)
    draw.text((pad_x, ty + round(W * 0.056 * sm)), subtitle, font=fit_font(draw, subtitle, f_sub, pw), fill=muted)
    draw_tracked_text(draw, (W - pad_x, ty + round(W * 0.012)), tag.upper(), f_sub, accent, tracking=2, align="right", max_w=round(pw * 0.24))
    return canvas


def render_gradient(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """Full-bleed photo with smooth bottom-third gradient scrim & Story-safe typography."""
    canvas = fit_cover(photo, W, H).convert("RGBA")
    sm = scale_mult(type_scale)
    pad = round(W * 0.07)

    # Bottom gradient scrim
    scrim_h = round(H * 0.42)
    s_arr = np.zeros((H, W, 4), dtype=np.uint8)
    s_arr[H - scrim_h :, :, 3] = np.linspace(0, 215, scrim_h, dtype=np.uint8)[:, None]
    canvas = Image.alpha_composite(canvas, Image.fromarray(s_arr))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)

    # Respect 9:16 Instagram Story safe zone (~14% bottom margin)
    bottom_margin = round(H * 0.14) if H > W * 1.5 else round(H * 0.07)

    f_tag = pick_font("mono_bold", round(W * 0.020), font_body)
    f_title = pick_font("sans_bold", round(W * 0.062 * sm), font_display)
    f_sub = pick_font("sans", round(W * 0.024 * sm), font_body)

    sub_lines, f_sub = fit_lines(draw, subtitle, f_sub, W - 2 * pad, 2)
    title_lines, f_title = fit_lines(draw, title, f_title, W - 2 * pad, 2)

    y = H - bottom_margin - len(sub_lines) * round(W * 0.032) - len(title_lines) * round(W * 0.070 * sm) - round(W * 0.036)
    draw_tracked_text(draw, (pad, y), tag.upper(), f_tag, (*accent, 255), tracking=3, max_w=round(W * 0.86))
    y += round(W * 0.032)
    for ln in title_lines:
        draw.text((pad, y), ln, font=f_title, fill=(250, 249, 246, 250))
        y += round(W * 0.068 * sm)
    y += round(W * 0.006)
    for ln in sub_lines:
        draw.text((pad, y), ln, font=f_sub, fill=(215, 215, 212, 235))
        y += round(W * 0.032)

    return Image.alpha_composite(canvas, overlay).convert("RGB")


def render_movie(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """Cinematic movie poster: subtle teal/orange grade, letterbox-style bars, and film billing block."""
    sm = scale_mult(type_scale)
    canvas = fit_cover(photo, W, H)

    # Subtle cinematic teal-shadows / warm-highlights grade
    arr = np.asarray(canvas, dtype=np.float32) / 255.0
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    sh = np.clip(1.0 - lum / 0.5, 0.0, 1.0)[..., None]
    hl = np.clip((lum - 0.5) / 0.5, 0.0, 1.0)[..., None]
    arr = np.clip(
        arr + sh * np.array([-0.03, 0.01, 0.04], dtype=np.float32) + hl * np.array([0.04, 0.015, -0.02], dtype=np.float32),
        0.0,
        1.0,
    )
    # Gentle S-curve contrast
    s = arr * arr * (3.0 - 2.0 * arr)
    arr = np.clip(arr * 0.72 + s * 0.28, 0.0, 1.0)
    canvas = Image.fromarray((arr * 255.0).round().astype(np.uint8))

    draw = ImageDraw.Draw(canvas)
    bar_h = round(H * 0.14)
    draw.rectangle([0, 0, W, bar_h], fill=(10, 11, 13))
    draw.rectangle([0, H - bar_h - round(H * 0.05), W, H], fill=(10, 11, 13))

    # Top subtle tagline
    f_top = pick_font("mono", round(W * 0.017), font_body)
    draw_tracked_text(draw, (W // 2, round(bar_h * 0.42)), subtitle.upper(), f_top, (195, 192, 184), tracking=4, align="center", max_w=round(W * 0.86))

    # Bottom bold cinema title + mini billing credit line
    f_title = pick_font("serif_bold", round(W * 0.058 * sm), font_display)
    f_cred = pick_font("mono", round(W * 0.015), font_body)
    bot_top = H - bar_h - round(H * 0.05)
    draw_tracked_text(draw, (W // 2, bot_top + round(H * 0.026)), title.upper(), f_title, (244, 240, 232), tracking=5, align="center", max_w=round(W * 0.86))
    draw_tracked_text(draw, (W // 2, H - round(H * 0.048)), f"A DSLR ORIGINAL  //  {tag.upper()}  //  FEATURE PRESENTATION", f_cred, (145, 142, 136), tracking=2, align="center", max_w=round(W * 0.86))
    return canvas


def render_duotone(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """High-fashion / neon duotone poster: bold two-tone color wash + crisp editorial typography."""
    sm = scale_mult(type_scale)
    canvas = fit_cover(photo, W, H)
    arr = np.asarray(canvas, dtype=np.float32) / 255.0
    gray = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
    # Boost contrast before duotone mapping
    gray = np.clip((gray - 0.10) / 0.82, 0.0, 1.0)
    gray = gray * gray * (3.0 - 2.0 * gray)

    # Shadow = deep obsidian/navy, Highlight = vivid accent (default crimson if near-grey)
    sh_rgb = np.array([16.0, 12.0, 18.0], dtype=np.float32)
    hi_rgb = np.array(accent, dtype=np.float32)
    if np.max(hi_rgb) - np.min(hi_rgb) < 25:
        hi_rgb = np.array([218.0, 48.0, 44.0], dtype=np.float32)
    else:
        # Lift highlight brightness slightly so portrait/scene details stay clear
        hi_rgb = np.clip(hi_rgb * 1.18 + 20.0, 0.0, 255.0)

    duo = sh_rgb[None, None, :] * (1.0 - gray[..., None]) + hi_rgb[None, None, :] * gray[..., None]
    canvas = Image.fromarray(np.clip(duo, 0, 255).round().astype(np.uint8)).convert("RGBA")

    # Subtle bottom gradient for clean serif readability
    scrim_h = round(H * 0.30)
    s_arr = np.zeros((H, W, 4), dtype=np.uint8)
    s_arr[H - scrim_h :, :, 3] = np.linspace(0, 185, scrim_h, dtype=np.uint8)[:, None]
    canvas = Image.alpha_composite(canvas, Image.fromarray(s_arr))

    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    pad = round(W * 0.06)

    f_tag = pick_font("mono_bold", round(W * 0.019), font_body)
    draw_tracked_text(draw, (pad, pad), tag.upper(), f_tag, (248, 244, 238, 230), tracking=3, max_w=round(W * 0.86))

    f_title = pick_font("serif_bold", round(W * 0.115 * sm), font_display)
    title_txt = title.upper()
    f_title = fit_font(draw, title_txt, f_title, W - 2 * pad)

    f_sub = pick_font("sans", round(W * 0.023 * sm), font_body)
    ty = H - round(H * 0.175)
    draw_tracked_text(draw, (W // 2, ty), title_txt, f_title, (252, 248, 244, 250), align="center", max_w=round(W * 0.86))
    draw_tracked_text(draw, (W // 2, H - round(H * 0.062)), subtitle, f_sub, (230, 225, 220, 230), align="center", max_w=round(W * 0.86))
    return Image.alpha_composite(canvas, overlay).convert("RGB")


def render_split(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """50/50 asymmetric editorial split: clean typographic panel paired with full-height photo."""
    bg = (20, 21, 24) if dark else (245, 242, 234)
    fg = (242, 239, 232) if dark else (22, 22, 24)
    muted = (155, 152, 146) if dark else (105, 102, 98)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    split_x = round(W * 0.44)
    canvas.paste(fit_cover(photo, W - split_x, H), (split_x, 0))

    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.055)
    panel_w = split_x - 2 * pad

    f_tag = pick_font("mono_bold", round(W * 0.019), font_body)
    draw_tracked_text(draw, (pad, round(H * 0.075)), tag.upper(), f_tag, accent, tracking=2, max_w=panel_w)

    # Stacked bold headline in left panel
    f_title = pick_font("sans_bold", round(W * 0.066 * sm), font_display)
    lines, f_title = fit_lines(draw, title.upper(), f_title, panel_w, 4)
    ty = round(H * 0.24)
    for ln in lines[:4]:
        draw.text((pad, ty), ln, font=f_title, fill=fg)
        ty += round(W * 0.074 * sm)

    # Accent divider bar
    bar_y = ty + round(H * 0.025)
    draw.rectangle([pad, bar_y, pad + round(W * 0.08), bar_y + 4], fill=accent)

    # Subtitle anchored toward bottom of left panel
    f_sub = pick_font("serif_italic", round(W * 0.025 * sm), font_body)
    sub_lines, f_sub = fit_lines(draw, subtitle, f_sub, panel_w, 4)
    sy = H - round(H * 0.08) - len(sub_lines[:4]) * round(W * 0.034)
    for ln in sub_lines[:4]:
        draw.text((pad, sy), ln, font=f_sub, fill=muted)
        sy += round(W * 0.034)
    return canvas


def render_artdeco(photo, W, H, title, subtitle, tag, accent, dark, font_display="", font_body="", type_scale="medium", **_):
    """1920s Art Deco geometric poster: deep charcoal/navy canvas + burnished gold double frame."""
    bg = (16, 18, 24)
    gold = (212, 175, 55)
    cream = (244, 238, 224)
    muted = (176, 168, 148)
    sm = scale_mult(type_scale)

    canvas = Image.new("RGB", (W, H), bg)
    draw = ImageDraw.Draw(canvas)

    # Outer & inner gold geometric Art Deco border with stepped corners
    m1 = round(W * 0.045)
    m2 = round(W * 0.058)
    draw.rectangle([m1, m1, W - m1, H - m1], outline=gold, width=2)
    draw.rectangle([m2, m2, W - m2, H - m2], outline=gold, width=1)
    c_len = round(W * 0.035)
    for cx, cy, dx, dy in ((m1, m1, 1, 1), (W - m1, m1, -1, 1), (m1, H - m1, 1, -1), (W - m1, H - m1, -1, -1)):
        draw.rectangle([min(cx, cx + dx * c_len), min(cy, cy + dy * c_len), max(cx, cx + dx * c_len), max(cy, cy + dy * c_len)], outline=gold, width=2)

    # Top title banner
    f_tag = pick_font("mono", round(W * 0.017), font_body)
    f_title = pick_font("serif_bold", round(W * 0.052 * sm), font_display)
    draw_tracked_text(draw, (W // 2, round(H * 0.082)), tag.upper(), f_tag, gold, tracking=4, align="center", max_w=round(W * 0.86))
    draw_tracked_text(draw, (W // 2, round(H * 0.112)), title.upper(), f_title, cream, tracking=5, align="center", max_w=round(W * 0.86))

    # Inset photo framed in gold
    px = round(W * 0.11)
    pt = round(H * 0.21)
    pw = W - 2 * px
    ph = H - pt - round(H * 0.145)
    canvas.paste(fit_cover(photo, pw, ph), (px, pt))
    draw.rectangle([px - 2, pt - 2, px + pw + 1, pt + ph + 1], outline=gold, width=2)

    # Bottom subtitle
    f_sub = pick_font("serif_italic", round(W * 0.023 * sm), font_body)
    draw_tracked_text(draw, (W // 2, pt + ph + round(H * 0.038)), subtitle, f_sub, muted, align="center", max_w=round(W * 0.86))
    return canvas


RENDERERS = {
    "zine": render_zine,
    "cover": render_cover,
    "kinetic": render_kinetic,
    "luxury": render_luxury,
    "retro": render_retro,
    "gradient": render_gradient,
    "movie": render_movie,
    "duotone": render_duotone,
    "split": render_split,
    "artdeco": render_artdeco,
    "swiss": render_swiss,
    "japanese": render_japanese,
    "bauhaus": render_bauhaus,
    "editorial": render_editorial,
}

PACK_STYLES = ("zine", "cover", "kinetic", "luxury", "retro")


def check_output_paths(inputs, outputs):
    used = list(inputs)
    for out in outputs:
        if any(out.resolve() == other.resolve() or
               (out.exists() and other.exists() and out.samefile(other)) for other in used):
            raise ValueError(f"Output collides with an input or another output: {out}")
        used.append(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Create editorial & poster designs around a photo.")
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", help="Output JPG path (single-style mode).")
    parser.add_argument("--out-dir", help="Output directory (for --pack mode).")
    parser.add_argument("--pack", action="store_true", help="Generate a 5-style design pack (zine, cover, kinetic, luxury, retro).")
    parser.add_argument("--style", choices=sorted(RENDERERS.keys()), default="zine", help="Design style (default: zine).")
    parser.add_argument("--ratio", choices=("1:1", "4:5", "9:16"), default="1:1", help="Instagram aspect ratio.")
    parser.add_argument("--theme", choices=("light", "dark"), default="light", help="Canvas theme.")
    parser.add_argument("--title", default="UNTITLED MOMENT", help="Main poster headline.")
    parser.add_argument("--subtitle", default="Captured on location — quiet light and geometry.", help="Subtitle text.")
    parser.add_argument("--tag", default="NO. 01", help="Short metadata/edition tag.")
    parser.add_argument("--kicker", default="", help="Small italic lead-in above title (cover style).")
    parser.add_argument("--notes", default="", help="Pipe-separated micro-copy lines for open sky (cover style).")
    parser.add_argument("--subject", default="", help="Optional normalized subject box x,y,w,h for cover behind-subject mask.")
    parser.add_argument("--font-display", default="", help="Display font name (e.g. 'Bebas Neue', 'Playfair Display', 'Syne') or .ttf path.")
    parser.add_argument("--font-body", default="", help="Body font name (e.g. 'Inter', 'EB Garamond', 'JetBrains Mono') or .ttf path.")
    parser.add_argument("--type-scale", choices=("small", "medium", "large"), default="medium", help="Typography scale.")
    parser.add_argument("--accent", default="auto", help="Accent: auto, vibrant, muted, monochrome, or #RRGGBB.")
    parser.add_argument("--grain", type=float, default=0.35, help="Subtle paper/film grain (0.0-1.0).")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        photo = load_image(src)
        W = 1080
        H = {"1:1": 1080, "4:5": 1350, "9:16": 1920}[args.ratio]

        acc_arg = args.accent.strip().lower()
        if acc_arg in ("auto", "vibrant", "muted", "monochrome"):
            accent = extract_accent(photo, mode=acc_arg)
            accent_explicit = False
        else:
            accent = parse_hex_color(args.accent)
            accent_explicit = True

        subject_box = parse_subject(args.subject)

        def render_one(style_name: str, out_path: Path) -> None:
            out_path.parent.mkdir(parents=True, exist_ok=True)
            result = RENDERERS[style_name](
                photo=photo,
                W=W,
                H=H,
                title=args.title,
                subtitle=args.subtitle,
                tag=args.tag,
                accent=accent,
                dark=(args.theme == "dark"),
                font_display=args.font_display,
                font_body=args.font_body,
                type_scale=args.type_scale,
                kicker=args.kicker,
                notes=args.notes,
                subject_box=subject_box,
                accent_explicit=accent_explicit,
            )
            result = add_subtle_grain(result, max(0.0, min(1.0, args.grain)))
            result.save(out_path, "JPEG", quality=95, subsampling=0)

        if args.pack:
            out_dir = Path(args.out_dir or "outputs/design_pack")
            paths = [out_dir / f"{idx:02d}_{st}.jpg" for idx, st in enumerate(PACK_STYLES, start=1)]
            check_output_paths([src], paths)
            for st, p in zip(PACK_STYLES, paths):
                render_one(st, p)
                print(f"PACK_ITEM={p}")
        else:
            if not args.out:
                raise ValueError("Provide --out <path> or use --pack --out-dir <dir>.")
            out_path = Path(args.out)
            check_output_paths([src], [out_path])
            render_one(args.style, out_path)
            print(f"DESIGN_PATH={out_path}")
            print(f"STYLE={args.style} RATIO={args.ratio} SIZE={W}x{H} ACCENT=#{accent[0]:02X}{accent[1]:02X}{accent[2]:02X}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
