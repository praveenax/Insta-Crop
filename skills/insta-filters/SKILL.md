---
name: insta-filters
description: >-
  Applies 10 curated Instagram-style color and film grades (golden_hour,
  teal_orange, kodak_portra, moody_dark, fuji_velvia, nordic_cool,
  vintage_fade, cyber_neon, monochrome_noir, warm_latte) to the whole photo,
  only the main subject, or only the background (Color Pop isolation).
---

# Insta Filters

Choose the best Instagram color grade for a photo and apply it to the **whole image**, **only the subject**, or **only the background**.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`pip install Pillow numpy`).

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
- `subject` — grade **only** the hero subject (`--subject x,y,w,h`) while keeping the background untouched.
- `background` — grade **only** the background (e.g., `--filter monochrome_noir --target background` for a **Color Pop** effect where your subject stays full-color!).

## Workflow

1. **Inspect the photo** with `read_file` to pick the best-matching filter(s) and decide whether `--target whole`, `subject`, or `background` fits best.
2. **Apply the filter** with `--compare`:
   ```bash
   python "<SKILL_DIR>/scripts/filters.py" "<INPUT_IMAGE>" \
     --filter monochrome_noir --target background \
     --subject "0.18,0.22,0.52,0.68" --strength 1.0 \
     --out "<OUT_DIR>/filtered.jpg" --compare "<OUT_DIR>/before_after.jpg"
   ```
3. **Verify visually** with `read_file` on `before_after.jpg` to check color balance and smooth subject/background transitions.
4. **Present the result** with clickable links, filter/target explanation, and offer to try another filter or `--strength`.
