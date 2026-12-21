#!/usr/bin/env python3
"""Lightroom-style photo enhancement helper for the insta-enhance skill.

Supports subtle, natural tone & color presets powered by Pillow + NumPy:
  auto       Balanced dehaze, contrast, vibrance, clarity, and sharpening
  wildlife   Dehaze, highlight recovery, warm amber pop, deeper emerald greens, vignette
  landscape  Crisp contrast, sky/highlight recovery, rich foliage & blue tones
  portrait   Soft highlight roll-off, gentle warmth, natural skin tones, light sharpening
  bw         High-craft monochrome with deep blacks, S-curve contrast, and clarity
  urban      Punchy micro-contrast, slightly cooler shadows, crisp architectural detail
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

PRESETS = {
    "auto": {
        "black_point": 0.025,
        "white_point": 0.99,
        "highlight_rec": 0.08,
        "scurve": 0.18,
        "orange_sat": 0.05,
        "orange_val": 0.02,
        "green_sat": 0.04,
        "green_val": 0.0,
        "green_hue_shift": 0.0,
        "blue_sat": 0.06,
        "blue_val": -0.02,
        "shadow_tint": (-0.004, 0.002, 0.005),
        "vignette": 0.08,
        "clarity": 0.10,
        "sharp_percent": 65,
        "bw": False,
    },
    "wildlife": {
        "black_point": 0.042,
        "white_point": 0.99,
        "highlight_rec": 0.15,
        "scurve": 0.26,
        "orange_sat": 0.17,
        "orange_val": 0.05,
        "green_sat": 0.06,
        "green_val": -0.05,
        "green_hue_shift": 6.0,
        "blue_sat": 0.04,
        "blue_val": -0.02,
        "shadow_tint": (-0.008, 0.004, 0.008),
        "vignette": 0.20,
        "clarity": 0.14,
        "sharp_percent": 80,
        "bw": False,
    },
    "landscape": {
        "black_point": 0.032,
        "white_point": 0.985,
        "highlight_rec": 0.14,
        "scurve": 0.24,
        "orange_sat": 0.08,
        "orange_val": 0.02,
        "green_sat": 0.08,
        "green_val": -0.03,
        "green_hue_shift": 4.0,
        "blue_sat": 0.14,
        "blue_val": -0.05,
        "shadow_tint": (-0.005, 0.002, 0.007),
        "vignette": 0.12,
        "clarity": 0.16,
        "sharp_percent": 75,
        "bw": False,
    },
    "portrait": {
        "black_point": 0.015,
        "white_point": 0.995,
        "highlight_rec": 0.10,
        "scurve": 0.14,
        "orange_sat": 0.04,
        "orange_val": 0.03,
        "green_sat": -0.04,
        "green_val": -0.02,
        "green_hue_shift": 0.0,
        "blue_sat": 0.04,
        "blue_val": -0.01,
        "shadow_tint": (0.004, 0.002, -0.002),
        "vignette": 0.10,
        "clarity": 0.05,
        "sharp_percent": 50,
        "bw": False,
    },
    "urban": {
        "black_point": 0.035,
        "white_point": 0.985,
        "highlight_rec": 0.12,
        "scurve": 0.28,
        "orange_sat": 0.08,
        "orange_val": 0.02,
        "green_sat": -0.08,
        "green_val": -0.02,
        "green_hue_shift": 0.0,
        "blue_sat": 0.10,
        "blue_val": -0.04,
        "shadow_tint": (-0.009, 0.001, 0.011),
        "vignette": 0.16,
        "clarity": 0.20,
        "sharp_percent": 85,
        "bw": False,
    },
    "bw": {
        "black_point": 0.04,
        "white_point": 0.98,
        "highlight_rec": 0.08,
        "scurve": 0.34,
        "orange_sat": 0.0,
        "orange_val": 0.0,
        "green_sat": 0.0,
        "green_val": 0.0,
        "green_hue_shift": 0.0,
        "blue_sat": 0.0,
        "blue_val": 0.0,
        "shadow_tint": (0.0, 0.0, 0.0),
        "vignette": 0.16,
        "clarity": 0.22,
        "sharp_percent": 85,
        "bw": True,
    },
}


def load_image(path: Path) -> Image.Image:
    im = Image.open(path)
    im = ImageOps.exif_transpose(im)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return im


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for c in (
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
    ):
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return ImageFont.load_default()


def rgb_to_hsv(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    mx = np.maximum(np.maximum(r, g), b)
    mn = np.minimum(np.minimum(r, g), b)
    diff = mx - mn
    h = np.zeros_like(mx)
    mask = diff > 1e-6
    rm = mask & (mx == r)
    gm = mask & (mx == g)
    bm = mask & (mx == b)
    h[rm] = ((g[rm] - b[rm]) / diff[rm]) % 6.0
    h[gm] = ((b[gm] - r[gm]) / diff[gm]) + 2.0
    h[bm] = ((r[bm] - g[bm]) / diff[bm]) + 4.0
    h = (h * 60.0) % 360.0
    sat = np.divide(diff, mx, out=np.zeros_like(mx), where=mx > 1e-6)
    return h, sat, mx.copy()


def hsv_to_rgb(h: np.ndarray, sat: np.ndarray, val: np.ndarray) -> np.ndarray:
    c = val * sat
    x = c * (1.0 - np.abs((h / 60.0) % 2.0 - 1.0))
    m = val - c
    hh = (h // 60.0).astype(int) % 6
    rr = np.select([hh == 0, hh == 1, hh == 2, hh == 3, hh == 4, hh == 5], [c, x, 0, 0, x, c]) + m
    gg = np.select([hh == 0, hh == 1, hh == 2, hh == 3, hh == 4, hh == 5], [x, c, c, x, 0, 0]) + m
    bb = np.select([hh == 0, hh == 1, hh == 2, hh == 3, hh == 4, hh == 5], [0, 0, x, c, c, x]) + m
    return np.clip(np.stack([rr, gg, bb], axis=-1), 0.0, 1.0)


def enhance_image(im: Image.Image, preset_name: str, strength: float) -> Image.Image:
    p = PRESETS[preset_name]
    orig = np.asarray(im, dtype=np.float32) / 255.0
    arr = orig.copy()

    # 1. Dehaze / black & white point anchor
    low = p["black_point"]
    high = p["white_point"]
    arr = np.clip((arr - low) / (high - low), 0.0, 1.0)

    # 2. Highlight recovery
    if p["highlight_rec"] > 0:
        hl_mask = np.clip((arr - 0.56) / 0.44, 0.0, 1.0) ** 1.35
        arr = np.clip(arr - hl_mask * p["highlight_rec"], 0.0, 1.0)

    # 3. Gentle S-curve contrast
    s = arr * arr * (3.0 - 2.0 * arr)
    arr = np.clip(arr * (1.0 - p["scurve"]) + s * p["scurve"], 0.0, 1.0)

    # 4. Monochrome conversion OR selective HSL grading
    if p["bw"]:
        gray = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        arr = np.stack([gray, gray, gray], axis=-1)
    else:
        h, sat, val = rgb_to_hsv(arr)

        # Warm orange/amber tones
        if p["orange_sat"] or p["orange_val"]:
            ow = np.clip(1.0 - np.abs(h - 30.0) / 22.0, 0.0, 1.0) * np.clip(sat / 0.18, 0.0, 1.0)
            sat = np.clip(sat + ow * p["orange_sat"], 0.0, 1.0)
            val = np.clip(val + ow * p["orange_val"], 0.0, 1.0)

        # Green / foliage tones (tames blown-out bright greens)
        if p["green_sat"] or p["green_val"] or p["green_hue_shift"]:
            gw = np.clip(1.0 - np.abs(h - 110.0) / 55.0, 0.0, 1.0) * np.clip(sat / 0.08, 0.0, 1.0)
            h = np.where(gw > 0, (h + gw * p["green_hue_shift"]) % 360.0, h)
            bgw = gw * np.clip((val - 0.35) / 0.55, 0.0, 1.0)
            val = np.clip(val + gw * p["green_val"] - bgw * 0.10, 0.0, 1.0)
            sat = np.clip(sat - bgw * 0.09 + (gw - bgw) * p["green_sat"], 0.0, 1.0)

        # Sky / blue tones
        if p["blue_sat"] or p["blue_val"]:
            bw = np.clip(1.0 - np.abs(h - 212.0) / 36.0, 0.0, 1.0) * np.clip(sat / 0.10, 0.0, 1.0)
            sat = np.clip(sat + bw * p["blue_sat"], 0.0, 1.0)
            val = np.clip(val + bw * p["blue_val"], 0.0, 1.0)

        arr = hsv_to_rgb(h, sat, val)

        # Subtle shadow split tone
        st = np.array(p["shadow_tint"], dtype=np.float32)
        if np.any(st != 0):
            lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
            sh_w = np.clip(1.0 - lum / 0.45, 0.0, 1.0)[..., None]
            arr = np.clip(arr + sh_w * st, 0.0, 1.0)

    # 5. Soft radial vignette
    if p["vignette"] > 0:
        H, W = arr.shape[:2]
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        dist = np.sqrt(((xx / W - 0.5) / 0.65) ** 2 + ((yy / H - 0.52) / 0.68) ** 2)
        vig = 1.0 - np.clip((dist - 0.48) / 0.85, 0.0, 1.0) ** 1.8 * p["vignette"]
        arr = np.clip(arr * vig[..., None], 0.0, 1.0)

    # Finish the full-strength grade before blending all adjustments, including B&W.
    if strength == 0:
        return im.copy()
    out_im = Image.fromarray((arr * 255.0).round().astype(np.uint8))
    blur_big = np.asarray(out_im.filter(ImageFilter.GaussianBlur(radius=22)), dtype=np.float32)
    cur = np.asarray(out_im, dtype=np.float32)
    clarity = np.clip(cur + (cur - blur_big) * p["clarity"], 0, 255).astype(np.uint8)
    out_im = Image.fromarray(clarity).filter(
        ImageFilter.UnsharpMask(radius=1.25, percent=p["sharp_percent"], threshold=3)
    )
    if strength != 1.0:
        graded = np.asarray(out_im, dtype=np.float32)
        base = np.asarray(im, dtype=np.float32)
        if p["bw"] and strength > 1.0:
            gray = base[..., 0] * 0.299 + base[..., 1] * 0.587 + base[..., 2] * 0.114
            base = gray[..., None]
        out_im = Image.fromarray(np.clip(base + (graded - base) * strength, 0, 255).round().astype(np.uint8))
    return out_im


def save_comparison(before: Image.Image, after: Image.Image, out_path: Path) -> None:
    W, H = before.size
    gap = max(8, round(W * 0.01))
    comp = Image.new("RGB", (W * 2 + gap, H), (20, 20, 20))
    comp.paste(before, (0, 0))
    comp.paste(after, (W + gap, 0))
    draw = ImageDraw.Draw(comp)
    font = get_font(max(18, round(min(W, H) * 0.032)))
    pad = max(12, round(min(W, H) * 0.018))

    for label, x0, color in (("BEFORE", pad, (235, 235, 235)), ("AFTER", W + gap + pad, (255, 190, 80))):
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.rectangle([x0, pad, x0 + tw + 24, pad + th + 16], fill=(0, 0, 0))
        draw.text((x0 + 12, pad + 6), label, fill=color, font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    comp.save(out_path, "JPEG", quality=93)


def check_output_paths(inputs, outputs):
    used = list(inputs)
    for out in outputs:
        if any(out.resolve() == other.resolve() or
               (out.exists() and other.exists() and out.samefile(other)) for other in used):
            raise ValueError(f"Output collides with an input or another output: {out}")
        used.append(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Lightroom-style photo enhancement helper.")
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", required=True, help="Output enhanced JPG path.")
    parser.add_argument(
        "--preset",
        choices=sorted(PRESETS.keys()),
        default="auto",
        help="Enhancement preset (default: auto).",
    )
    parser.add_argument(
        "--strength",
        type=float,
        default=1.0,
        help="Effect strength from 0.0 to 1.5 (default: 1.0).",
    )
    parser.add_argument("--compare", help="Optional path to save side-by-side BEFORE/AFTER JPG.")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        out = Path(args.out)
        check_output_paths([src], [out] + ([Path(args.compare)] if args.compare else []))
        out.parent.mkdir(parents=True, exist_ok=True)

        im = load_image(src)
        strength = max(0.0, min(1.5, args.strength))
        enhanced = enhance_image(im, args.preset, strength)
        enhanced.save(out, "JPEG", quality=95, subsampling=0)
        print(f"ENHANCED_PATH={out}")
        print(f"PRESET={args.preset} STRENGTH={strength}")

        if args.compare:
            cmp_path = Path(args.compare)
            save_comparison(im, enhanced, cmp_path)
            print(f"COMPARE_PATH={cmp_path}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
