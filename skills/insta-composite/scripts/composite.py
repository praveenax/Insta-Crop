#!/usr/bin/env python3
"""Multi-photo editorial poster & collage generator for the insta-composite skill.

Layouts (5):
  hero_strip  1 large hero frame + 2-4 smaller detail tiles + editorial header/footer
  grid        Clean Swiss/gallery multi-tile grid (auto-adapts to 2-6 images)
  magazine    Asymmetric editorial spread (tall feature + stacked side frames)
  filmstrip   Dark 35mm contact-sheet / filmstrip with frame numbers & mono notes
  scrapbook   Tactile tilted photo cards with crisp borders & soft drop shadows
"""

from __future__ import annotations

import argparse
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


def pick_font(kind: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    pools = {
        "sans_bold": [
            "C:/Windows/Fonts/arialbd.ttf",
            "C:/Windows/Fonts/bahnschrift.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "DejaVuSans-Bold.ttf",
        ],
        "sans": [
            "C:/Windows/Fonts/arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "DejaVuSans.ttf",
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
    for p in pools.get(kind, pools["sans"]):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue

    return ImageFont.load_default(size=size)


def fit_cover(im: Image.Image, target_w: int, target_h: int) -> Image.Image:
    sw, sh = im.size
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
    return im.crop(box).resize((target_w, target_h), Image.Resampling.LANCZOS)


def extract_accent(im: Image.Image) -> tuple[int, int, int]:
    small = im.resize((64, 64), Image.Resampling.BILINEAR)
    arr = np.asarray(small, dtype=np.float32).reshape(-1, 3) / 255.0
    mx, mn = arr.max(axis=1), arr.min(axis=1)
    sat = np.divide(mx - mn, mx, out=np.zeros_like(mx), where=mx > 1e-5)
    score = sat * (1.0 - np.abs(mx - 0.58))
    idx = int(np.argmax(score))
    if score[idx] < 0.10:
        return (217, 56, 41)
    rgb = (arr[idx] * 255.0).round().astype(int)
    return int(rgb[0]), int(rgb[1]), int(rgb[2])


def parse_hex_color(hex_str: str) -> tuple[int, int, int]:
    s = hex_str.strip().lstrip("#")
    if len(s) != 6:
        raise ValueError(f"Invalid hex color '{hex_str}'. Use #RRGGBB.")
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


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


def draw_tracked_text(draw, xy, text, font, fill, tracking=0, align="left"):
    if tracking == 0:
        if align == "right":
            tw = draw.textlength(text, font=font)
            draw.text((round(xy[0] - tw), xy[1]), text, font=font, fill=fill)
        elif align == "center":
            tw = draw.textlength(text, font=font)
            draw.text((round(xy[0] - tw / 2), xy[1]), text, font=font, fill=fill)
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


def add_subtle_grain(im: Image.Image, amount: float) -> Image.Image:
    if amount <= 0:
        return im
    rng = np.random.default_rng(42)
    arr = np.asarray(im, dtype=np.float32)
    noise = rng.normal(0.0, 5.0 * amount, size=(arr.shape[0], arr.shape[1], 1)).astype(np.float32)
    return Image.fromarray(np.clip(arr + noise, 0.0, 255.0).astype(np.uint8))


def draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark):
    fg = (242, 240, 234) if dark else (22, 22, 24)
    muted = (160, 158, 152) if dark else (105, 102, 98)
    rule_c = (55, 55, 60) if dark else (208, 204, 196)
    draw = ImageDraw.Draw(canvas)
    pad = round(W * 0.055)

    f_tag = pick_font("mono_bold", round(W * 0.019))
    f_title = pick_font("sans_bold", round(W * 0.048))
    f_sub = pick_font("serif_italic", round(W * 0.023))

    left_tag = fit_font(draw, tag.upper(), f_tag, W // 2 - pad, tracking=2)
    draw_tracked_text(draw, (pad, pad), tag.upper(), left_tag, accent, tracking=2)
    draw_tracked_text(draw, (W - pad, pad), "COMPOSITE // SERIES", f_tag, muted, tracking=2, align="right")

    ry = pad + round(W * 0.034)
    draw.line([(pad, ry), (W - pad, ry)], fill=rule_c, width=1)
    draw.text((pad, ry + round(W * 0.014)), title.upper(), font=fit_font(draw, title.upper(), f_title, W - 2 * pad), fill=fg)

    top_end = ry + round(W * 0.075)
    bot_start = H - pad - round(W * 0.042)
    draw.line([(pad, bot_start - round(W * 0.014)), (W - pad, bot_start - round(W * 0.014))], fill=rule_c, width=1)
    draw.text((pad, bot_start), subtitle, font=fit_font(draw, subtitle, f_sub, W - 2 * pad), fill=muted)
    return pad, top_end, bot_start - round(W * 0.028)


def layout_grid(photos, W, H, title, subtitle, tag, accent, dark):
    bg = (18, 18, 20) if dark else (246, 243, 236)
    canvas = Image.new("RGB", (W, H), bg)
    pad, top_y, bot_y = draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark)
    gap = round(W * 0.016)
    aw, ah = W - 2 * pad, bot_y - top_y
    n = len(photos)

    if n == 2:
        cols, rows = (2, 1) if W >= H else (1, 2)
    elif n == 3:
        cols, rows = (3, 1) if W >= H else (1, 3)
    elif n == 4:
        cols, rows = 2, 2
    else:
        cols, rows = (3, 2) if W >= H else (2, 3)

    cw = (aw - gap * (cols - 1)) // cols
    ch = (ah - gap * (rows - 1)) // rows
    for idx, im in enumerate(photos[: cols * rows]):
        r, c = divmod(idx, cols)
        x0 = pad + c * (cw + gap)
        y0 = top_y + r * (ch + gap)
        canvas.paste(fit_cover(im, cw, ch), (x0, y0))
    return canvas


def layout_hero_strip(photos, W, H, title, subtitle, tag, accent, dark):
    bg = (18, 18, 20) if dark else (246, 243, 236)
    canvas = Image.new("RGB", (W, H), bg)
    pad, top_y, bot_y = draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark)
    gap = round(W * 0.016)
    aw, ah = W - 2 * pad, bot_y - top_y

    if len(photos) == 1:
        canvas.paste(fit_cover(photos[0], aw, ah), (pad, top_y))
        return canvas

    hero_h = round(ah * 0.66)
    strip_h = ah - hero_h - gap
    canvas.paste(fit_cover(photos[0], aw, hero_h), (pad, top_y))

    rest = photos[1:]
    tw = (aw - gap * (len(rest) - 1)) // len(rest)
    sy = top_y + hero_h + gap
    for i, im in enumerate(rest):
        canvas.paste(fit_cover(im, tw, strip_h), (pad + i * (tw + gap), sy))
    return canvas


def layout_magazine(photos, W, H, title, subtitle, tag, accent, dark):
    bg = (18, 18, 20) if dark else (248, 246, 240)
    canvas = Image.new("RGB", (W, H), bg)
    pad, top_y, bot_y = draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark)
    gap = round(W * 0.016)
    aw, ah = W - 2 * pad, bot_y - top_y

    if len(photos) == 1:
        canvas.paste(fit_cover(photos[0], aw, ah), (pad, top_y))
        return canvas

    left_w = round(aw * 0.57)
    right_w = aw - left_w - gap
    canvas.paste(fit_cover(photos[0], left_w, ah), (pad, top_y))

    rest = photos[1:]
    rh = (ah - gap * (len(rest) - 1)) // len(rest)
    rx = pad + left_w + gap
    for i, im in enumerate(rest):
        canvas.paste(fit_cover(im, right_w, rh), (rx, top_y + i * (rh + gap)))
    return canvas


def layout_filmstrip(photos, W, H, title, subtitle, tag, accent, dark):
    canvas = Image.new("RGB", (W, H), (14, 14, 16))
    pad, top_y, bot_y = draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark=True)
    gap = round(W * 0.018)
    aw, ah = W - 2 * pad, bot_y - top_y

    draw = ImageDraw.Draw(canvas)
    f_num = pick_font("mono_bold", round(W * 0.016))
    n = len(photos)
    if H > W * 1.5:
        # Vertical filmstrip stack for 9:16 Stories
        fh = (ah - gap * (n - 1)) // n
        for i, im in enumerate(photos[:n]):
            y0 = top_y + i * (fh + gap)
            canvas.paste(fit_cover(im, aw, fh), (pad, y0))
            draw.rectangle([pad + 8, y0 + 8, pad + 56, y0 + 30], fill=(0, 0, 0))
            draw.text((pad + 14, y0 + 10), f"{i + 1:02d}A", font=f_num, fill=(255, 165, 65))
    else:
        cols, rows = (2, 2) if n >= 3 else (n, 1)
        cw = (aw - gap * (cols - 1)) // cols
        ch = (ah - gap * (rows - 1)) // rows
        for i, im in enumerate(photos[: cols * rows]):
            r, c = divmod(i, cols)
            x0, y0 = pad + c * (cw + gap), top_y + r * (ch + gap)
            canvas.paste(fit_cover(im, cw, ch), (x0, y0))
            draw.rectangle([x0 + 8, y0 + 8, x0 + 56, y0 + 30], fill=(0, 0, 0))
            draw.text((x0 + 14, y0 + 10), f"{i + 1:02d}A", font=f_num, fill=(255, 165, 65))
    return canvas


def layout_scrapbook(photos, W, H, title, subtitle, tag, accent, dark):
    bg = (24, 24, 26) if dark else (244, 239, 229)
    canvas = Image.new("RGB", (W, H), bg)
    pad, top_y, bot_y = draw_header_footer(canvas, W, H, title, subtitle, tag, accent, dark)
    aw, ah = W - 2 * pad, bot_y - top_y
    n = len(photos)
    cols, rows = (2, 2) if n >= 3 else (n, 1)
    cell_w, cell_h = aw // cols, ah // rows
    card_w, card_h = round(cell_w * 0.86), round(cell_h * 0.86)
    border = max(8, round(W * 0.012))
    angles = (-3.5, 2.8, 2.2, -3.0)

    rgba_canvas = canvas.convert("RGBA")
    for idx, im in enumerate(photos[:n]):
        r, c = divmod(idx, cols)
        fitted = fit_cover(im, card_w - 2 * border, card_h - 2 * border)
        card = Image.new("RGBA", (card_w, card_h), (252, 250, 246, 255))
        card.paste(fitted, (border, border))

        # Soft drop shadow
        sh = Image.new("RGBA", (card_w + 18, card_h + 18), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(sh)
        sdraw.rectangle([9, 9, card_w + 9, card_h + 9], fill=(0, 0, 0, 65))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=7))
        sh.paste(card, (6, 4), card)

        rot = sh.rotate(angles[idx % len(angles)], expand=True, resample=Image.Resampling.BICUBIC)
        cx = pad + c * cell_w + cell_w // 2 - rot.width // 2
        cy = top_y + r * cell_h + cell_h // 2 - rot.height // 2
        rgba_canvas.paste(rot, (cx, cy), rot)
    return rgba_canvas.convert("RGB")


LAYOUTS = {
    "hero_strip": layout_hero_strip,
    "grid": layout_grid,
    "magazine": layout_magazine,
    "filmstrip": layout_filmstrip,
    "scrapbook": layout_scrapbook,
}


LAYOUT_CAPACITY = {"hero_strip": 5, "grid": 6, "magazine": 4, "filmstrip": 4, "scrapbook": 4}


def check_output_paths(inputs, outputs):
    used = list(inputs)
    for out in outputs:
        if any(out.resolve() == other.resolve() or
               (out.exists() and other.exists() and out.samefile(other)) for other in used):
            raise ValueError(f"Output collides with an input or another output: {out}")
        used.append(out)


def main() -> None:
    parser = argparse.ArgumentParser(description="Combine multiple photos into one editorial poster.")
    parser.add_argument("--images", nargs="+", required=True, help="2 to 6 input image paths.")
    parser.add_argument("--out", required=True, help="Output JPG path.")
    parser.add_argument("--layout", choices=sorted(LAYOUTS.keys()), default="hero_strip", help="Composite layout.")
    parser.add_argument("--ratio", choices=("1:1", "4:5", "9:16"), default="4:5", help="Instagram aspect ratio.")
    parser.add_argument("--theme", choices=("light", "dark"), default="light", help="Canvas theme.")
    parser.add_argument("--title", default="VISUAL STORY", help="Header title.")
    parser.add_argument("--subtitle", default="Selected frames from a single shoot.", help="Footer subtitle.")
    parser.add_argument("--tag", default="SERIES // 01", help="Top-left tag.")
    parser.add_argument("--accent", default="auto", help="Accent color (#RRGGBB) or 'auto'.")
    parser.add_argument("--grain", type=float, default=0.25, help="Subtle paper/film grain (0.0-1.0).")
    args = parser.parse_args()

    try:
        capacity = LAYOUT_CAPACITY[args.layout]
        if not 2 <= len(args.images) <= capacity:
            raise ValueError(
                f"{args.layout} accepts 2–{capacity} images (got {len(args.images)}). "
                "Use grid for up to 6 images or select fewer inputs."
            )
        sources = [Path(p) for p in args.images]
        out = Path(args.out)
        check_output_paths(sources, [out])
        photos = [load_image(p) for p in sources]
        W = 1080
        H = {"1:1": 1080, "4:5": 1350, "9:16": 1920}[args.ratio]
        accent = extract_accent(photos[0]) if args.accent == "auto" else parse_hex_color(args.accent)

        result = LAYOUTS[args.layout](
            photos=photos,
            W=W,
            H=H,
            title=args.title,
            subtitle=args.subtitle,
            tag=args.tag,
            accent=accent,
            dark=(args.theme == "dark"),
        )
        result = add_subtle_grain(result, max(0.0, min(1.0, args.grain)))
        out.parent.mkdir(parents=True, exist_ok=True)
        result.save(out, "JPEG", quality=95, subsampling=0)
        print(f"COMPOSITE_PATH={out}")
        print(f"LAYOUT={args.layout} IMAGES={len(photos)} SIZE={W}x{H}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
