"""Core tests for Line Art Studio (synthetic images; no real product photos)."""

from __future__ import annotations

import io
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

TOOL_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOL_ROOT / "scripts"))

import lineart_core as core  # noqa: E402


def demo_png() -> bytes:
    image = Image.new("RGB", (640, 480), "white")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((60, 70, 580, 410), radius=48, fill=(244, 112, 166), outline=(30, 24, 34), width=5)
    draw.line((320, 80, 320, 290), fill=(30, 24, 34), width=4)
    draw.rounded_rectangle((280, 125, 360, 235), radius=20, fill=(55, 55, 62), outline=(20, 20, 20), width=4)
    draw.ellipse((285, 320, 355, 390), outline=(25, 25, 25), width=4)
    draw.text((80, 30), "MOUSE - TOP VIEW", fill=(30, 30, 30))
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


class LineArtCoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.demo = demo_png()
        cls.normalized, cls.info = core.normalize_upload(cls.demo, "demo.png")

    def test_public_config(self) -> None:
        config = core.public_config()
        self.assertEqual(core.VERSION, config["version"])
        self.assertEqual(core.DEFAULT_PRESET, config["default_preset"])
        ids = [preset["id"] for preset in config["presets"]]
        self.assertEqual(list(core.PRESET_ORDER), ids)
        self.assertIn("lineartization", config["software"])
        self.assertGreater(config["limits"]["max_upload_bytes"], 0)
        self.assertEqual(core.MAX_ANNOTATIONS, config["annotations"]["max_count"])
        self.assertEqual(core.MAX_ANNOTATION_LABEL, config["annotations"]["max_label_length"])
        self.assertEqual(core.MIN_ANNOTATION_FONT, config["annotations"]["font_size"]["min"])
        self.assertEqual(core.MAX_ANNOTATION_FONT, config["annotations"]["font_size"]["max"])

    def test_normalize_upload_flattens_transparency_to_white(self) -> None:
        source = Image.new("RGBA", (40, 30), (0, 0, 0, 0))
        draw = ImageDraw.Draw(source)
        draw.rectangle((10, 10, 20, 20), fill=(255, 0, 0, 255))
        buffer = io.BytesIO()
        source.save(buffer, "PNG")
        normalized, info = core.normalize_upload(buffer.getvalue(), "alpha.png")
        self.assertEqual((40, 30), (info["width"], info["height"]))
        with Image.open(io.BytesIO(normalized)) as image:
            self.assertEqual("RGB", image.mode)
            self.assertEqual((255, 255, 255), image.getpixel((0, 0)))
            self.assertEqual((255, 0, 0), image.getpixel((15, 15)))

    def test_normalize_upload_rejects_invalid_and_unsupported(self) -> None:
        with self.assertRaises(core.LineArtError) as raised:
            core.normalize_upload(b"", "empty.png")
        self.assertEqual("invalid_upload", raised.exception.code)

        with self.assertRaises(core.LineArtError) as raised:
            core.normalize_upload(b"not an image", "bad.png")
        self.assertEqual("invalid_image", raised.exception.code)

        buffer = io.BytesIO()
        Image.new("RGB", (10, 10), "white").save(buffer, "GIF")
        with self.assertRaises(core.LineArtError) as raised:
            core.normalize_upload(buffer.getvalue(), "anim.gif")
        self.assertEqual("unsupported_format", raised.exception.code)

        with self.assertRaises(core.LineArtError) as raised:
            core.decode_base64_image("not base64 !!!")
        self.assertEqual("invalid_upload", raised.exception.code)

    def test_process_each_preset_outputs_binary_lineart(self) -> None:
        for preset in core.PRESET_ORDER:
            with self.subTest(preset=preset):
                result = core.process_image(self.normalized, preset)
                self.assertGreater(result.width, 0)
                self.assertGreater(result.height, 0)
                self.assertGreater(result.ink_ratio, 0.0)
                self.assertEqual(2, result.upscale)
                with Image.open(io.BytesIO(result.png)) as image:
                    self.assertEqual("L", image.mode)
                    self.assertEqual({0, 255}, set(np.unique(np.asarray(image)).tolist()))

    def test_upscale_and_trim_options_are_honoured(self) -> None:
        raw = core.process_image(
            self.normalized, "color_illustration", {"upscale": 1, "trim": False}
        )
        self.assertEqual((640, 480), (raw.width, raw.height))
        double = core.process_image(
            self.normalized, "color_illustration", {"upscale": 2, "trim": False}
        )
        self.assertEqual((1280, 960), (double.width, double.height))
        trimmed = core.process_image(
            self.normalized, "color_illustration", {"upscale": 1, "trim": True, "padding": 12}
        )
        self.assertLess(trimmed.width, 640)
        self.assertLess(trimmed.height, 480)
        self.assertGreater(trimmed.width, 0)

    def test_option_validation(self) -> None:
        with self.assertRaises(core.LineArtError) as raised:
            core.resolve_options("does-not-exist")
        self.assertEqual("invalid_preset", raised.exception.code)
        with self.assertRaises(core.LineArtError) as raised:
            core.resolve_options("color_illustration", {"unknown": 1})
        self.assertEqual("invalid_option", raised.exception.code)
        with self.assertRaises(core.LineArtError) as raised:
            core.resolve_options("color_illustration", {"line_width": 99})
        self.assertEqual("invalid_option", raised.exception.code)
        with self.assertRaises(core.LineArtError) as raised:
            core.resolve_options("color_illustration", {"trim": "yes"})
        self.assertEqual("invalid_option", raised.exception.code)
        with self.assertRaises(core.LineArtError) as raised:
            core.resolve_options("color_render", {"edge_assist": "yes"})
        self.assertEqual("invalid_option", raised.exception.code)

    def test_color_render_preset_uses_edge_assist(self) -> None:
        off = core.process_image(self.normalized, "color_render", {"edge_assist": False})
        on = core.process_image(self.normalized, "color_render")
        self.assertFalse(off.options["edge_assist"])
        self.assertTrue(on.options["edge_assist"])
        self.assertGreaterEqual(on.ink_ratio, off.ink_ratio)
        with Image.open(io.BytesIO(on.png)) as image:
            self.assertEqual({0, 255}, set(np.unique(np.asarray(image)).tolist()))

    def test_svg_and_transparent_png(self) -> None:
        result = core.process_image(self.normalized, "color_illustration")
        svg_white = core.render_svg(result.png, "white")
        svg_clear = core.render_svg(result.png, "transparent")
        root = ET.fromstring(svg_white)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertEqual(str(result.width), root.attrib["width"])
        self.assertIn("<rect", svg_white)
        self.assertNotIn("<rect", svg_clear)
        self.assertIn("<path", svg_white)

        png_clear = core.render_png(result.png, "transparent")
        with Image.open(io.BytesIO(png_clear)) as image:
            self.assertEqual("RGBA", image.mode)
            alphas = set(np.unique(np.asarray(image.getchannel("A"))).tolist())
            self.assertIn(0, alphas)
            self.assertIn(255, alphas)

    def test_annotation_normalization_and_validation(self) -> None:
        cleaned, font_size = core.normalize_annotations(
            [
                {
                    "label": "  Left   button  ",
                    "tx": 10.25,
                    "ty": 20,
                    "bx": 30,
                    "by": 40,
                }
            ],
            200,
            150,
            30,
        )
        self.assertEqual(
            [{"label": "Left button", "tx": 10.25, "ty": 20.0, "bx": 30.0, "by": 40.0}],
            cleaned,
        )
        self.assertEqual(30, font_size)
        empty, default_font = core.normalize_annotations(None, 640, 480)
        self.assertEqual([], empty)
        self.assertEqual(core.default_annotation_font_size(640, 480), default_font)
        self.assertGreaterEqual(default_font, core.MIN_ANNOTATION_FONT)
        self.assertLessEqual(default_font, core.MAX_ANNOTATION_FONT)
        self.assertEqual(core.MIN_ANNOTATION_FONT, core.default_annotation_font_size(100, 100))

        valid = {"label": "ok", "tx": 1, "ty": 1, "bx": 2, "by": 2}
        invalid_cases = [
            ("not a list", None),
            ([], "30"),
            ([], 9),
            ([], 301),
            ([{"label": "ok"} for _ in range(core.MAX_ANNOTATIONS + 1)], None),
            (["not an object"], None),
            ([{"label": "   ", "tx": 1, "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x" * (core.MAX_ANNOTATION_LABEL + 1), "tx": 1, "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": 1, "ty": 1, "bx": 2}], None),
            ([{"label": "x", "tx": True, "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": "1", "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": float("nan"), "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": float("inf"), "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": -1, "ty": 1, "bx": 2, "by": 2}], None),
            ([{"label": "x", "tx": 1, "ty": 1, "bx": 201, "by": 2}], None),
        ]
        for raw, font in invalid_cases:
            with self.subTest(raw=str(raw)[:80], font=font):
                with self.assertRaises(core.LineArtError) as raised:
                    core.normalize_annotations(raw, 200, 150, font)
                self.assertEqual("invalid_annotation", raised.exception.code)
        self.assertEqual(valid, core.normalize_annotations([valid], 200, 150)[0][0])

    def test_png_annotations_on_white_and_transparent_backgrounds(self) -> None:
        blank = Image.new("L", (480, 320), 255)
        buffer = io.BytesIO()
        blank.save(buffer, "PNG")
        blank_png = buffer.getvalue()
        annotations = [{"label": "Left button", "tx": 360, "ty": 240, "bx": 90, "by": 80}]
        self.assertEqual(blank_png, core.render_png(blank_png, "white"))

        white = core.render_png(blank_png, "white", annotations, 28)
        with Image.open(io.BytesIO(white)) as image:
            self.assertEqual("RGB", image.mode)
            self.assertEqual((480, 320), image.size)
            pixels = np.asarray(image)
        self.assertLess(int(pixels[240, 360, 0]), 128)
        self.assertLess(int(pixels[80, 76, 0]), 128)
        self.assertTrue((pixels[60:100, 115:230] < 128).any())

        transparent = core.render_png(blank_png, "transparent", annotations, 28)
        with Image.open(io.BytesIO(transparent)) as image:
            self.assertEqual("RGBA", image.mode)
            rgba = np.asarray(image)
        self.assertEqual(0, int(rgba[0, 0, 3]))
        self.assertEqual(255, int(rgba[240, 360, 3]))
        self.assertTrue(np.any((rgba[..., :3] == 255).all(axis=-1) & (rgba[..., 3] == 255)))

    def test_svg_annotations_are_text_and_are_escaped(self) -> None:
        blank = Image.new("L", (480, 320), 255)
        buffer = io.BytesIO()
        blank.save(buffer, "PNG")
        annotations = [
            {"label": "Left & <button>", "tx": 360, "ty": 240, "bx": 90, "by": 80},
            {"label": "Wheel", "tx": 200, "ty": 100, "bx": 300, "by": 280},
        ]
        svg = core.render_svg(buffer.getvalue(), "transparent", 0.5, annotations, 28)
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))
        self.assertNotIn("<rect", svg)
        self.assertIn("&amp;", svg)
        self.assertIn("&lt;button&gt;", svg)
        self.assertNotIn("<button>", svg)
        labels = [
            node.text
            for node in root.iter()
            if node.tag.endswith("text") and node.attrib.get("fill") == "#000000"
        ]
        numbers = [
            node.text
            for node in root.iter()
            if node.tag.endswith("text") and node.attrib.get("fill") == "#ffffff"
        ]
        self.assertEqual(["Left & <button>", "Wheel"], labels)
        self.assertEqual(["1", "2"], numbers)
        circles = [node for node in root.iter() if node.tag.endswith("circle")]
        lines = [node for node in root.iter() if node.tag.endswith("line")]
        self.assertEqual(4, len(circles))
        self.assertEqual(2, len(lines))
        self.assertIn('font-size="28"', svg)

    def test_ico_with_annotations_keeps_standard_sizes(self) -> None:
        blank = Image.new("L", (480, 320), 255)
        buffer = io.BytesIO()
        blank.save(buffer, "PNG")
        annotations = [{"label": "Left", "tx": 360, "ty": 240, "bx": 90, "by": 80}]
        plain = core.render_ico(buffer.getvalue(), "transparent")
        annotated = core.render_ico(buffer.getvalue(), "transparent", annotations, 28)
        self.assertNotEqual(plain, annotated)
        with Image.open(io.BytesIO(annotated)) as image:
            self.assertEqual("ICO", image.format)
            self.assertIn((256, 256), set(image.info.get("sizes", [])))

    def test_ico_has_standard_sizes(self) -> None:
        result = core.process_image(self.normalized, "color_illustration")
        ico = core.render_ico(result.png, "transparent")
        with Image.open(io.BytesIO(ico)) as image:
            self.assertEqual("ICO", image.format)
            sizes = set(image.info.get("sizes", []))
            for size in ((16, 16), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)):
                self.assertIn(size, sizes)


if __name__ == "__main__":
    unittest.main()
