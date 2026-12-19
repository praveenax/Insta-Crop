# Insta Crop

An **Antigravity Plugin** (and portable Agent Skill) that analyzes wide DSLR or high-resolution photos, extracts diverse Instagram-worthy crops, saves an annotated overview image, and generates tailored captions and hashtags for each crop.

## What It Does

1. Builds a 0.1-increment **coordinate-grid preview** for accurate framing.
2. Selects **3–5 diverse compositions** while removing edge distractions (twigs, wires, towers, table edges, vignettes).
3. Cuts exact aspect-ratio crops (`1:1` default; also supports `4:5`, `9:16`, `16:9`, etc.) at full source resolution.
4. Generates an **annotated `overview.jpg`** showing numbered crop boxes on the original image.
5. Writes a **custom Instagram caption and 8–12 relevant hashtags** for each crop.

## Prerequisites

- **Python 3.9+**
- **Pillow**:
  ```bash
  pip install Pillow
  ```

## Installation

### Option 1: Install as an Antigravity Plugin (recommended)
Clone or copy this entire folder into your Antigravity plugins directory:

- **macOS / Linux:** `~/.gemini/config/plugins/insta-crop/`
- **Windows:** `%USERPROFILE%\.gemini\config\plugins\insta-crop\`

Then open **Plugins** in Antigravity to verify or enable **Insta Crop**.

### Option 2: Install as a Standalone Skill (cross-agent compatible)
Copy just the `skills/insta-crop/` folder into your agent's skills directory (for example, `.agents/skills/insta-crop/` or `~/.gemini/config/skills/insta-crop/`).

## Example Prompts

- *"Find the best 1:1 Instagram crops in this photo with captions and hashtags"*
- *"Extract 4:5 portrait compositions from this DSLR landscape"*
- *"Show an annotated overview of the strongest crops in this image"*

## License

MIT
