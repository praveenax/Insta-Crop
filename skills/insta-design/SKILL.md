---
name: insta-design
description: >-
  Turn a single photo into an editorial poster, magazine cover, or social graphic.
  Choose from 14 styles including movie, duotone, split, and Art Deco,
  or export a five-style pack. Combines custom typography, framing, and color.
---

# Insta Design

Turn any photo (or cropped frame from `insta-crop`) into a gallery-ready **`1080×1080`** (`1:1`), **`1080×1350`** (`4:5`), or story-format **`1080×1920`** (`9:16`) graphic-design post.

## Prerequisites

- Python 3.9+ with **Pillow 10.1+** and **NumPy** installed (`python -m pip install "Pillow>=10.1" numpy`).

If a dependency is missing, use the same Python interpreter as the helper and install the listed packages in an approved environment.

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/design.py`.

## Design Styles (14)

| Style | Aesthetic |
| :--- | :--- |
| `zine` | **(Default)** Dark 35mm indie photography zine with accent pill tag, bold display title, and monospace notes |
| `cover` | Depth-layered magazine cover — oversized display title tucked **behind** foreground subjects + italic `--kicker` + `--notes` |
| `kinetic` | Bold oversized overlapping display typography over a full-bleed photo with subtle gradient scrims |
| `luxury` | Minimalist luxury editorial — generous museum mat, thin tracked serif, hairline divider |
| `retro` | Analog 35mm film frame with subtle warm fade, paper grain, and amber 35mm stamp |
| `gradient` | Full-bleed photo with smooth bottom-third gradient scrim and Story-safe (`9:16`) margins |
| `movie` | Cinematic letterbox-style bars, subtle teal-orange grade, and film billing-block credits |
| `duotone` | High-fashion two-tone color wash (obsidian + accent) with bold editorial serif title |
| `split` | 50/50 asymmetric split-screen pairing a clean typography panel with a full-height photo |
| `artdeco` | 1920s Art Deco deep navy/charcoal poster with burnished gold stepped geometric borders |
| `swiss` | International Typographic Style — asymmetric grid, bold uppercase sans, hairline rules, accent dot |
| `japanese` | Warm *washi*-paper gallery mat, delicate hairline border, vermilion *hanko*-style seal, serif type |
| `bauhaus` | Constructivist geometric color blocks (ochre, cobalt, red) and bold asymmetric framing |
| `editorial` | Kinfolk / Cereal museum mat with centered serif typography and generous whitespace |

## Typography & Palette Options

- `--font-display` / `--font-body`: Locally installed font names (e.g. `"Bebas Neue"`, `"Playfair Display"`, `"Syne"`, `"Space Grotesk"`, `"Inter"`, `"EB Garamond"`, `"JetBrains Mono"`) or a `.ttf` path. Rendering is offline; missing fonts fall back with a warning.
- `--theme`: `light` (default) or `dark` for `swiss`, `japanese`, `bauhaus`, `editorial`, `luxury`, `retro`, and `split`. Other styles use their own palette.
- `--grain`: `0.0–1.0` (default `0.35`; use `0` for no grain).
- `--notes`: `cover` only; up to three lines separated by `|`.
- `--type-scale`: `small`, `medium` (default), `large`.
- `--accent`: `auto` (default), `vibrant`, `muted`, `monochrome`, or `#RRGGBB`.
- `--subject x,y,w,h`: Optional normalized box on the EXIF-oriented input to guide `cover` occlusion. Masking is approximate; verify the headline is legible and edges look clean.
- `--pack --out-dir <DIR>`: Export a **5-style design pack** (`zine`, `cover`, `kinetic`, `luxury`, `retro`) in one command.

## Workflow

1. **Inspect the photo** using the available image viewer to understand its subject, mood, and colors.
   - Default to `zine` unless the user asks for another style or a `--pack` of variations.
   - Use the user's exact copy if supplied. Otherwise draft a short title, subtitle, and tag based on visible details or supplied context. Avoid inventing locations and dates.

2. **Render the poster** (or `--pack`):
   ```bash
   python "<SKILL_DIR>/scripts/design.py" "<INPUT_IMAGE>" --style cover --ratio 4:5 --title "MARINA BAY" --kicker "Into The" --notes "SINGAPORE // 01.28N|RED SAILS AT DUSK" --subtitle "Bold crimson sails on the bay." --tag "BAY // 04" --accent vibrant --out "<OUT_DIR>/design_cover.jpg"
   ```

3. **Verify visually** using the available image viewer to confirm legibility, no clipping, and good contrast. For `9:16`, check overlay clearance for the intended placement; `gradient` adds a bottom inset. If supplied copy does not fit, try a smaller type scale or a roomier style before asking to shorten it.

4. **Present the results** with clickable links, style/typography notes, and caption/tags if requested.
