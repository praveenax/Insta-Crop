---
name: insta-composite
description: >-
  Combine multiple photos or crops into one collage, contact sheet, or editorial
  poster. Use grid for up to six images; other layouts fit four or five.
---

# Insta Composite

Combine multiple cropped views or photos from a shoot into one gallery-ready **`1080×1080`** (`1:1`), **`1080×1350`** (`4:5`), or **`1080×1920`** (`9:16`) multi-image poster.

## Prerequisites

- Python 3.9+ with **Pillow 10.1+** and **NumPy** installed (`python -m pip install "Pillow>=10.1" numpy`).

If a dependency is missing, use the same Python interpreter as the helper and install the listed packages in an approved environment.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/composite.py`.

## Layouts (5)

| Layout | Images | Best for |
| :--- | :---: | :--- |
| `hero_strip` | 2–5 | **(Default)** 1 large hero frame + 1–4 detail crops along the bottom — ideal for showing a wide scene plus its hidden close-ups |
| `grid` | 2–6 | Clean Swiss/gallery multi-tile grid (auto-adapts to 2–6 images) |
| `magazine` | 2–4 | Asymmetric editorial spread (tall left feature frame + stacked right frames) |
| `filmstrip` | 2–4 | Dark 35mm contact-sheet / filmstrip with amber frame numbers (`01A`, `02A`...) |
| `scrapbook` | 2–4 | Tactile tilted photo cards with white borders and soft drop shadows |

`--theme light|dark` selects the canvas palette; `filmstrip` always uses its signature dark palette. `--accent auto|#RRGGBB` controls accent color. `--grain` ranges from `0.0` (none) to `1.0` (default `0.25`). Fonts resolve locally, with a built-in fallback.

## Workflow

1. **Inspect & select 2–6 photos within the chosen layout limit** (for `hero_strip`, put the strongest wide/hero image first, followed by 1–4 close-ups). If all inputs must be included, switch to `grid` rather than dropping any.
2. **Generate the composite poster**:
   ```bash
   python "<SKILL_DIR>/scripts/composite.py" --images img1.jpg img2.jpg img3.jpg img4.jpg --layout hero_strip --ratio 4:5 --theme light --title "FLAMINGO STUDY" --subtitle "Coral plumage and quiet ripples — four views from one frame." --tag "WILDLIFE // 17" --out "<OUT_DIR>/composite.jpg"
   ```
3. **Verify visually** using the available image viewer to confirm every sub-image looks well-framed, margins are balanced, and text is crisp.
4. **Present the result** with clickable links, layout notes, and caption/tags if requested.
