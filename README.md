<p align="center">
  <img src="assets/logo.svg" width="96" height="96" alt="Insta Crop Logo" />
</p>

# Insta Crop

An **Antigravity Plugin** (and portable Agent Skill) that analyzes wide DSLR or high-resolution photos, extracts diverse Instagram-worthy crops, saves an annotated overview image, and generates tailored captions and hashtags for each crop.

## Example Output

One wide photo in → **4 distinct `1:1` Instagram crops + annotated overview + captions & hashtags** out:

![Annotated crop overview](assets/demo/overview.jpg)

| #1 Trinity in the Sky (`1333×1333` • 9.6) | #2 Bird & Cross Minimal (`700×700` • 9.3) |
| :---: | :---: |
| ![Trinity in the Sky](assets/demo/01_trinity_in_the_sky.jpg) | ![Bird and Cross Minimal](assets/demo/02_bird_and_cross_minimal.jpg) |
| *"Three ways to chase the sky — wings, engines, and stone. ✈️🦅⛪"* | *"Caught mid-glide right beside the highest point in sight. 🦅☁️"* |

| #3 Plane & Pinnacle (`760×760` • 9.1) | #4 Spire Diagonal Geometry (`960×960` • 8.6) |
| :---: | :---: |
| ![Plane and Pinnacle](assets/demo/03_plane_and_pinnacle.jpg) | ![Spire Diagonal Geometry](assets/demo/04_spire_diagonal_geometry.jpg) |
| *"Passing right over timeless stone on its way somewhere new. ✈️"* | *"Clean lines against restless clouds."* |

## Included Skills

### 1. `insta-crop` — Smart Composition & Captions
1. Configures the **goal** from your prompt (platform, aspect ratio, subject priority, and crop count) — using sensible defaults (`4:5` for feed portraits, `1:1` for flexible feed posts, `9:16` for Stories, and `3–5` crops on Instagram) when unspecified.
2. Builds a 0.1-increment **coordinate-grid preview** for accurate framing.
3. Proposes meaningfully different compositions with trade-offs (1–2 for focused shots, up to 3–5 for rich scenes—never padding weak crops) while applying subject-specific framing rules and removing edge distractions.
4. Exports the strongest set non-destructively (keeping the original untouched, with configurable format, quality, filename template, output folder, and EXIF/ICC metadata handling) plus an **annotated `overview.jpg`**.
5. Optionally writes a **platform-tailored caption and relevant hashtags** when preparing social posts (skipped when you only want image crops).

### 2. `insta-enhance` — Lightroom-Style Auto-Enhance
Applies natural dehaze, highlight recovery, S-curve contrast, selective HSL color grading, clarity, sharpening, and subtle vignette with a **side-by-side `BEFORE | AFTER` preview**.
- Presets: `auto`, `wildlife`, `landscape`, `portrait`, `urban`, `bw`
- Adjustable `--strength` (`0.0–1.5`)

### 3. `insta-design` — Editorial & Poster Design (14 Styles + Design Pack)
Turns any photo into a **1080×1080** (`1:1`), **1080×1350** (`4:5`), or **1080×1920** (`9:16` Story-safe) graphic-design post with curated Google Fonts (`Bebas Neue`, `Playfair Display`, `Syne`, `Inter`, `EB Garamond`, `JetBrains Mono`), accent modes (`auto`, `vibrant`, `muted`, `monochrome`), and `--pack` mode to export 5 variations at once.
- Styles: `zine` (default), `cover` (behind-subject typography), `kinetic`, `luxury`, `retro`, `gradient`, `movie`, `duotone`, `split`, `artdeco`, `swiss`, `japanese`, `bauhaus`, `editorial`

### 4. `insta-touchup` — Background Motion Blur (`0–5`)
Adds directional panning motion blur (`--level 0` to `5`) to the background while keeping your main subject sharp, with a side-by-side `BEFORE | AFTER` preview.

### 5. `insta-filters` — Selective Instagram Color & Film Filters (`whole | subject | background`)
10 curated color grades (`golden_hour`, `teal_orange`, `kodak_portra`, `moody_dark`, `fuji_velvia`, `nordic_cool`, `vintage_fade`, `cyber_neon`, `monochrome_noir`, `warm_latte`) that can target the entire photo, only the subject, or only the background (for Color Pop isolation).

### 6. `insta-composite` — Multi-Photo Editorial Posters (2–6 Photos)
Combines multiple selected photos or crops into a single `1:1`, `4:5`, or `9:16` poster across 5 layouts: `hero_strip`, `grid`, `magazine`, `filmstrip`, and `scrapbook`.

## Prerequisites

- **Python 3.9+**
- **Pillow** (and **NumPy** for `insta-enhance`):
  ```bash
  pip install Pillow numpy
  ```

## Installation

### Option 1: Install as an Antigravity Plugin (recommended)
Clone or copy this entire folder into your Antigravity plugins directory:

- **macOS / Linux:** `~/.gemini/config/plugins/insta-crop/`
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\insta-crop\`

Then open **Plugins** in Antigravity to verify or enable **Insta Crop**.

### Option 2: Install as a Standalone Skill (cross-agent compatible)
Copy just the `skills/insta-crop/` folder into your agent's skills directory:

- **Antigravity:** `.agents/skills/insta-crop/` or `~/.gemini/config/skills/insta-crop/`
- **Claude Code:** `.claude/skills/insta-crop/`
- **Cursor:** `.cursor/skills/insta-crop/`

## Example Prompts

- *"Find the best 1:1 Instagram crops in this photo with captions and hashtags"*
- *"Extract 4:5 portrait compositions from this DSLR landscape"*
- *"Show an annotated overview of the strongest crops in this image"*

## License

[MIT](LICENSE)
