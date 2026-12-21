---
name: insta-composite
description: >-
  Combines 2 to 6 selected photos or crops into a single cohesive Instagram
  poster using 5 editorial layouts (hero_strip, grid, magazine, filmstrip,
  scrapbook) with custom title, subtitle, tag, and matching Instagram caption.
---

# Insta Composite

Combine multiple cropped views or photos from a shoot into one gallery-ready **`1080×1080`** (`1:1`), **`1080×1350`** (`4:5`), or **`1080×1920`** (`9:16`) multi-image poster.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`pip install Pillow numpy`).

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/composite.py`.

## Layouts (5)

| Layout | Best for |
| :--- | :--- |
| `hero_strip` | **(Default)** 1 large hero frame + 2–4 detail crops along the bottom — ideal for showing a wide scene plus its hidden close-ups |
| `grid` | Clean Swiss/gallery multi-tile grid (auto-adapts to 2–6 images) |
| `magazine` | Asymmetric editorial spread (tall left feature frame + stacked right frames) |
| `filmstrip` | Dark 35mm contact-sheet / filmstrip with amber frame numbers (`01A`, `02A`...) |
| `scrapbook` | Tactile tilted photo cards with white borders and soft drop shadows |

## Workflow

1. **Inspect & select 2–6 photos** (for `hero_strip`, put the strongest wide/hero image first, followed by 2–4 close-ups).
2. **Generate the composite poster**:
   ```bash
   python "<SKILL_DIR>/scripts/composite.py" \
     --images img1.jpg img2.jpg img3.jpg img4.jpg \
     --layout hero_strip --ratio 4:5 --theme light \
     --title "FLAMINGO STUDY" \
     --subtitle "Coral plumage and quiet ripples — four views from one frame." \
     --tag "WILDLIFE // 17" \
     --out "<OUT_DIR>/composite.jpg"
   ```
3. **Verify visually** with `read_file` to confirm every sub-image looks well-framed, margins are balanced, and text is crisp.
4. **Present the result** with clickable links, layout notes, and a ready-to-post **Instagram caption + 8–12 hashtags**.
