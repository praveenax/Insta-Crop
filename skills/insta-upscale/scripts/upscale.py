#!/usr/bin/env python3
"""Photo upscaling helper for the insta-upscale skill.

Uses ONNX Runtime with tiled super-resolution (auto-downloaded or local .onnx model)
when `onnxruntime` is installed, and automatically falls back to Pillow + NumPy
(Lanczos resampling + edge-aware detail sharpening) when it is unavailable.
"""

from __future__ import annotations

import argparse
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

DEFAULT_MODEL_NAME = "realesr-general-x4v3.onnx"
DEFAULT_MODEL_URL = (
    "https://huggingface.co/Heliosoph/realesrgan-onnx/resolve/main/realesr-general-x4v3.onnx"
)
DEFAULT_CACHE_DIR = Path.home() / ".cache" / "insta-upscale"

try:
    import onnxruntime as ort  # type: ignore
except ImportError:
    ort = None


def get_font(size: int) -> ImageFont.ImageFont:
    for path in (
        "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                pass
    return ImageFont.load_default()


def load_image(path: Path) -> Image.Image:
    if not path.exists():
        raise FileNotFoundError(f"Input image not found: {path}")
    with Image.open(path) as im:
        return ImageOps.exif_transpose(im).convert("RGB")


def check_output_paths(inputs, outputs) -> None:
    used = list(inputs)
    for out in outputs:
        if any(
            out.resolve() == other.resolve()
            or (out.exists() and other.exists() and out.samefile(other))
            for other in used
        ):
            raise ValueError(f"Output collides with an input or another output: {out}")
        used.append(out)


def compute_target_size(
    width: int,
    height: int,
    scale: float | None,
    min_short: int,
    max_side: int,
) -> tuple[int, int, float]:
    """Return (target_width, target_height, effective_scale)."""
    if scale is not None:
        if scale <= 0:
            raise ValueError(f"--scale must be > 0, got {scale}")
        eff_scale = scale
    else:
        short = min(width, height)
        eff_scale = 1.0 if short >= min_short else min_short / short

    out_w = max(1, round(width * eff_scale))
    out_h = max(1, round(height * eff_scale))
    longest = max(out_w, out_h)
    if max_side > 0 and longest > max_side:
        clamp = max_side / longest
        out_w = max(1, round(out_w * clamp))
        out_h = max(1, round(out_h * clamp))
        eff_scale = out_w / width

    return out_w, out_h, eff_scale


def resolve_cache_dir(cache_dir: str | None) -> Path:
    if cache_dir:
        return Path(cache_dir)
    env_dir = os.environ.get("INSTA_UPSCALE_CACHE")
    return Path(env_dir) if env_dir else DEFAULT_CACHE_DIR


def download_model(url: str, dest: Path) -> Path:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".onnx.tmp")
    print(f"Downloading ONNX super-resolution model to {dest} ...", file=sys.stderr)
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "insta-upscale/1.0"})
        with urllib.request.urlopen(req, timeout=120) as resp, open(tmp, "wb") as fh:
            while True:
                chunk = resp.read(1024 * 256)
                if not chunk:
                    break
                fh.write(chunk)
        tmp.replace(dest)
    except Exception:
        if tmp.exists():
            tmp.unlink()
        raise
    return dest


def resolve_onnx_model(
    model_path: str | None,
    model_url: str,
    cache_dir: Path,
    allow_download: bool,
) -> Path:
    if model_path:
        path = Path(model_path)
        if not path.is_file():
            raise FileNotFoundError(f"ONNX model file not found: {path}")
        return path

    cached = cache_dir / DEFAULT_MODEL_NAME
    if cached.is_file():
        return cached
    if not allow_download:
        raise RuntimeError(
            f"ONNX model not found at {cached} and --no-download is set."
        )
    return download_model(model_url, cached)


def _detect_model_scale(session, input_name: str, explicit_scale: int | None) -> int:
    if explicit_scale is not None:
        if explicit_scale < 1:
            raise ValueError(f"--model-scale must be >= 1, got {explicit_scale}")
        return explicit_scale
    probe = np.zeros((1, 3, 16, 16), dtype=np.float32)
    out = session.run(None, {input_name: probe})[0]
    out_h = out.shape[2]
    if out_h >= 16 and out_h % 16 == 0:
        return out_h // 16
    return 4


def _tile_weights(h: int, w: int, overlap: int) -> np.ndarray:
    """Create a 2D feathering weight map (H, W, 1) to blend overlapping tiles seamlessly."""
    wy = np.ones(h, dtype=np.float32)
    wx = np.ones(w, dtype=np.float32)
    if overlap > 0:
        ramp_y = np.linspace(0.05, 1.0, min(overlap, h // 2), dtype=np.float32)
        if ramp_y.size > 0:
            wy[: ramp_y.size] = ramp_y
            wy[-ramp_y.size :] = ramp_y[::-1]
        ramp_x = np.linspace(0.05, 1.0, min(overlap, w // 2), dtype=np.float32)
        if ramp_x.size > 0:
            wx[: ramp_x.size] = ramp_x
            wx[-ramp_x.size :] = ramp_x[::-1]
    return (wy[:, None] * wx[None, :])[..., None]


def upscale_onnx(
    im: Image.Image,
    target_w: int,
    target_h: int,
    model_path: Path,
    model_scale: int | None = None,
    tile_size: int = 256,
    tile_overlap: int = 16,
    sharpen: float = 0.0,
) -> Image.Image:
    if ort is None:
        raise RuntimeError("onnxruntime is not installed.")

    providers = ort.get_available_providers()
    preferred = [
        p
        for p in ("DmlExecutionProvider", "CUDAExecutionProvider", "CoreMLExecutionProvider", "CPUExecutionProvider")
        if p in providers
    ] or providers
    session = ort.InferenceSession(str(model_path), providers=preferred)
    input_name = session.get_inputs()[0].name
    native_scale = _detect_model_scale(session, input_name, model_scale)

    arr = np.asarray(im, dtype=np.float32) / 255.0
    in_h, in_w, _ = arr.shape
    out_h, out_w = in_h * native_scale, in_w * native_scale

    if tile_size <= 0 or (in_w <= tile_size and in_h <= tile_size):
        tensor = arr.transpose(2, 0, 1)[None, ...]
        pred = session.run(None, {input_name: tensor})[0][0]
        canvas = np.clip(pred.transpose(1, 2, 0), 0.0, 1.0)
    else:
        overlap = max(0, min(tile_overlap, tile_size // 4))
        stride = max(1, tile_size - overlap)
        canvas = np.zeros((out_h, out_w, 3), dtype=np.float32)
        weight_acc = np.zeros((out_h, out_w, 1), dtype=np.float32)

        y_starts = list(range(0, max(1, in_h - tile_size + 1), stride))
        if y_starts[-1] + tile_size < in_h:
            y_starts.append(max(0, in_h - tile_size))
        x_starts = list(range(0, max(1, in_w - tile_size + 1), stride))
        if x_starts[-1] + tile_size < in_w:
            x_starts.append(max(0, in_w - tile_size))

        for y0 in y_starts:
            y1 = min(in_h, y0 + tile_size)
            for x0 in x_starts:
                x1 = min(in_w, x0 + tile_size)
                tile = arr[y0:y1, x0:x1]
                tensor = tile.transpose(2, 0, 1)[None, ...]
                pred = session.run(None, {input_name: tensor})[0][0]
                pred_hwc = np.clip(pred.transpose(1, 2, 0), 0.0, 1.0)

                oy0, oy1 = y0 * native_scale, y1 * native_scale
                ox0, ox1 = x0 * native_scale, x1 * native_scale
                w_mask = _tile_weights(oy1 - oy0, ox1 - ox0, overlap * native_scale)
                canvas[oy0:oy1, ox0:ox1] += pred_hwc * w_mask
                weight_acc[oy0:oy1, ox0:ox1] += w_mask

        canvas /= np.maximum(weight_acc, 1e-6)

    result = Image.fromarray((canvas * 255.0).round().astype(np.uint8))
    if result.size != (target_w, target_h):
        result = result.resize((target_w, target_h), Image.Resampling.LANCZOS)
    if sharpen > 0:
        result = edge_aware_sharpen(result, sharpen * 0.35)
    return result


def edge_aware_sharpen(im: Image.Image, strength: float) -> Image.Image:
    """Sharpen edges and textures while keeping smooth bokeh/sky areas clean."""
    if strength <= 0:
        return im.copy()
    strength = max(0.0, min(2.0, strength))

    arr = np.asarray(im, dtype=np.float32)
    blurred = np.asarray(im.filter(ImageFilter.GaussianBlur(radius=1.15)), dtype=np.float32)
    detail = arr - blurred

    # Luminance gradient mask suppresses noise amplification in flat regions.
    luma = arr[..., 0] * 0.299 + arr[..., 1] * 0.587 + arr[..., 2] * 0.114
    gx = np.abs(np.diff(luma, axis=1, prepend=luma[:, :1]))
    gy = np.abs(np.diff(luma, axis=0, prepend=luma[:1, :]))
    edge_mag = np.sqrt(gx * gx + gy * gy)
    edge_mask = np.clip((edge_mag - 1.5) / 14.0, 0.15, 1.0)[..., None]

    # Mild micro-contrast + edge-weighted detail boost.
    sharpened = arr + detail * (0.75 * strength) * edge_mask
    return Image.fromarray(np.clip(sharpened, 0.0, 255.0).round().astype(np.uint8))


def upscale_pillow(
    im: Image.Image,
    target_w: int,
    target_h: int,
    sharpen: float = 1.0,
) -> Image.Image:
    """Multi-step Lanczos upscaling with edge-aware detail sharpening."""
    cur = im
    cur_w, cur_h = cur.size
    if (cur_w, cur_h) != (target_w, target_h):
        # Step in <=2x increments when enlarging significantly to preserve crispness.
        while cur_w * 2 < target_w and cur_h * 2 < target_h:
            cur_w *= 2
            cur_h *= 2
            cur = cur.resize((cur_w, cur_h), Image.Resampling.LANCZOS)
            if sharpen > 0:
                cur = edge_aware_sharpen(cur, sharpen * 0.35)
        cur = cur.resize((target_w, target_h), Image.Resampling.LANCZOS)
    return edge_aware_sharpen(cur, sharpen)


def upscale_image(
    im: Image.Image,
    scale: float | None = None,
    min_short: int = 1080,
    max_side: int = 4096,
    backend: str = "auto",
    model_path: str | None = None,
    model_url: str = DEFAULT_MODEL_URL,
    model_scale: int | None = None,
    cache_dir: str | None = None,
    allow_download: bool = True,
    tile_size: int = 256,
    tile_overlap: int = 16,
    sharpen: float = 1.0,
) -> tuple[Image.Image, str, float]:
    """Upscale image using ONNX Runtime (if available) or Pillow + NumPy fallback."""
    in_w, in_h = im.size
    target_w, target_h, eff_scale = compute_target_size(
        in_w, in_h, scale, min_short, max_side
    )

    if (target_w, target_h) == (in_w, in_h):
        out = edge_aware_sharpen(im, sharpen * 0.35) if sharpen > 0 else im.copy()
        return out, "none", 1.0

    if backend not in ("auto", "onnx", "pillow"):
        raise ValueError(f"Unsupported backend: {backend}")

    if backend in ("auto", "onnx"):
        if ort is not None:
            try:
                resolved = resolve_onnx_model(
                    model_path, model_url, resolve_cache_dir(cache_dir), allow_download
                )
                out = upscale_onnx(
                    im,
                    target_w,
                    target_h,
                    resolved,
                    model_scale=model_scale,
                    tile_size=tile_size,
                    tile_overlap=tile_overlap,
                    sharpen=sharpen,
                )
                return out, "onnx", eff_scale
            except Exception as exc:
                if backend == "onnx":
                    raise
                print(
                    f"WARNING: ONNX backend unavailable ({exc}); falling back to pillow.",
                    file=sys.stderr,
                )
        elif backend == "onnx":
            raise RuntimeError(
                "Requested --backend onnx, but onnxruntime is not installed. "
                "Install it with: python -m pip install onnxruntime"
            )

    out = upscale_pillow(im, target_w, target_h, sharpen=sharpen)
    return out, "pillow", eff_scale


def save_comparison(
    before: Image.Image,
    after: Image.Image,
    out_path: Path,
    backend: str,
) -> None:
    W, H = after.size
    before_scaled = before.resize((W, H), Image.Resampling.BILINEAR) if before.size != (W, H) else before
    gap = max(8, round(W * 0.01))
    comp = Image.new("RGB", (W * 2 + gap, H), (20, 20, 20))
    comp.paste(before_scaled, (0, 0))
    comp.paste(after, (W + gap, 0))
    draw = ImageDraw.Draw(comp)
    font = get_font(max(18, round(min(W, H) * 0.032)))
    pad = max(12, round(min(W, H) * 0.018))

    after_label = f"AFTER ({backend.upper()})" if backend != "none" else "AFTER"
    for label, x0, color in (
        ("BEFORE (RESIZED)", pad, (235, 235, 235)),
        (after_label, W + gap + pad, (255, 190, 80)),
    ):
        bbox = draw.textbbox((0, 0), label, font=font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.rectangle([x0, pad, x0 + tw + 24, pad + th + 16], fill=(0, 0, 0))
        draw.text((x0 + 12, pad + 6), label, fill=color, font=font)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    comp.save(out_path, "JPEG", quality=93)


def save_image(im: Image.Image, out_path: Path, quality: int = 95) -> None:
    ext = out_path.suffix.lower()
    if ext == ".png":
        im.save(out_path, "PNG", optimize=True)
    elif ext == ".webp":
        im.save(out_path, "WEBP", quality=quality)
    else:
        im.save(out_path, "JPEG", quality=quality, subsampling=0)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Upscale cropped or low-resolution photos (ONNX Runtime with Pillow+NumPy fallback)."
    )
    parser.add_argument("image", help="Path to source image.")
    parser.add_argument("--out", required=True, help="Output upscaled image path.")
    parser.add_argument(
        "--scale",
        type=float,
        default=None,
        help="Explicit scale factor (e.g., 2 or 4). Overrides --min-short.",
    )
    parser.add_argument(
        "--min-short",
        type=int,
        default=1080,
        help="Minimum short-side pixels when --scale is omitted (default: 1080).",
    )
    parser.add_argument(
        "--max-side",
        type=int,
        default=4096,
        help="Maximum allowed longest side in pixels (default: 4096, 0 to disable).",
    )
    parser.add_argument(
        "--backend",
        choices=("auto", "onnx", "pillow"),
        default="auto",
        help="Upscaling backend (default: auto).",
    )
    parser.add_argument("--model", help="Path to a local .onnx super-resolution model.")
    parser.add_argument(
        "--model-url",
        default=DEFAULT_MODEL_URL,
        help="URL to download default .onnx model when --model is omitted.",
    )
    parser.add_argument(
        "--model-scale",
        type=int,
        default=None,
        help="Native scale factor of the ONNX model (auto-detected if omitted).",
    )
    parser.add_argument(
        "--cache-dir",
        default=None,
        help="Directory for cached/auto-downloaded ONNX models.",
    )
    parser.add_argument(
        "--no-download",
        action="store_true",
        help="Disable auto-downloading ONNX weights if not already cached.",
    )
    parser.add_argument(
        "--tile-size",
        type=int,
        default=256,
        help="ONNX tile size in input pixels (default: 256, 0 to disable tiling).",
    )
    parser.add_argument(
        "--tile-overlap",
        type=int,
        default=16,
        help="Overlap in input pixels between ONNX tiles (default: 16).",
    )
    parser.add_argument(
        "--sharpen",
        type=float,
        default=1.0,
        help="Edge-aware sharpening strength from 0.0 to 2.0 (default: 1.0).",
    )
    parser.add_argument(
        "--quality",
        type=int,
        default=95,
        help="JPEG/WEBP output quality 1-100 (default: 95).",
    )
    parser.add_argument("--compare", help="Optional path to save side-by-side BEFORE/AFTER JPG.")
    args = parser.parse_args()

    try:
        src = Path(args.image)
        out = Path(args.out)
        check_output_paths([src], [out] + ([Path(args.compare)] if args.compare else []))
        out.parent.mkdir(parents=True, exist_ok=True)

        im = load_image(src)
        upscaled, used_backend, eff_scale = upscale_image(
            im,
            scale=args.scale,
            min_short=args.min_short,
            max_side=args.max_side,
            backend=args.backend,
            model_path=args.model,
            model_url=args.model_url,
            model_scale=args.model_scale,
            cache_dir=args.cache_dir,
            allow_download=not args.no_download,
            tile_size=args.tile_size,
            tile_overlap=args.tile_overlap,
            sharpen=args.sharpen,
        )
        save_image(upscaled, out, quality=max(1, min(100, args.quality)))

        print(f"UPSCALED_PATH={out}")
        print(f"BACKEND={used_backend}")
        print(f"ORIGINAL_SIZE={im.size[0]}x{im.size[1]}")
        print(f"OUTPUT_SIZE={upscaled.size[0]}x{upscaled.size[1]}")
        print(f"SCALE={eff_scale:.3f}")

        if args.compare:
            cmp_path = Path(args.compare)
            save_comparison(im, upscaled, cmp_path, used_backend)
            print(f"COMPARE_PATH={cmp_path}")
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
