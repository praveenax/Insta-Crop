---
name: insta-filters
description: >-
  Apply a named color or film look to a photo, including selective Color Pop
  with a feathered foreground mask. Use for creative grading, not basic tonal correction.
---

# Insta Filters

Choose the best Instagram color grade for a photo and apply it to the **whole image**, the foreground region, or the background region.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`python -m pip install Pillow numpy`).

If a dependency is missing, use the same Python interpreter as the helper and install the listed packages in an approved environment.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/filters.py`.

## Filter Catalog (10)

| Filter | Mood & Best For |
| :--- | :--- |
| `golden_hour` | Warm honeyed highlights, soft glow — portraits, beaches, sunsets |
| `teal_orange` | Blockbuster teal shadows + amber highlights — travel, skylines, action |
| `kodak_portra` | Creamy pastel film, lifted blacks, natural skin tones — lifestyle & portraits |
| `moody_dark` | Deep desaturated greens/blues, rich blacks — forests, storms, wildlife |
| `fuji_velvia` | Punchy slide-film color pop — birds, flowers, reefs, vibrant landscapes |
| `nordic_cool` | Crisp desaturated slate & cool blues — overcast minimalism & architecture |
| `vintage_fade` | Soft matte analog fade — retro street, candid, cozy scenes |
| `cyber_neon` | Magenta shadows + cyan highlights — night street, neon, urban |
| `monochrome_noir` | Deep silver-gelatin B&W — dramatic architecture, portraits, or B&W backgrounds |
| `warm_latte` | Cozy café beige-warmth — food, interiors, warm travel |

## Target Modes (`--target`)

- `whole` — grade the entire image uniformly.
- `subject` — grade the estimated foreground region around the hero subject.
- `background` — grade the estimated background (e.g., `--filter monochrome_noir --target background` for a **Color Pop** effect that retains color in the foreground region).

For `subject` and `background`, provide `--subject x,y,w,h`: normalized top-left and size in `0..1`, measured on the EXIF-oriented input. Use a coordinate-grid preview if needed. The mask is a feathered ellipse refined by background color, not silhouette segmentation. Inspect edges, especially for hair, limbs, or busy backgrounds; tune the box or `--feather` (default `18`, scaled by image size). CLI defaults: `kodak_portra`, `whole`, strength `1.0` (range `0.0–1.5`).

## Workflow

1. **Inspect the photo** using the available image viewer to pick the best-matching filter(s) and decide whether `--target whole`, `subject`, or `background` fits best.
2. **Apply the filter** with `--compare`:
   ```bash
   python "<SKILL_DIR>/scripts/filters.py" "<INPUT_IMAGE>" --filter monochrome_noir --target background --subject "0.18,0.22,0.52,0.68" --strength 1.0 --out "<OUT_DIR>/filtered.jpg" --compare "<OUT_DIR>/before_after.jpg"
   ```
3. **Verify visually** using the available image viewer on `before_after.jpg` to check color balance and smooth subject/background transitions.
4. **Present the result** with clickable links, filter/target explanation, and offer to try another filter or `--strength`.
