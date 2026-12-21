#!/usr/bin/env python3
"""Instagram-style color & film filter engine for the insta-filters skill.

Applies 10 curated color grades to the whole image, only the main subject,
or only the background (e.g. Color Pop / background mood isolation), with an
optional BEFORE/AFTER comparison image.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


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


def build_subject_mask(
    arr_255: np.ndarray,
    subject_box: tuple[float, float, float, float] | None,
    feather_px: float,
) -> np.ndarray:
    H, W, _ = arr_255.shape
    x, y, w, h = subject_box if subject_box is not None else (0.22, 0.18, 0.56, 0.64)
    cx, cy = (x + w / 2.0) * W, (y + h / 2.0) * H
    rx, ry = max(8.0, (w * W) / 2.0), max(8.0, (h * H) / 2.0)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ell = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    prior = np.clip((1.12 - ell) / 0.34, 0.0, 1.0)

    border = np.concatenate([
        arr_255[:max(4, H // 16), :, :].reshape(-1, 3),
        arr_255[-max(4, H // 16):, :, :].reshape(-1, 3),
        arr_255[:, :max(4, W // 16), :].reshape(-1, 3),
        arr_255[:, -max(4, W // 16):, :].reshape(-1, 3),
    ], axis=0)
    bg_med = np.median(border, axis=0)
    dist = np.linalg.norm(arr_255 - bg_med[None, None, :], axis=2)
    fg_color = np.clip((dist - 16.0) / 36.0, 0.0, 1.0)

    core = np.clip((0.86 - ell) / 0.25, 0.0, 1.0)
    mask = np.maximum(core, prior * (0.45 + 0.55 * fg_color))
    mask_im = Image.fromarray((mask * 255.0).round().astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(radius=max(2.0, feather_px))
    )
    return np.asarray(mask_im, dtype=np.float32) / 255.0


def adjust_saturation(arr: np.ndarray, factor: float) -> np.ndarray:
    lum = (0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2])[..., None]
    return np.clip(lum + (arr - lum) * factor, 0.0, 1.0)


def apply_scurve(arr: np.ndarray, amount: float) -> np.ndarray:
    s = arr * arr * (3.0 - 2.0 * arr)
    return np.clip(arr * (1.0 - amount) + s * amount, 0.0, 1.0)


def split_tone(arr: np.ndarray, sh_rgb: tuple[float, float, float], hl_rgb: tuple[float, float, float]) -> np.ndarray:
    lum = 0.2126 * arr[..., 0] + 0.7152 * arr[..., 1] + 0.0722 * arr[..., 2]
    sh_w = np.clip(1.0 - lum / 0.50, 0.0, 1.0)[..., None]
    hl_w = np.clip((lum - 0.50) / 0.50, 0.0, 1.0)[..., None]
    return np.clip(
        arr + sh_w * np.array(sh_rgb, dtype=np.float32) + hl_w * np.array(hl_rgb, dtype=np.float32),
        0.0,
        1.0,
    )


def apply_filter_grade(arr: np.ndarray, name: str) -> np.ndarray:
    """Apply one of 10 curated Instagram-style color grades to float32 [0..1] RGB."""
    if name == "golden_hour":
        out = apply_scurve(arr, 0.16)
        out = adjust_saturation(out, 1.14)
        out = split_tone(out, (0.025, 0.005, -0.020), (0.060, 0.030, -0.035))
        return np.clip(out * 1.02 + 0.012, 0.0, 1.0)

    if name == "teal_orange":
        out = apply_scurve(arr, 0.24)
        out = adjust_saturation(out, 1.12)
        return split_tone(out, (-0.055, 0.018, 0.055), (0.060, 0.020, -0.035))

    if name == "kodak_portra":
        out = np.clip(arr * 0.94 + 0.028, 0.0, 1.0)  # lifted film blacks
        out = apply_scurve(out, 0.12)
        out = adjust_saturation(out, 1.06)
        return split_tone(out, (-0.010, 0.012, 0.008), (0.035, 0.020, -0.010))

    if name == "moody_dark":
        out = np.clip((arr - 0.03) / 0.96, 0.0, 1.0)
        out = apply_scurve(out, 0.30)
        out = adjust_saturation(out, 0.78)
        return split_tone(out, (-0.020, 0.005, 0.015), (0.010, 0.005, -0.010))

    if name == "fuji_velvia":
        out = apply_scurve(arr, 0.26)
        return adjust_saturation(out, 1.32)

    if name == "nordic_cool":
        out = apply_scurve(arr, 0.16)
        out = adjust_saturation(out, 0.76)
        return split_tone(out, (-0.020, 0.005, 0.035), (-0.008, 0.005, 0.020))

    if name == "vintage_fade":
        out = np.clip(arr * 0.88 + 0.055, 0.0, 1.0)
        out = adjust_saturation(out, 0.84)
        return split_tone(out, (0.020, 0.012, -0.015), (0.030, 0.022, -0.025))

    if name == "cyber_neon":
        out = apply_scurve(arr, 0.28)
        out = adjust_saturation(out, 1.18)
        return split_tone(out, (0.055, -0.025, 0.065), (-0.035, 0.035, 0.060))

    if name == "monochrome_noir":
        gray = 0.299 * arr[..., 0] + 0.587 * arr[..., 1] + 0.114 * arr[..., 2]
        out = np.stack([gray, gray, gray], axis=-1)
        out = np.clip((out - 0.03) / 0.95, 0.0, 1.0)
        return apply_scurve(out, 0.34)

    if name == "warm_latte":
        out = np.clip(arr * 0.93 + 0.025, 0.0, 1.0)
        out = adjust_saturation(out, 0.86)
        return split_tone(out, (0.030, 0.015, -0.012), (0.045, 0.028, -0.015))

    raise ValueError(f"Unknown filter '{name}'.")


FILTER_NAMES = (
    "golden_hour",
    "teal_orange",
    "kodak_portra",
    "moody_dark",
    "fuji_velvia",
    "nordic_cool",
    "vintage_fade",
    "cyber_neon",
    "monochrome_noir",
    "warm_latte",
)


def save_comparison(before: Image.Image, after: Image.Image, out_path: Path, label_right: str) -> None:
    W, H = before.size
    gap = max(8, round(W * 0.01))
    comp = Image.new("RGB", (W * 2 + gap, H), (20, 20, 20))
    comp.paste(before, (0, 0))
    comp.paste(after, (W + gap, 0))
    draw = ImageDraw.Draw(comp)
    font = get_font(max(18, round(min(W, H) * 0.030)))
    pad = max(12, round(min(W, H) * 0.018))

    for label, x0, color in (("BEFORE", pad, (235, 235, 235)), (label_right, W + gap + pad, (255, 195, 90))):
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
    parser = argparse.ArgumentParser(description="Instagram-style selective color & film filters.")
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", required=True, help="Output JPG path.")
    parser.add_argument("--filter", choices=FILTER_NAMES, default="kodak_portra", help="Filter style.")
    parser.add_argument(
        "--target",
        choices=("whole", "subject", "background"),
        default="whole",
        help="Apply filter to whole image, only subject, or only background (default: whole).",
    )
    parser.add_argument("--strength", type=float, default=1.0, help="Filter intensity 0.0-1.5 (default: 1.0).")
    parser.add_argument("--subject", default="", help="Required normalized subject box x,y,w,h for subject/background targets.")
    parser.add_argument("--feather", type=float, default=18.0, help="Mask feather radius in pixels (default: 18).")
    parser.add_argument("--compare", help="Optional path to save side-by-side BEFORE/AFTER JPG.")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        out = Path(args.out)
        check_output_paths([src], [out] + ([Path(args.compare)] if args.compare else []))
        out.parent.mkdir(parents=True, exist_ok=True)

        subject_box = parse_subject(args.subject)
        if args.target != "whole" and subject_box is None:
            raise ValueError("--target subject/background requires a normalized --subject box.")
        im = load_image(src)
        arr_255 = np.asarray(im, dtype=np.float32)
        orig = arr_255 / 255.0

        graded = apply_filter_grade(orig, args.filter)
        strength = max(0.0, min(1.5, args.strength))
        if strength != 1.0:
            graded = np.clip(orig + (graded - orig) * strength, 0.0, 1.0)

        if args.target == "whole":
            final_arr = graded
        else:
            scale = max(0.5, min(2.5, max(im.size) / 1200.0))
            mask = build_subject_mask(arr_255, subject_box, args.feather * scale)
            w_mask = mask if args.target == "subject" else (1.0 - mask)
            final_arr = orig * (1.0 - w_mask[..., None]) + graded * w_mask[..., None]

        result = Image.fromarray(np.clip(final_arr * 255.0, 0.0, 255.0).round().astype(np.uint8))
        result.save(out, "JPEG", quality=95, subsampling=0)
        print(f"FILTER_PATH={out}")
        print(f"FILTER={args.filter} TARGET={args.target} STRENGTH={strength}")

        if args.compare:
            cmp_path = Path(args.compare)
            label = f"{args.filter.upper()} ({args.target.upper()})"
            save_comparison(im, result, cmp_path, label)
            print(f"COMPARE_PATH={cmp_path}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
