---
name: insta-crop
description: >-
  Analyzes wide DSLR or high-resolution photos and extracts diverse,
  Instagram-worthy crops (default 1:1 square; also supports 4:5, 9:16, etc.).
  Uses a coordinate-grid preview for accurate framing, exports full-resolution
  crops, and creates an annotated overview image showing where each crop came from.
---

# Insta Crop

Find and export the best Instagram-worthy compositions hidden inside a large DSLR photo.

## Workflow

1. **Generate a coordinate-grid preview**
   Run the helper script to inspect dimensions and create a gridded preview so coordinates are accurate:
   ```powershell
   python .agents/skills/insta-crop/scripts/insta_crop.py grid "<INPUT_IMAGE>" --out "<OUT_DIR>/grid_preview.jpg"
   ```

2. **Inspect the gridded preview**
   Call `read_file` on `<OUT_DIR>/grid_preview.jpg`. Look carefully at:
   - **Strong subjects & depth layers** (peaks, mist, ridges, reflections, trees, paths, architecture).
   - **Composition** (rule of thirds, leading lines, symmetry, negative space, atmospheric layering).
   - **Distractions to crop out** (edge twigs/branches, stray wires, utility/cell towers, awkward partial buildings).
   - **Diversity** — pick 3–5 genuinely distinct compositions (e.g., a dramatic close-up crop, a minimalist/moody crop, and a balanced wide landscape crop) rather than nearly identical boxes.
   - **Target aspect ratio** — default to `1:1` unless the user specifies another ratio (`4:5`, `9:16`, `16:9`, etc.).

3. **Cut exact full-resolution crops & overview**
   Run `insta_crop.py crop` with a JSON array of normalized `[0.0–1.0]` boxes (`x`, `y` = top-left, `w`, `h` = size; the script automatically enforces the exact target aspect ratio centered on each box and clamps to image bounds):
   ```powershell
   python .agents/skills/insta-crop/scripts/insta_crop.py crop "<INPUT_IMAGE>" --ratio 1:1 --out-dir "<OUT_DIR>" --spec-file "<OUT_DIR>/crops.json"
   ```
   Example `crops.json`:
   ```json
   [
     {
       "name": "misty_peak",
       "x": 0.14,
       "y": 0.34,
       "w": 0.40,
       "h": 0.60,
       "score": 9.3,
       "reason": "Isolates the sunlit green ridge emerging from thick clouds without edge clutter."
     }
   ]
   ```

4. **Verify results visually**
   Call `read_file` on `overview.jpg` and each exported crop JPG to confirm no distracting edges crept in and the framing looks genuinely post-worthy. If any box is slightly off, tweak `crops.json` and re-run step 3.

5. **Present the results (with captions & hashtags)**
   Share clickable links to `overview.jpg` and each exported crop. For **each** crop, include:
   - Pixel dimensions, aesthetic score, and why the framing works on Instagram.
   - A tailored **Instagram caption** matching that specific crop's mood and subject (avoid generic clichés; keep it natural and post-ready).
   - A concise, relevant set of **hashtags** (8–12 tags mixing broad + niche photography/scene tags).

   Offer to nudge/adjust any crop, tweak captions (e.g., for a specific location or tone), or try another aspect ratio (e.g., `4:5` portrait or `9:16` story).

## Guidelines

- Always keep aspect ratio exact — the script handles aspect ratio enforcement and bounds clamping using normalized coordinates.
- Flag any crop smaller than `1080px` on its short side (still export it, just warn the user it is below Instagram's native 1080px width).
- Preserve maximum resolution from the source file; never upscale artificially.
- Respect EXIF orientation (handled automatically by the script).
