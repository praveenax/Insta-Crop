---
name: insta-upscale
description: >-
  Upscale tight or low-resolution photo crops to crisp social-ready dimensions
  (default 1080px+ short side) using ONNX Runtime AI super-resolution with tiled
  inference when available, or automatic Pillow + NumPy edge-aware fallback.
---

# Insta Upscale

Turn small or tight crops from `insta-crop` (for example, `640×640` or `700×700`) into crisp, Instagram-ready images (`1080px+` short side) so platforms do not apply blurry client-side scaling.

## Prerequisites

- **Required:** Python 3.9+ with **Pillow** and **NumPy** (`python -m pip install Pillow numpy`).
- **Optional (for AI super-resolution):** **ONNX Runtime** (`python -m pip install onnxruntime`).
  - When `onnxruntime` is installed, `upscale.py` uses tiled AI super-resolution with either a local `--model` `.onnx` file or an auto-downloaded default model (`realesr-general-x4v3.onnx`, cached in `~/.cache/insta-upscale/`).
  - When `onnxruntime` is not installed (or `--no-download` is set without a cached/local model), `upscale.py` automatically falls back to multi-step **Lanczos resampling + edge-aware sharpening** via Pillow + NumPy.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/upscale.py`.

## Options

| Flag | Default | Description |
| :--- | :--- | :--- |
| `--min-short` | `1080` | Target minimum short-side pixels when `--scale` is omitted |
| `--scale` | `None` | Explicit scale multiplier (e.g. `2`, `4`); overrides `--min-short` |
| `--max-side` | `4096` | Caps the longest output dimension (`0` to disable) |
| `--backend` | `auto` | `auto` (ONNX if available, else Pillow), `onnx`, or `pillow` |
| `--model` | `None` | Path to a local `.onnx` super-resolution model |
| `--tile-size` | `256` | Tile size in input pixels for ONNX inference (`0` disables tiling) |
| `--tile-overlap` | `16` | Overlap in input pixels between ONNX tiles for seamless blending |
| `--no-download` | `false` | Skip auto-downloading ONNX weights if not cached |
| `--sharpen` | `1.0` | Edge-aware sharpening strength (`0.0–2.0`) |
| `--compare` | `None` | Optional path to save a side-by-side `BEFORE (RESIZED) \| AFTER` JPG |

## Workflow

1. **Check crop dimensions**
   If a crop from `insta-crop` has a short side below `1080px` (or below the user's target resolution), recommend or run `insta-upscale` before final posting or `insta-enhance`.

2. **Run the upscaler**
   ```bash
   python "<SKILL_DIR>/scripts/upscale.py" "<INPUT_IMAGE>" --out "<OUT_DIR>/upscaled.jpg" --compare "<OUT_DIR>/before_after.jpg"
   ```
   To use a specific local ONNX model or explicit 2× scale:
   ```bash
   python "<SKILL_DIR>/scripts/upscale.py" "<INPUT_IMAGE>" --scale 2 --model "<MODEL_PATH>" --out "<OUT_DIR>/upscaled.jpg"
   ```

3. **Verify visually**
   View `before_after.jpg` and `upscaled.jpg`. Check that:
   - Edges and textures look cleaner than the naive resized `BEFORE` side without halos or crunchy oversharpening.
   - Smooth areas (sky, bokeh, skin) remain natural without amplified noise.
   If the result looks oversharpened, re-run with a lower `--sharpen` (e.g. `0.5`).

4. **Present the results**
   Share clickable links to `upscaled.jpg` and `before_after.jpg`, and report the **backend used** (`onnx` or `pillow`), **original dimensions**, **output dimensions**, and **scale factor**.
