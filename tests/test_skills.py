import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
COLORS = [(230, 15, 15), (15, 230, 15), (15, 15, 230),
          (230, 230, 15), (15, 230, 230), (230, 15, 230)]


def script(skill):
    name = "insta_crop" if skill == "crop" else skill
    return ROOT / "skills" / f"insta-{skill}" / "scripts" / f"{name}.py"


def load(skill):
    spec = importlib.util.spec_from_file_location(f"test_{skill}", script(skill))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SkillTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.src = self.tmp / "source photo.png"
        rgb = Image.new("RGB", (640, 480), (75, 175, 210))
        rgb.paste((235, 45, 35), (215, 105, 425, 380))
        rgb.save(self.src)

    def cli(self, skill, *args, success=True):
        result = subprocess.run(
            [sys.executable, str(script(skill)), *map(str, args)],
            capture_output=True, encoding="utf-8", errors="replace", timeout=30,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def check_image(self, path, size):
        with Image.open(path) as im:
            self.assertEqual(im.size, size)
            im.verify()

    def test_crop_grid_export_and_source_protection(self):
        original = self.src.read_bytes()
        grid = self.tmp / "preview.jpg"
        self.cli("crop", "grid", self.src, "--out", grid)
        self.check_image(grid, (640, 480))
        spec = json.dumps([dict(name="hero", x=0, y=0, w=1, h=1)])
        self.cli("crop", "crop", self.src, "--ratio", "4:5", "--spec", spec,
                 "--format", "png", "--out-dir", self.tmp)
        self.check_image(self.tmp / "01_hero.png", (384, 480))
        self.check_image(self.tmp / "overview.jpg", (640, 480))
        duplicate = json.dumps([dict(name="hero", x=0, y=0, w=1, h=1,
                                     filename=self.src.name)])
        self.cli("crop", "crop", self.src, "--spec", duplicate, "--format", "png",
                 "--out-dir", self.tmp, success=False)
        self.assertEqual(self.src.read_bytes(), original)

    def test_bw_strength_blends_color_and_tone(self):
        enhance = load("enhance")
        with Image.open(self.src) as im:
            original = np.asarray(im)
            zero = np.asarray(enhance.enhance_image(im, "bw", 0))
            half = np.asarray(enhance.enhance_image(im, "bw", 0.5))
            full = np.asarray(enhance.enhance_image(im, "bw", 1))
            strong = np.asarray(enhance.enhance_image(im, "bw", 1.5))
        np.testing.assert_array_equal(original, zero)
        np.testing.assert_array_equal(half, np.rint(
            (original.astype(np.float32) + full) / 2).astype(np.uint8))
        np.testing.assert_array_equal(full[..., 0], full[..., 1])
        np.testing.assert_array_equal(strong[..., 0], strong[..., 1])

    def test_subject_parsers_reject_invalid_coordinates(self):
        for skill in ("design", "filters", "touchup"):
            with self.subTest(skill=skill):
                parse = load(skill).parse_subject
                self.assertEqual(parse("0.2,0.2,0.3,0.4"), (0.2, 0.2, 0.3, 0.4))
                self.assertIsNone(parse(""))
                for value in ("200,300,800,900", "0.9,0,0.2,1", "0,0,0,1", "nan,0,1,1"):
                    with self.assertRaisesRegex(ValueError, "normalized"):
                        parse(value)

    def test_edit_commands_export_with_comparison(self):
        edits = {
            "enhance": ("--preset", "bw", "--strength", "0.5"),
            "filters": ("--filter", "monochrome_noir", "--target", "background",
                        "--subject", "0.33,0.2,0.35,0.6"),
            "touchup": ("--level", "3", "--subject", "0.33,0.2,0.35,0.6"),
        }
        for skill, flags in edits.items():
            with self.subTest(skill=skill):
                out, compare = self.tmp / f"{skill}.jpg", self.tmp / f"{skill}_compare.jpg"
                self.cli(skill, self.src, "--out", out, "--compare", compare, *flags)
                self.check_image(out, (640, 480))
                self.check_image(compare, (1288, 480))
                self.cli(skill, self.src, "--out", self.src, *flags, success=False)
        self.cli("filters", self.src, "--out", self.tmp / "invalid.jpg",
                 "--target", "background", success=False)
        self.assertFalse((self.tmp / "invalid.jpg").exists())

    def test_composite_enforces_capacity_and_grid_keeps_six(self):
        photos = [self.tmp / f"photo {i}.png" for i in range(6)]
        for photo, color in zip(photos, COLORS):
            Image.new("RGB", (100, 100), color).save(photo)
        out = self.tmp / "composite.jpg"
        for layout, cap in load("composite").LAYOUT_CAPACITY.items():
            with self.subTest(layout=layout):
                failure = self.cli("composite", "--images", *photos[:cap], photos[0],
                                   "--layout", layout, "--out", out, success=False)
                self.assertIn(f"got {cap + 1}", failure.stderr)
                self.assertFalse(out.exists())
                self.cli("composite", "--images", *photos[:cap], "--layout", layout,
                         "--grain", "0", "--out", out)
                self.check_image(out, (1080, 1350))
                with Image.open(out) as im:
                    rgb = np.asarray(im.resize((216, 270)), dtype=np.int16)
                for color in COLORS[:cap]:
                    near = np.abs(rgb - color).sum(axis=2) < 24
                    self.assertGreater(near.sum(), 100)
                out.unlink()

    def test_design_all_styles_and_pack_without_network(self):
        design = load("design")
        long_title = "A Wide Photo with a Long Editorial Headline"
        with Image.open(self.src) as im, patch("urllib.request.urlopen", side_effect=AssertionError):
            for style, render in design.RENDERERS.items():
                with self.subTest(style=style):
                    result = render(im, 1080, 1350, long_title,
                                    "Wide scenes and smaller details from the same photo",
                                    "NO. 01", (205, 55, 40), False)
                    self.assertEqual(result.size, (1080, 1350))
        pack = self.tmp / "pack"
        args = (self.src, "--pack", "--out-dir", pack, "--grain", "0")
        self.cli("design", *args, "--font-display", str(self.tmp / "missing font.ttf"))
        self.assertEqual(sorted(p.stem.split("_", 1)[1] for p in pack.glob("*.jpg")),
                         sorted(design.PACK_STYLES))
        mapped = design.remap_subject((0.25, 0.2, 0.5, 0.6), (800, 400),
                                      design.cover_box((800, 400), 1080, 1080))
        np.testing.assert_allclose(mapped, (0.0, 0.2, 1.0, 0.6))

    def test_upscale_pillow_fallback_compare_and_source_protection(self):
        out = self.tmp / "upscaled.jpg"
        compare = self.tmp / "upscaled_compare.jpg"
        cache_dir = self.tmp / "empty_cache"
        res = self.cli(
            "upscale", self.src, "--out", out, "--compare", compare,
            "--min-short", "1080", "--cache-dir", cache_dir, "--no-download",
        )
        self.assertIn("BACKEND=pillow", res.stdout)
        self.assertIn("OUTPUT_SIZE=1440x1080", res.stdout)
        self.check_image(out, (1440, 1080))
        self.check_image(compare, (1440 * 2 + round(1440 * 0.01), 1080))
        self.cli("upscale", self.src, "--out", self.src, "--no-download", success=False)

    def test_upscale_onnx_tiling_and_auto_download_mocked(self):
        upscale = load("upscale")

        class FakeInput:
            name = "input"

        class FakeSession:
            def __init__(self, path, providers=None):
                self.path = path

            def get_inputs(self):
                return [FakeInput()]

            def run(self, _outputs, feed):
                arr = feed["input"]  # (1, 3, H, W)
                return [np.repeat(np.repeat(arr, 2, axis=2), 2, axis=3)]

        class FakeOrt:
            @staticmethod
            def get_available_providers():
                return ["CPUExecutionProvider"]

            InferenceSession = FakeSession

        class FakeResponse:
            def __init__(self, payload):
                self._payload = payload
                self._pos = 0

            def read(self, n=-1):
                if self._pos >= len(self._payload):
                    return b""
                chunk = self._payload[self._pos:] if n < 0 else self._payload[self._pos:self._pos + n]
                self._pos += len(chunk)
                return chunk

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        cache_dir = self.tmp / "onnx_cache"
        small = Image.new("RGB", (200, 160), (40, 120, 200))

        with patch.object(upscale, "ort", FakeOrt), \
             patch("urllib.request.urlopen", return_value=FakeResponse(b"onnx-bytes")) as mock_url:
            out_im, backend, eff_scale = upscale.upscale_image(
                small,
                scale=2.0,
                backend="auto",
                cache_dir=str(cache_dir),
                allow_download=True,
                tile_size=128,
                tile_overlap=16,
                sharpen=0.0,
            )
            self.assertEqual(backend, "onnx")
            self.assertEqual(eff_scale, 2.0)
            self.assertEqual(out_im.size, (400, 320))
            self.assertEqual(mock_url.call_count, 1)
            self.assertTrue((cache_dir / upscale.DEFAULT_MODEL_NAME).is_file())

            # Second call reuses cached model without downloading again.
            out_im2, backend2, _ = upscale.upscale_image(
                small,
                scale=2.0,
                backend="onnx",
                cache_dir=str(cache_dir),
                allow_download=True,
                tile_size=128,
                tile_overlap=16,
                sharpen=0.0,
            )
            self.assertEqual(backend2, "onnx")
            self.assertEqual(out_im2.size, (400, 320))
            self.assertEqual(mock_url.call_count, 1)


if __name__ == "__main__":
    unittest.main()
