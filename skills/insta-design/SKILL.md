---
name: insta-design
description: >-
  Transforms any photo into a creative editorial poster or graphic-design layout
  for Instagram (Swiss grid, Japanese minimalist washi, Bauhaus geometric,
  Editorial gallery mat, or Indie 35mm Zine) with custom AI-written title,
  subtitle, metadata tag, and matching Instagram caption and hashtags.
---

# Insta Design

Turn any photo (or cropped frame from `insta-crop`) into a gallery-ready **1080×1080** (`1:1`) or **1080×1350** (`4:5`) graphic-design post with curated typography.

## Prerequisites

- Python 3.9+ with **Pillow** and **NumPy** installed (`pip install Pillow numpy`).

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/design.py`.

## Design Styles

| Style | Aesthetic |
| :--- | :--- |
| `swiss` | International Typographic Style — asymmetric grid, bold uppercase sans, hairline rules, accent dot |
| `japanese` | Warm *washi*-paper gallery mat, delicate hairline border, vermilion `hanko`-style stamp seal, serif type |
| `bauhaus` | Constructivist geometric color blocks (ochre, cobalt, red) and bold asymmetric framing |
| `editorial` | Kinfolk / Cereal museum mat with centered refined serif typography and generous whitespace |
| `zine` | **(Default)** Dark 35mm indie photography zine with accent pill tag, bold display title, and monospace notes |
| `cover` | Depth-layered magazine cover — oversized bold display title tucked **behind** foreground subjects (towers, spires, peaks) + italic `--kicker` |

## Workflow

1. **Inspect the photo** with `read_file` to understand its subject, mood, and colors.
   - Default to `zine` unless the user specifies another style (`swiss`, `japanese`, `bauhaus`, `editorial`).
   - Invent **concise, authentic text** tailored to the photo:
     - `--title`: 2–4 punchy words (e.g., `"SILENT MONSOON"`, `"GOLDEN SALON"`, `"FERN & SHADOW"`).
     - `--subtitle`: 1 short poetic or observational line (under ~55 characters).
     - `--tag`: short edition/scene label (e.g., `"KERALA // 01"`, `"NO. 04"`, `"MARINA BAY"`).

2. **Render the poster** (`1:1` or `4:5`, `light` or `dark` theme, `auto` or custom hex accent):
   ```bash
   python "<SKILL_DIR>/scripts/design.py" "<INPUT_IMAGE>" \
     --style swiss --ratio 1:1 --theme light \
     --title "SILENT MONSOON" \
     --subtitle "Small silhouette before an unstoppable tide." \
     --tag "NO. 01 // SEA" \
     --out "<OUT_DIR>/design_swiss.jpg"
   ```

3. **Verify visually**
   Call `read_file` on the generated JPG to confirm:
   - Headline and subtitle fit cleanly with zero clipping or crowding.
   - The photo crop inside the poster keeps the main subject intact.
   - Colors and contrast between background, accent, and photo feel harmonious.

   If text wraps awkwardly or feels too long, shorten `--title` or `--subtitle` and re-run.

4. **Present the result**
   Share clickable links to the generated design(s), explain the style & typography choices, and include a ready-to-post **Instagram caption + 8–12 hashtags**.
