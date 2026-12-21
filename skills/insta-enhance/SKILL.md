---
name: insta-enhance
description: >-
  Applies tasteful, Lightroom-style color, contrast, dehaze, highlight roll-off,
  clarity, and sharpening adjustments to photos using scene-aware presets
  (auto, wildlife, landscape, portrait, urban, bw) and generates a side-by-side
  BEFORE/AFTER comparison for visual verification.
---

# Insta Enhance

Give flat, hazy, or unedited DSLR photos (or crops from `insta-crop`) a clean, natural Lightroom-style grade without losing detail.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`python -m pip install Pillow numpy`).

If a dependency is missing, use the same Python interpreter as the helper and install the listed packages in an approved environment.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/enhance.py`.

## Presets

| Preset | Best for |
| :--- | :--- |
| `auto` | Safe balanced default: light dehaze, contrast, vibrance, clarity, sharpening |
| `wildlife` | Hazy telephoto shots: deeper shadows, calm foreground greens, warm amber coat pop, subtle vignette |
| `landscape` | Mountains, clouds, skies: highlight roll-off, richer blues & greens, crisp detail |
| `portrait` | People & travel portraits: soft highlight roll-off, gentle warmth, subtle sharpening |
| `urban` | Architecture, street, cityscapes: punchier contrast, cooler shadows, crisp clarity |
| `bw` | Fine-art monochrome: deep blacks, S-curve contrast, crisp clarity |

## Workflow

1. **Inspect the photo** using the available image viewer. Pick a preset based on issues such as haze, flat contrast, bright highlights, or muted colors. Highlight roll-off cannot recover clipped detail. Strength ranges from `0.0–1.5` (default `1.0`); start around `0.6–1.2`. `0` leaves the decoded pixels unchanged before JPEG export; intermediate strengths blend all adjustments, including monochrome. Strength above `1.0` can clip tones.

2. **Run the enhancer** with a side-by-side comparison:
   ```bash
   python "<SKILL_DIR>/scripts/enhance.py" "<INPUT_IMAGE>" --preset wildlife --strength 1.0 --out "<OUT_DIR>/enhanced.jpg" --compare "<OUT_DIR>/before_after.jpg"
   ```

3. **Verify visually**
   View `before_after.jpg` (and `enhanced.jpg` if needed). Check that:
   - Shadows aren't crushed into pure featureless black.
   - Highlights and bright foliage/skies look natural, not washed out or crunchy.
   - Skin tones, fur, or architecture look realistic and not over-saturated.

   If the look feels too strong or too subtle, re-run with a lower/higher `--strength` (e.g., `0.7` or `1.2`) or a different preset.

4. **Present the results**
   Share clickable links to both `enhanced.jpg` and `before_after.jpg`, briefly summarize what the preset adjusted (dehaze, highlights, contrast, color grade, clarity/sharpening), and offer to dial strength up/down or try another preset.
