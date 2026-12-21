---
name: insta-touchup
description: >-
  Applies subject-preserving directional motion blur (level 0 to 5) to the
  background behind the main subject for dynamic panning and speed-of-motion
  effects, with a side-by-side BEFORE/AFTER comparison for visual verification.
---

# Insta Touchup

Add realistic panning motion blur (`--level 0` to `5`) to the background while aiming to preserve the main subject.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`python -m pip install Pillow numpy`).

If a dependency is missing, use the same Python interpreter as the helper and install the listed packages in an approved environment.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/touchup.py`.

## Blur Levels

| Level | Effect |
| :---: | :--- |
| `0` | No blur (JPEG re-export) |
| `1` | Subtle panning feel |
| `2` | Light dynamic motion |
| `3` | **(Default)** Balanced panning shot |
| `4` | Strong speed blur |
| `5` | Dramatic whip-pan |

The mask is a feathered ellipse guided by background color, not silhouette segmentation. Use a coordinate-grid preview if needed to locate the subject. A missing box uses the center; pass a box for off-center subjects. Inspect fine edges and tune `--feather` (default `18`, scaled by image size) or lower the blur level if it bleeds.

## Workflow

1. **Inspect the photo** using the available image viewer to locate the main subject's normalized bounding box (`x,y,w,h` in `0.0–1.0`) and its direction of motion (`--angle 0` for horizontal panning, `-25` for diagonal flight, `90` for vertical, etc.).

2. **Run touchup** with a side-by-side comparison:
   ```bash
   python "<SKILL_DIR>/scripts/touchup.py" "<INPUT_IMAGE>" --level 3 --angle 0 --subject "0.18,0.28,0.50,0.62" --out "<OUT_DIR>/touchup.jpg" --compare "<OUT_DIR>/before_after.jpg"
   ```

3. **Verify visually**
   View `before_after.jpg` to check:
   - Subject detail is retained where intended, with no obvious blur spill at the edges. Check the exported image at useful magnification before making sharpness claims.
   - The transition between subject and blurred background looks smooth (adjust `--feather` or `--subject` if needed).
   - The blur level fits the scene (dial `--level` between `1` and `5`).

4. **Present the results**
   Share clickable links to both `touchup.jpg` and `before_after.jpg`, state the blur level (`0–5`) and direction angle used, and offer to adjust intensity or angle.
