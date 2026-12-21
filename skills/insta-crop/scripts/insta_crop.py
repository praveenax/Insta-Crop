#!/usr/bin/env python3
"""Helper script for the insta-crop skill.

Subcommands:
  grid  Generate a coordinate-grid preview image (0.1 increments) for accurate box selection.
  crop  Export exact aspect-ratio crops and an annotated overview image from a JSON spec.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

PALETTE = [
    (255, 89, 94),   # coral red
    (255, 202, 58),  # amber
    (138, 201, 38),  # lime green
    (25, 130, 196),  # sky blue
    (199, 125, 255), # violet
    (255, 146, 76),  # orange
]


FORMAT_MAP = {
    "jpg": ("JPEG", "jpg"),
    "jpeg": ("JPEG", "jpg"),
    "png": ("PNG", "png"),
    "webp": ("WEBP", "webp"),
}


def load_image(path: Path, preserve_metadata: bool = False) -> Image.Image | tuple[Image.Image, dict]:
    raw = Image.open(path)
    meta: dict = {}
    if preserve_metadata:
        exif = raw.getexif()
        if exif:
            # Reset Orientation tag since exif_transpose applies rotation to pixels.
            exif[0x0112] = 1
            meta["exif"] = exif.tobytes()
        icc = raw.info.get("icc_profile")
        if icc:
            meta["icc_profile"] = icc

    im = ImageOps.exif_transpose(raw)
    if im.mode != "RGB":
        im = im.convert("RGB")
    return (im, meta) if preserve_metadata else im


def sanitize_filename(name: str) -> str:
    cleaned = "".join("_" if c in '<>:"/\\|?*' or ord(c) < 32 else c for c in name.strip())
    cleaned = cleaned.replace("..", "_").strip(" .")
    return cleaned or "crop"


def get_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/arial.ttf",
        "DejaVuSans-Bold.ttf",
        "DejaVuSans.ttf",
    ]
    for c in candidates:
        try:
            return ImageFont.truetype(c, size)
        except OSError:
            continue
    return ImageFont.load_default()


def parse_ratio(ratio_str: str) -> float:
    parts = ratio_str.split(":")
    if len(parts) != 2:
        raise ValueError(f"Invalid ratio '{ratio_str}'. Expected W:H (e.g. 1:1, 4:5, 9:16).")
    rw, rh = float(parts[0]), float(parts[1])
    if rw <= 0 or rh <= 0:
        raise ValueError(f"Ratio components must be positive: '{ratio_str}'.")
    return rw / rh


def cmd_grid(args: argparse.Namespace) -> None:
    src = Path(args.image)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    im = load_image(src)
    orig_w, orig_h = im.size

    # Resize preview for easy viewing while preserving aspect ratio
    max_side = args.max_side
    scale = min(1.0, max_side / max(orig_w, orig_h))
    prev_w = max(1, round(orig_w * scale))
    prev_h = max(1, round(orig_h * scale))
    preview = im.resize((prev_w, prev_h), Image.Resampling.LANCZOS).convert("RGBA")

    overlay = Image.new("RGBA", (prev_w, prev_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = get_font(max(13, round(min(prev_w, prev_h) * 0.022)))

    steps = [i / 10.0 for i in range(1, 10)]
    for t in steps:
        x = round(t * prev_w)
        y = round(t * prev_h)
        is_major = abs(t - 0.5) < 1e-6
        color = (255, 255, 255, 175 if is_major else 120)
        width = 2 if is_major else 1
        draw.line([(x, 0), (x, prev_h)], fill=color, width=width)
        draw.line([(0, y), (prev_w, y)], fill=color, width=width)

        label = f"{t:.1f}"
        # Top x labels
        draw.rectangle([x - 16, 4, x + 16, 22], fill=(0, 0, 0, 150))
        draw.text((x - 11, 5), label, fill=(255, 255, 255, 240), font=font)
        # Left y labels
        draw.rectangle([4, y - 10, 36, y + 10], fill=(0, 0, 0, 150))
        draw.text((8, y - 9), label, fill=(255, 255, 255, 240), font=font)

    # Outer border corner labels
    draw.rectangle([4, 4, 36, 22], fill=(0, 0, 0, 170))
    draw.text((8, 5), "0.0", fill=(255, 220, 100, 240), font=font)

    combined = Image.alpha_composite(preview, overlay).convert("RGB")
    if out.resolve() == src.resolve() or (out.exists() and out.samefile(src)):
        raise ValueError("Grid output would overwrite the source image.")
    combined.save(out, "JPEG", quality=92)
    print(f"ORIGINAL_SIZE={orig_w}x{orig_h}")
    print(f"PREVIEW_SIZE={prev_w}x{prev_h}")
    print(f"GRID_PATH={out}")


def compute_exact_box(
    x: float,
    y: float,
    w: float,
    h: float,
    img_w: int,
    img_h: int,
    target_ratio: float,
) -> tuple[int, int, int, int]:
    """Convert normalized (x, y, w, h) into exact pixel (left, top, right, bottom)
    with target_ratio = width / height, centered on the requested box and clamped in-bounds.
    """
    cx = (x + w / 2.0) * img_w
    cy = (y + h / 2.0) * img_h
    box_w = w * img_w
    box_h = h * img_h

    # Fit largest box matching target_ratio inside requested box
    if box_w / max(box_h, 1.0) > target_ratio:
        crop_h = box_h
        crop_w = crop_h * target_ratio
    else:
        crop_w = box_w
        crop_h = crop_w / target_ratio

    # Ensure it does not exceed the image itself
    max_w = min(float(img_w), float(img_h) * target_ratio)
    max_h = max_w / target_ratio
    if crop_w > max_w:
        crop_w = max_w
        crop_h = max_h

    cw = max(1, round(crop_w))
    ch = max(1, round(crop_h))

    left = round(cx - cw / 2.0)
    top = round(cy - ch / 2.0)
    left = max(0, min(img_w - cw, left))
    top = max(0, min(img_h - ch, top))
    return left, top, left + cw, top + ch


def cmd_crop(args: argparse.Namespace) -> None:
    src = Path(args.image)
    out_dir = Path(args.out_dir) if args.out_dir else src.parent / f"{src.stem}_crops"
    out_dir.mkdir(parents=True, exist_ok=True)

    fmt_key = args.format.lower()
    if fmt_key not in FORMAT_MAP:
        raise ValueError(f"Unsupported format '{args.format}'. Choose from: jpg, png, webp.")
    pil_fmt, ext = FORMAT_MAP[fmt_key]

    if not (1 <= args.quality <= 100):
        raise ValueError(f"Quality must be between 1 and 100 (got {args.quality}).")

    if args.spec_file:
        spec_text = Path(args.spec_file).read_text(encoding="utf-8")
    elif args.spec:
        spec_text = args.spec
    else:
        raise ValueError("Provide either --spec or --spec-file.")

    crops = json.loads(spec_text)
    if not isinstance(crops, list) or not crops:
        raise ValueError("Crop spec must be a non-empty JSON array.")

    default_ratio = args.ratio
    preserve_meta = args.metadata == "preserve"
    im, meta = load_image(src, preserve_metadata=True)
    if not preserve_meta:
        meta = {}
    img_w, img_h = im.size

    overview = im.copy()
    draw = ImageDraw.Draw(overview)
    stroke = max(4, round(min(img_w, img_h) * 0.0045))
    font_size = max(22, round(min(img_w, img_h) * 0.028))
    font = get_font(font_size)

    save_kwargs: dict = {}
    if pil_fmt == "JPEG":
        save_kwargs = {"quality": args.quality, "subsampling": 0}
    elif pil_fmt == "WEBP":
        save_kwargs = {"quality": args.quality}
    save_kwargs.update(meta)

    results = []
    planned = []
    overview_path = out_dir / "overview.jpg"
    used_paths = {overview_path.resolve()}
    if overview_path.resolve() == src.resolve() or (overview_path.exists() and overview_path.samefile(src)):
        raise ValueError("Overview output would overwrite the source image.")
    for idx, entry in enumerate(crops, start=1):
        name = sanitize_filename(str(entry.get("name", f"crop_{idx}")).replace(" ", "_"))
        ratio_str = str(entry.get("ratio", default_ratio))
        target_ratio = parse_ratio(ratio_str)
        box = compute_exact_box(
            float(entry["x"]),
            float(entry["y"]),
            float(entry["w"]),
            float(entry["h"]),
            img_w,
            img_h,
            target_ratio,
        )
        custom_fn = entry.get("filename")
        if custom_fn:
            base_name = sanitize_filename(Path(str(custom_fn)).stem)
        else:
            base_name = sanitize_filename(
                args.filename_template.format(
                    index=idx,
                    name=name,
                    ratio=ratio_str.replace(":", "x"),
                    stem=sanitize_filename(src.stem),
                )
            )
        out_path = out_dir / f"{base_name}.{ext}"
        resolved = out_path.resolve()
        if resolved == src.resolve() or (out_path.exists() and out_path.samefile(src)):
            raise ValueError(f"Crop output would overwrite the source image: {out_path}")
        if resolved in used_paths:
            raise ValueError(f"Duplicate crop or reserved output filename: {out_path.name}")
        used_paths.add(resolved)
        planned.append((idx, entry, name, ratio_str, target_ratio, box, out_path))

    for idx, entry, name, ratio_str, target_ratio, box, out_path in planned:
        left, top, right, bottom = box
        cw, ch = right - left, bottom - top
        crop_im = im.crop(box)
        if args.resize_ig and min(cw, ch) > args.resize_ig:
            if target_ratio <= 1.0:
                new_w = args.resize_ig
                new_h = round(new_w / target_ratio)
            else:
                new_h = args.resize_ig
                new_w = round(new_h * target_ratio)
            crop_im = crop_im.resize((new_w, new_h), Image.Resampling.LANCZOS)

        crop_im.save(out_path, pil_fmt, **save_kwargs)

        color = PALETTE[(idx - 1) % len(PALETTE)]
        draw.rectangle([left, top, right, bottom], outline=color, width=stroke)

        # Draw crisp numbered badge inside top-left corner of box
        badge_text = f" {idx}: {name} "
        bbox = draw.textbbox((0, 0), badge_text, font=font)
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        bx = left + stroke
        by = top + stroke
        draw.rectangle([bx, by, bx + tw + 12, by + th + 10], fill=color)
        draw.text((bx + 6, by + 4), badge_text, fill=(255, 255, 255), font=font)

        ig_ok = min(crop_im.size) >= 1080
        results.append({
            "index": idx,
            "name": name,
            "ratio": ratio_str,
            "format": ext,
            "quality": args.quality if pil_fmt in ("JPEG", "WEBP") else None,
            "metadata": args.metadata,
            "box_px": [left, top, right, bottom],
            "crop_size": [cw, ch],
            "saved_size": list(crop_im.size),
            "ig_ready_1080": ig_ok,
            "score": entry.get("score"),
            "reason": entry.get("reason", ""),
            "path": str(out_path),
        })

    overview.save(overview_path, "JPEG", quality=92)

    print(f"OVERVIEW_PATH={overview_path}")
    print(json.dumps(results, indent=2))


def main() -> None:
    parser = argparse.ArgumentParser(description="Insta-crop helper for DSLR photos.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_grid = sub.add_parser("grid", help="Generate coordinate-grid preview.")
    p_grid.add_argument("image", help="Path to source image.")
    p_grid.add_argument("--out", required=True, help="Output preview JPG path.")
    p_grid.add_argument("--max-side", type=int, default=1600, help="Max preview dimension.")
    p_grid.set_defaults(func=cmd_grid)

    p_crop = sub.add_parser("crop", help="Export crops and overview from JSON spec.")
    p_crop.add_argument("image", help="Path to source image.")
    p_crop.add_argument("--ratio", default="1:1", help="Default aspect ratio (e.g. 1:1, 4:5).")
    p_crop.add_argument(
        "--out-dir",
        default=None,
        help="Directory for output files (default: <image_dir>/<image_stem>_crops). Keeps original untouched.",
    )
    p_crop.add_argument("--spec", help="Inline JSON array of crop entries.")
    p_crop.add_argument("--spec-file", help="Path to JSON file containing crop entries.")
    p_crop.add_argument(
        "--format",
        default="jpg",
        choices=["jpg", "jpeg", "png", "webp"],
        help="Output image format (default: jpg).",
    )
    p_crop.add_argument(
        "--quality",
        type=int,
        default=95,
        help="Output quality 1-100 for JPEG/WEBP (default: 95).",
    )
    p_crop.add_argument(
        "--filename-template",
        default="{index:02d}_{name}",
        help="Filename template without extension (supports {index}, {name}, {ratio}, {stem}).",
    )
    p_crop.add_argument(
        "--metadata",
        default="strip",
        choices=["strip", "preserve"],
        help="Metadata handling: 'strip' removes EXIF/ICC (default), 'preserve' keeps source EXIF/ICC.",
    )
    p_crop.add_argument(
        "--resize-ig",
        type=int,
        default=0,
        help="Optional max short-side px (e.g. 1080 for Instagram export). 0 keeps full crop res.",
    )
    p_crop.set_defaults(func=cmd_crop)

    args = parser.parse_args()
    try:
        args.func(args)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
