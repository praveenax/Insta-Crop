<p align="center">
  <img src="assets/logo.svg" width="96" height="96" alt="Insta Crop Logo" />
</p>

# Insta Crop

An **all-in-one Antigravity Plugin** (and portable Agent Skill suite) for turning wide DSLR and high-resolution photos into Instagram-ready posts — smart cropping, Lightroom-style enhancement, selective filters, background motion blur, editorial poster designs, multi-photo composites, and tailored captions & hashtags.

---

## Showcase by Skill

### 1. `insta-crop` — Smart Composition & Captions
One wide DSLR photo in → **annotated overview + 4 distinct `1:1` crops + tailored captions & hashtags** out:

![Annotated crop overview](assets/demo/overview.jpg)

| #1 Trinity in the Sky (`1333×1333` • 9.6) | #2 Bird & Cross Minimal (`700×700` • 9.3) |
| :---: | :---: |
| ![Trinity in the Sky](assets/demo/01_trinity_in_the_sky.jpg) | ![Bird and Cross Minimal](assets/demo/02_bird_and_cross_minimal.jpg) |
| *"Three ways to chase the sky — wings, engines, and stone. ✈️🦅⛪"* | *"Caught mid-glide right beside the highest point in sight. 🦅☁️"* |

| #3 Plane & Pinnacle (`760×760` • 9.1) | #4 Spire Diagonal Geometry (`960×960` • 8.6) |
| :---: | :---: |
| ![Plane and Pinnacle](assets/demo/03_plane_and_pinnacle.jpg) | ![Spire Diagonal Geometry](assets/demo/04_spire_diagonal_geometry.jpg) |
| *"Passing right over timeless stone on its way somewhere new. ✈️"* | *"Clean lines against restless clouds."* |

---

### 2. `insta-enhance` — Lightroom-Style Auto-Enhance
Presets: `auto`, `wildlife`, `landscape`, `portrait`, `urban`, `bw` (with adjustable `--strength` and `BEFORE | AFTER` verification):

![Flamingo Wildlife Enhance Before and After](assets/demo/enhance_flamingo_ba.jpg)

---

### 3. `insta-filters` — Selective Instagram Color & Film Filters (`whole | subject | background`)
10 curated grades (`golden_hour`, `teal_orange`, `kodak_portra`, `moody_dark`, `fuji_velvia`, `nordic_cool`, `vintage_fade`, `cyber_neon`, `monochrome_noir`, `warm_latte`) — apply to the whole image, only the subject, or only the background (**Color Pop**):

![Lorikeets Color Pop Background Noir](assets/demo/filter_colorpop_ba.jpg)

---

### 4. `insta-touchup` — Background Motion Blur (`0–5`)
Directional panning motion blur (`--level 0` to `5`) behind a sharp hero subject:

![Sailboat Background Motion Blur](assets/demo/touchup_motion_ba.jpg)

---

### 5. `insta-design` — Editorial & Poster Design (14 Styles + `--pack`)
Supports `1:1`, `4:5`, and story-format `9:16` with locally installed fonts (e.g. `Bebas Neue`, `Playfair Display`, `Syne`, `Inter`, `EB Garamond`, `JetBrains Mono`), accent modes (`auto`, `vibrant`, `muted`, `monochrome`), and `--pack` mode:
- **Styles:** `zine` (default), `cover` (behind-subject typography), `kinetic`, `luxury`, `retro`, `gradient`, `movie`, `duotone`, `split`, `artdeco`, `swiss`, `japanese`, `bauhaus`, `editorial`

| `cover` (Behind-Subject) | `kinetic` (Overlapping Type) |
| :---: | :---: |
| ![Cover Behind Subject](assets/demo/design_cover.jpg) | ![Kinetic Typography](assets/demo/design_kinetic.jpg) |

| `movie` (Cinema Letterbox) | `artdeco` (Gold Geometric) | `swiss` (`--theme dark`) |
| :---: | :---: | :---: |
| ![Movie Poster](assets/demo/design_movie.jpg) | ![Art Deco Poster](assets/demo/design_artdeco.jpg) | ![Swiss Dark Poster](assets/demo/design_swiss_dark.jpg) |

---

### 6. `insta-composite` — Multi-Photo Editorial Posters (2–6 Photos)
Combine multiple crops or shots into one `1:1`, `4:5`, or `9:16` poster (`hero_strip`, `grid`, `magazine`, `filmstrip`, `scrapbook`) in `light` or `dark` theme (filmstrip is always dark). `grid` accepts up to 6 photos, `hero_strip` up to 5, and the other layouts up to 4:

| `hero_strip` | `filmstrip` (Contact Sheet) | `scrapbook` |
| :---: | :---: | :---: |
| ![Flamingo Hero Strip](assets/demo/composite_hero_strip.jpg) | ![Flamingo Contact Sheet](assets/demo/composite_filmstrip.jpg) | ![Flamingo Scrapbook](assets/demo/composite_scrapbook.jpg) |

| `grid` (Light) | `grid` (`--theme dark`) | `magazine` (Spread) |
| :---: | :---: | :---: |
| ![Flamingo Grid Light](assets/demo/composite_grid.jpg) | ![Flamingo Grid Dark](assets/demo/composite_grid_dark.jpg) | ![Flamingo Magazine Spread](assets/demo/composite_magazine.jpg) |

---

### 7. `insta-upscale` — Tiled AI & Edge-Aware Upscaling (`1080px+`)
Upscale tight, low-resolution crops (e.g., `640×640` → `1080×1080`) using **ONNX Runtime** tiled super-resolution (auto-downloaded or local `.onnx` model) when `onnxruntime` is installed, with automatic fallback to multi-step **Pillow + NumPy** Lanczos + edge-aware sharpening.

---

## Prerequisites

- **Python 3.9+**
- **Pillow 10.1+** and **NumPy**:
  ```bash
  python -m pip install -r requirements.txt
  ```
- **Optional (`insta-upscale` AI super-resolution):** `python -m pip install onnxruntime` (falls back to Pillow + NumPy when omitted).

Design and composite render offline. For a specific typeface, install it locally or pass a `.ttf` path to `insta-design`. Selective filters and motion blur use soft subject masks, not precise cutouts.

## Installation

### Option 1: Install as an Antigravity Plugin (recommended)
Clone or copy this entire folder into your Antigravity plugins directory:

- **macOS / Linux:** `~/.gemini/config/plugins/insta-crop/`
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\insta-crop\`

Then open **Plugins** in Antigravity to verify or enable **Insta Crop**.

### Option 2: Install Individual Skills (cross-agent compatible)
Copy any folder from `skills/` into your agent's skills directory:

- **Antigravity:** `.agents/skills/<skill>/` or `~/.gemini/config/skills/<skill>/`
- **Claude Code:** `.claude/skills/<skill>/`
- **Cursor:** `.cursor/skills/<skill>/`

## Example Prompts

- *"Find the best 1:1 Instagram crops in this photo with captions and hashtags"*
- *"Enhance this wildlife photo and apply a Color Pop background filter"*
- *"Add level 3 panning motion blur behind the sailboat"*
- *"Create a 5-style design pack or a behind-subject cover poster"*
- *"Combine these 4 flamingo crops into a filmstrip contact sheet"*

## Tests

After installing dependencies, run `python -m unittest discover -s tests -v`. Tests use temporary images and do not require network access.

## License

[MIT](LICENSE)
