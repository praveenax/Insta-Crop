---
name: insta-crop
description: >-
  Analyzes photos (portraits, groups, pets, food, products, architecture,
  documents, screenshots, and landscapes) and extracts diverse, platform-ready
  crops with configurable goals (platform, aspect ratio, subject priority,
  crop count, and optional captions). Uses sensible defaults such as 4:5 for
  feed portraits, 1:1 for flexible feed posts, and 9:16 for Stories. Uses a
  coordinate-grid preview for accurate framing and exports non-destructive
  crops (configurable format, quality, filename, output folder, and metadata)
  with an annotated overview image.
---

# Insta Crop

Find and export the best compositions hidden inside a large DSLR or high-resolution photo, tailored to a configurable publishing goal (platform, aspect ratio, subject priority, crop count, and optional captions).

## Prerequisites

- Python 3.9+ with **Pillow** installed (`pip install Pillow`).

Resolve the helper script path relative to this `SKILL.md` file: `./scripts/insta_crop.py`.

## Edit Modes & Scope

Distinguish **cropping** from other image edits and state scope clearly to the user:

- **Cropping only (`insta_crop.py`)**: Extracts exact aspect-ratio regions, writes an annotated `overview.jpg`, and keeps the original source file untouched by default. **It does not perform retouching, color correction, straightening/rotation, or background removal.**
- **Color / tone enhancement (`insta-enhance`)**: If the user wants dehaze, highlight recovery, contrast, color grading, or sharpening, use the companion `insta-enhance` skill separately.
- **Unsupported edits**: If the user asks for blemish/object retouching, horizon straightening, or background removal, state clearly that `insta_crop.py` only crops and does not perform those edits.

## Goal Configuration

Before selecting crops, establish the **target goal** from the user's prompt. If the user specifies any of these parameters (or asks to configure them), honor or ask to clarify them; otherwise apply sensible defaults and note what you chose:

- **Platform** (default: `Instagram`): e.g., Instagram, TikTok, X/Twitter, LinkedIn, Pinterest, YouTube, or general web/print. Determines caption style, hashtag/tag conventions, and safe-zone/resolution guidance.
- **Aspect Ratio** (default by format/scene):
  - `4:5` for feed portraits (vertical subjects, people, tall architecture, maximizing feed real estate)
  - `1:1` for flexible feed posts (balanced square compositions, carousels, or mixed scenes)
  - `9:16` for Stories, Reels, or vertical full-screen formats
  - Also supports `16:9`, `3:2`, `2:3`, or per-crop `"ratio"` overrides in `crops.json`.
- **Subject Priority** (default: strongest natural focal point & depth layers): e.g., people/faces, wildlife, architecture/geometry, product detail, landscape atmosphere, or leaving negative space for text overlays.
- **Crop Count** (default: up to `3–5`, quality-gated): Exact number when specified, or only as many genuinely distinct, strong compositions as the photo supports (often just `1–2` for single-subject portraits, products, documents, or screenshots; up to `3–5` for rich wide scenes). Never pad with weak or redundant crops.
- **Captions & Tags** (default: **optional**): Include tailored captions and hashtags/tags when the user asks for them or is preparing a social post; **skip them** when the user only wants image crops (or for documents, screenshots, and raw assets).
- **Output Options** (non-destructive by default — original file is never modified):
  - **Format** (`--format`): `jpg` (default), `png`, or `webp`
  - **Quality** (`--quality`): `1–100` for JPEG/WEBP (default: `95`)
  - **Filename** (`--filename-template` or per-entry `"filename"` in `crops.json`): default `{index:02d}_{name}` (supports `{index}`, `{name}`, `{ratio}`, `{stem}`)
  - **Output folder** (`--out-dir`): custom directory, or defaults to `<image_dir>/<image_stem>_crops`
  - **Metadata** (`--metadata`): `strip` (default, removes EXIF/ICC for clean sharing after applying orientation) or `preserve` (keeps source EXIF/ICC)

## Workflow

1. **Confirm goal & generate a coordinate-grid preview**
   Note the active goal settings (platform, aspect ratio, subject priority, crop count) — or ask the user if they want to specify them when their request is open-ended — and run the helper script to inspect dimensions and create a gridded preview:
   ```bash
   python "<SKILL_DIR>/scripts/insta_crop.py" grid "<INPUT_IMAGE>" --out "<OUT_DIR>/grid_preview.jpg"
   ```

2. **Inspect the gridded preview & select candidates**
   Call `read_file` on `<OUT_DIR>/grid_preview.jpg`. Look carefully at:
   - **Subject priority & framing rules** — prioritize the user's requested subject (or the strongest focal point) and apply the **Subject-Specific Framing Rules** below for the detected photo type.
   - **Composition** — rule of thirds, leading lines, symmetry, negative space (especially for Stories/overlay-friendly crops), and atmospheric layering.
   - **Distractions & crowded-scene checks** — watch for and flag:
     - **Clipped people** (partial bystanders, cut-off limbs, shoulders, or heads at frame edges).
     - **Awkward edge cuts** (half-sliced signs, furniture, vehicles, or architectural elements).
     - **Distracting foreground objects** (rails, posts, barriers, twigs, stray wires, utility/cell towers, table edges, heavy vignetting).
     - **Cramped framing** (crops that technically contain the subject but feel tight or suffocated without breathing room).
     - Note when foreground elements (such as a railing or post) could be either **intentional environmental context** or **unwanted clutter** depending on the user's preference.
   - **Quality-gated diversity** — identify meaningfully different compositions (e.g., a balanced hero frame, a tight storytelling vignette, or a minimalist/negative-space crop) rather than nearly identical boxes. **Do not force 3–5 crops** if the image only supports 1 or 2 strong ones (such as a tight portrait, single product, document, or screenshot).
   - **Target aspect ratio** — use the configured ratio (`4:5` for feed portraits, `1:1` for flexible feed posts, `9:16` for Stories, or the user's custom ratio).

3. **Propose compositions & explain trade-offs (before export)**
   Separate **crop selection** from **crop export**:
   - Briefly propose the candidate compositions you found, noting how each differs in framing and intent.
   - **Explain the trade-offs** for each candidate (e.g., wider context vs. tighter subject impact, foreground elements like rails/posts kept as environmental context vs. removed as clutter, breathing room vs. tight zoom, resolution/pixel budget, or overlay space vs. subject scale). Flag any crowded-scene compromises (clipped bystanders, awkward edge cuts, or cramped margins).
   - Select **the strongest set** (whether 1, 2, or up to the target crop count) to export. If the user asked to review candidates first or the choices involve a clear creative fork, let them confirm before exporting; otherwise proceed to export the strongest set.

4. **Export exact full-resolution crops & overview (non-destructive)**
   Write a JSON array of normalized `[0.0–1.0]` boxes for the selected strongest set (`x`, `y` = top-left, `w`, `h` = size, plus optional per-entry `"ratio"` and `"filename"`; the script automatically enforces the exact target aspect ratio centered on each box and clamps to image bounds without modifying the original file) and run:
   ```bash
   python "<SKILL_DIR>/scripts/insta_crop.py" crop "<INPUT_IMAGE>" --ratio 4:5 --out-dir "<OUT_DIR>" --format jpg --quality 95 --metadata strip --spec-file "<OUT_DIR>/crops.json"
   ```
   *(Replace `4:5` with the active target aspect ratio, e.g. `1:1` or `9:16`, and adjust `--format`, `--quality`, `--filename-template`, `--out-dir`, or `--metadata` as requested.)*
   Example `crops.json`:
   ```json
   [
     {
       "name": "misty_peak_hero",
       "x": 0.14,
       "y": 0.34,
       "w": 0.40,
       "h": 0.60,
       "score": 9.3,
       "reason": "Isolates the sunlit green ridge emerging from thick clouds without edge clutter."
     }
   ]
   ```

5. **Verify results visually & check quality/resolution**
   Call `read_file` on `overview.jpg` and each exported full-resolution crop JPG to confirm no distracting edges, clipped people, or cramped margins crept in, and that the framing matches the configured subject priority and aspect ratio. If any box is slightly off, tweak `crops.json` and re-run step 4.
   - **Resolution & platform fit**: Compare `ORIGINAL_SIZE` (from step 1) and each crop's `crop_size` / `saved_size` against the target platform's recommended dimensions (e.g., `>= 1080px` short side for Instagram feeds, `1080×1920` for Stories/Reels).
   - **Honest sharpness reporting**: Do **not** describe a crop as "sharp" unless you have actually inspected that exported crop at useful magnification (viewing the exported crop itself, not just `grid_preview.jpg` or `overview.jpg`).

6. **Present the results (with optional captions & tags)**
   Share clickable links to `overview.jpg` and each exported crop. Summarize the goal parameters used, the **source image dimensions**, output settings (format, quality, metadata handling, output folder), and any crowded-scene trade-offs behind the final set. For **each** crop, include:
   - **Crop dimensions**, aspect ratio, **whether it meets the requested platform's size requirements** (flagging any undersized crops), aesthetic score, and why the framing works for the target platform and subject priority.
   - Only comment on sharpness/detail if verified on the exported crop at useful magnification.
   - **Optional (when requested or preparing a social post)**: A tailored **caption / post copy** matching that specific crop's mood, subject, and target platform, plus a concise set of **hashtags or tags** (8–12 tags for Instagram/social, or platform-appropriate tags/keywords). Skip captions/tags if the user only asked for image crops.

   Offer to nudge/adjust any crop, export an omitted candidate, change output options (format, quality, filenames, metadata), or adjust the platform, aspect ratio (`4:5` feed portrait, `1:1` flexible feed, `9:16` Story), subject priority, or crop count.

## Subject-Specific Framing Rules

Apply the rules matching the photo type:

- **Portraits**: Preserve comfortable headroom above the hair or hat (never clip the top of the head or chin); place eyes near the upper third; avoid cropping directly on joints (neck, elbows, wrists, knees) and leave breathing room in the direction of gaze.
- **Groups**: Keep every group member intact without clipping outer faces, shoulders, or arms; maintain balanced headroom across the tallest and shortest people; favor wider or balanced framing (`1:1`, `4:5`, `16:9`) over tight crops that split the group.
- **Pets**: Keep ears, whiskers, and paws intact unless framing an intentional tight eye/nose closeup; anchor focus on the eyes and leave space in the direction the pet is looking or moving.
- **Food**: Showcase the hero dish, texture, and garnish; crop out distracting table edges, stray napkins, or half-cut utensils; keep plates or bowls cleanly contained or intentionally anchored at a corner.
- **Products**: Keep the entire product and any key labels, logos, or packaging text unclipped and readable; leave clean margins (and extra negative space if text overlays or callouts are planned).
- **Architecture**: Align with strong vertical/horizontal lines, symmetry, and leading geometry; avoid awkwardly slicing spires, arches, or rooflines; remove edge clutter such as stray poles, wires, or partial signs.
- **Documents**: Keep all text, headings, tables, margins, and signatures completely inside the crop with comfortable padding; never cut through lines of text; prioritize legibility over tight aesthetic cropping.
- **Screenshots**: Preserve complete UI context, headings, controls, and readable text; avoid slicing through text lines, icons, or card borders; trim away unrelated browser chrome, desktop clutter, or excess whitespace.
- **Landscapes**: Emphasize depth layers (foreground, midground, sky/peaks), keep horizons level on an upper or lower third, and crop out edge twigs, utility towers, or heavy vignetting.

## Guidelines

- Always keep aspect ratio exact — the script handles aspect ratio enforcement and bounds clamping using normalized coordinates.
- Always report **source dimensions**, **crop dimensions**, and **platform size compliance** (flag any crop smaller than `1080px` on its short side—still export it, just warn the user it is below standard high-res social feed width, or below the target platform's recommended size).
- Never claim a crop is "sharp" unless you inspected the exported crop at useful magnification; if only viewed at preview scale, omit sharpness claims or note that detail was not inspected at full scale.
- Preserve maximum resolution from the source file; never upscale artificially.
- Respect EXIF orientation (handled automatically by the script).
