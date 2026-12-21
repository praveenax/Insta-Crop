#!/usr/bin/env python3
"""Subject-preserving background motion blur helper for the insta-touchup skill.

Applies directional motion blur (level 0 to 5) to the background while keeping
the main subject sharp using a feathered subject-saliency mask.
"""

from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

LEVEL_LENGTHS = {
    0: 0,
    1: 9,
    2: 19,
    3: 33,
    4: 51,
    5: 75,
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
    arr: np.ndarray,
    subject_box: tuple[float, float, float, float] | None,
    feather_px: float,
) -> np.ndarray:
    """Compute a soft [0..1] foreground subject mask (1 = keep sharp, 0 = blur)."""
    H, W, _ = arr.shape
    if subject_box is None:
        # Default center-weighted ellipse if no box supplied
        x, y, w, h = 0.25, 0.20, 0.50, 0.60
    else:
        x, y, w, h = subject_box

    cx = (x + w / 2.0) * W
    cy = (y + h / 2.0) * H
    rx = max(8.0, (w * W) / 2.0)
    ry = max(8.0, (h * H) / 2.0)

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ell_dist = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)

    # Soft elliptical prior: 1.0 inside core, falling off smoothly outside 1.0
    prior = np.clip((1.15 - ell_dist) / 0.35, 0.0, 1.0)

    # Refine with color distance from outer background border
    border_pixels = np.concatenate([
        arr[:max(4, H // 16), :, :].reshape(-1, 3),
        arr[-max(4, H // 16):, :, :].reshape(-1, 3),
        arr[:, :max(4, W // 16), :].reshape(-1, 3),
        arr[:, -max(4, W // 16):, :].reshape(-1, 3),
    ], axis=0)
    bg_median = np.median(border_pixels, axis=0)
    color_dist = np.linalg.norm(arr - bg_median[None, None, :], axis=2)
    color_fg = np.clip((color_dist - 18.0) / 38.0, 0.0, 1.0)

    # Combine spatial prior + color distinction inside the subject bounding region
    # Inside core (ell_dist <= 0.72), strongly protect subject; around boundary, blend with color_fg
    core = np.clip((0.88 - ell_dist) / 0.26, 0.0, 1.0)
    mask = np.maximum(core, prior * (0.45 + 0.55 * color_fg))

    blur_r = max(2.0, feather_px)
    mask_im = Image.fromarray((mask * 255.0).round().astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(radius=blur_r)
    )
    return np.asarray(mask_im, dtype=np.float32) / 255.0


def apply_directional_motion_blur(arr: np.ndarray, length: int, angle_deg: float) -> np.ndarray:
    """Fast vectorized directional motion blur by averaging shifted frames along angle_deg."""
    if length <= 1:
        return arr

    rad = math.radians(angle_deg)
    dx = math.cos(rad)
    dy = math.sin(rad)

    H, W, C = arr.shape
    # Sample steps along [-length/2 .. +length/2]; cap tap count for speed on high-res photos
    taps = min(length, 31)
    if taps % 2 == 0:
        taps += 1
    offsets = np.linspace(-length / 2.0, length / 2.0, taps)

    acc = np.zeros_like(arr, dtype=np.float32)
    padded = np.pad(arr, ((length, length), (length, length), (0, 0)), mode="edge")
    for off in offsets:
        sx = int(round(off * dx))
        sy = int(round(off * dy))
        y0 = length + sy
        x0 = length + sx
        acc += padded[y0 : y0 + H, x0 : x0 + W, :]
    return acc / float(len(offsets))


def save_comparison(before: Image.Image, after: Image.Image, out_path: Path, level: int) -> None:
    W, H = before.size
    gap = max(8, round(W * 0.01))
    comp = Image.new("RGB", (W * 2 + gap, H), (20, 20, 20))
    comp.paste(before, (0, 0))
    comp.paste(after, (W + gap, 0))
    draw = ImageDraw.Draw(comp)
    font = get_font(max(18, round(min(W, H) * 0.032)))
    pad = max(12, round(min(W, H) * 0.018))

    labels = (
        ("BEFORE", pad, (235, 235, 235)),
        (f"AFTER (BLUR {level}/5)", W + gap + pad, (110, 210, 255)),
    )
    for label, x0, color in labels:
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
    parser = argparse.ArgumentParser(description="Subject-preserving background motion blur.")
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", required=True, help="Output JPG path.")
    parser.add_argument(
        "--level",
        type=int,
        choices=(0, 1, 2, 3, 4, 5),
        default=3,
        help="Background motion blur level from 0 (none) to 5 (dramatic whip-pan). Default: 3.",
    )
    parser.add_argument(
        "--angle",
        type=float,
        default=0.0,
        help="Motion direction in degrees (0=horizontal, 90=vertical, etc.). Default: 0.",
    )
    parser.add_argument(
        "--subject",
        default="",
        help="Optional normalized subject box x,y,w,h (e.g. '0.15,0.25,0.45,0.65').",
    )
    parser.add_argument(
        "--feather",
        type=float,
        default=18.0,
        help="Mask edge feather radius in pixels (default: 18).",
    )
    parser.add_argument("--compare", help="Optional path to save side-by-side BEFORE/AFTER JPG.")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        out = Path(args.out)
        check_output_paths([src], [out] + ([Path(args.compare)] if args.compare else []))
        out.parent.mkdir(parents=True, exist_ok=True)

        subject_box = parse_subject(args.subject)
        im = load_image(src)
        arr = np.asarray(im, dtype=np.float32)

        length = LEVEL_LENGTHS[args.level]
        if length == 0:
            result = im.copy()
        else:
            # Scale blur length proportionally if image is much larger/smaller than 1200px
            scale = max(0.5, min(2.5, max(im.size) / 1200.0))
            eff_len = max(3, round(length * scale))
            eff_feather = args.feather * scale

            mask = build_subject_mask(arr, subject_box, eff_feather)
            blurred = apply_directional_motion_blur(arr, eff_len, args.angle)
            comp = arr * mask[..., None] + blurred * (1.0 - mask[..., None])
            result = Image.fromarray(np.clip(comp, 0.0, 255.0).round().astype(np.uint8))

        result.save(out, "JPEG", quality=95, subsampling=0)
        print(f"TOUCHUP_PATH={out}")
        print(f"LEVEL={args.level} ANGLE={args.angle} SUBJECT={args.subject or 'auto-center'}")

        if args.compare:
            cmp_path = Path(args.compare)
            save_comparison(im, result, cmp_path, args.level)
            print(f"COMPARE_PATH={cmp_path}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
