"""Line Art Studio core: color image -> print-ready black/white line art.

Built on the MIT-licensed ``lineartization`` package (pure OpenCV + scikit-image).
Also provides SVG tracing (OpenCV contours) and multi-size ICO rendering (Pillow).
"""

from __future__ import annotations

import base64
import binascii
import io
import math
import os
import time
import xml.sax.saxutils as saxutils
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError
from lineartization import LineArtConfig, extract_lineart

VERSION = "1.2.0"
MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_INPUT_PIXELS = 30_000_000
MAX_INPUT_SIDE = 10_000
MAX_PROCESS_PIXELS = 64_000_000
MAX_UPSCALE = 4
AUTO_UPSCALE_TARGET = 1200
DEFAULT_PADDING = 24
DEFAULT_PRESET = "color_illustration"
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP", "BMP"}
ICO_SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]
MAX_ANNOTATIONS = 60
MAX_ANNOTATION_LABEL = 80
MIN_ANNOTATION_FONT = 10
MAX_ANNOTATION_FONT = 300
DEFAULT_ANNOTATION_FONT_RATIO = 0.052
ANNOTATION_FONT_FAMILY = (
    "Microsoft YaHei, PingFang SC, Noto Sans CJK SC, Hiragino Sans GB, "
    "Segoe UI, Arial, sans-serif"
)
OPTION_KEYS = (
    "upscale",
    "line_width",
    "min_true_black",
    "min_kernel",
    "denoise",
    "enable_color_smoothing",
    "trim",
    "padding",
    "edge_assist",
)

PRESET_ORDER = ("color_illustration", "color_render", "clean_lineart", "black_scan")
PRESETS: dict[str, dict[str, Any]] = {
    "color_illustration": {
        "label": "彩色插画 / 说明书底图",
        "summary": "适合彩色插画、色块填充和带文字标注的说明书底图；输出保留笔画并做细化。",
        "method": "minimum",
        "upscale": "auto",
        "line_width": 2,
        "min_true_black": False,
        "min_kernel": 2,
        "denoise": "strong",
        "enable_color_smoothing": True,
        "trim": True,
        "padding": DEFAULT_PADDING,
        "edge_assist": False,
    },
    "color_render": {
        "label": "彩色渲染 / 硬表面",
        "summary": "适合带柔和渐变、阴影的产品渲染图；在 lineartization 结果上用 Canny 补齐低对比边缘（如侧键、接缝）。",
        "method": "minimum",
        "upscale": "auto",
        "line_width": 2,
        "min_true_black": False,
        "min_kernel": 2,
        "denoise": "strong",
        "enable_color_smoothing": True,
        "trim": True,
        "padding": DEFAULT_PADDING,
        "edge_assist": True,
    },
    "clean_lineart": {
        "label": "清晰线稿 / 海报",
        "summary": "适合本身已有清晰线条的高分辨率图；输出均匀的细线，细节最干净。",
        "method": "skeleton",
        "upscale": "auto",
        "line_width": 2,
        "min_true_black": False,
        "min_kernel": 2,
        "denoise": "strong",
        "enable_color_smoothing": True,
        "trim": True,
        "padding": DEFAULT_PADDING,
        "edge_assist": False,
    },
    "black_scan": {
        "label": "黑白扫描 / 手写",
        "summary": "适合黑墨线稿、手写稿和扫描件；过滤彩色与深色块，只保留真黑笔画。",
        "method": "minimum",
        "upscale": "auto",
        "line_width": 2,
        "min_true_black": True,
        "min_kernel": 2,
        "denoise": "strong",
        "enable_color_smoothing": True,
        "trim": True,
        "padding": DEFAULT_PADDING,
        "edge_assist": False,
    },
}
DENOISE_LEVELS = ("strong", "normal", "light", "none")


class LineArtError(Exception):
    """A user-facing line-art error with a stable code."""

    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


@dataclass
class LineArtResult:
    png: bytes
    width: int
    height: int
    ink_ratio: float
    elapsed_ms: int
    upscale: int
    options: dict[str, Any]
    warnings: list[str]


def _software_versions() -> dict[str, str]:
    from importlib import metadata

    versions: dict[str, str] = {}
    for label, package in (
        ("lineartization", "lineartization"),
        ("opencv", "opencv-python"),
        ("scikit-image", "scikit-image"),
        ("pillow", "pillow"),
        ("numpy", "numpy"),
    ):
        try:
            versions[label] = metadata.version(package)
        except metadata.PackageNotFoundError:
            versions[label] = "unknown"
    return versions


def public_config() -> dict[str, Any]:
    return {
        "version": VERSION,
        "default_preset": DEFAULT_PRESET,
        "presets": [
            {
                "id": preset_id,
                "label": PRESETS[preset_id]["label"],
                "summary": PRESETS[preset_id]["summary"],
                "method": PRESETS[preset_id]["method"],
                "defaults": {key: PRESETS[preset_id][key] for key in OPTION_KEYS},
            }
            for preset_id in PRESET_ORDER
        ],
        "options": {
            "upscale": ["auto", 1, 2, 3, 4],
            "line_width": {"min": 1, "max": 8, "step": 1},
            "min_kernel": {"min": 1, "max": 3, "step": 1},
            "denoise": list(DENOISE_LEVELS),
            "padding": {"min": 0, "max": 160, "step": 4},
        },
        "limits": {
            "max_upload_bytes": MAX_UPLOAD_BYTES,
            "max_input_pixels": MAX_INPUT_PIXELS,
            "max_input_side": MAX_INPUT_SIDE,
            "max_process_pixels": MAX_PROCESS_PIXELS,
            "max_upscale": MAX_UPSCALE,
            "allowed_formats": sorted(ALLOWED_FORMATS),
            "ico_sizes": [size for size, _ in ICO_SIZES],
        },
        "annotations": {
            "max_count": MAX_ANNOTATIONS,
            "max_label_length": MAX_ANNOTATION_LABEL,
            "font_size": {
                "min": MIN_ANNOTATION_FONT,
                "max": MAX_ANNOTATION_FONT,
                "default_ratio": DEFAULT_ANNOTATION_FONT_RATIO,
            },
        },
        "software": _software_versions(),
    }


def _require_bool(value: Any, name: str) -> bool:
    if not isinstance(value, bool):
        raise LineArtError("invalid_option", f"{name} 必须是 true 或 false。")
    return value


def _require_int(value: Any, name: str, minimum: int, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise LineArtError("invalid_option", f"{name} 必须是整数。")
    if not minimum <= value <= maximum:
        raise LineArtError("invalid_option", f"{name} 必须在 {minimum} 到 {maximum} 之间。")
    return value


def resolve_options(preset: str, overrides: dict[str, Any] | None = None) -> dict[str, Any]:
    if not isinstance(preset, str) or preset not in PRESETS:
        raise LineArtError("invalid_preset", "未知的提取预设。")
    if overrides is None:
        overrides = {}
    if not isinstance(overrides, dict):
        raise LineArtError("invalid_option", "options 必须是 JSON 对象。")
    unknown = sorted(set(overrides) - set(OPTION_KEYS))
    if unknown:
        raise LineArtError("invalid_option", "未知的参数：" + "、".join(unknown))

    options: dict[str, Any] = {key: PRESETS[preset][key] for key in OPTION_KEYS}
    if "upscale" in overrides:
        value = overrides["upscale"]
        if value == "auto":
            options["upscale"] = "auto"
        elif isinstance(value, str) and value.isdigit():
            value = int(value)
            options["upscale"] = _require_int(value, "upscale", 1, MAX_UPSCALE)
        else:
            options["upscale"] = _require_int(value, "upscale", 1, MAX_UPSCALE)
    if "line_width" in overrides:
        options["line_width"] = _require_int(overrides["line_width"], "line_width", 1, 8)
    if "min_kernel" in overrides:
        options["min_kernel"] = _require_int(overrides["min_kernel"], "min_kernel", 1, 3)
    if "min_true_black" in overrides:
        options["min_true_black"] = _require_bool(overrides["min_true_black"], "min_true_black")
    if "enable_color_smoothing" in overrides:
        options["enable_color_smoothing"] = _require_bool(
            overrides["enable_color_smoothing"], "enable_color_smoothing"
        )
    if "trim" in overrides:
        options["trim"] = _require_bool(overrides["trim"], "trim")
    if "padding" in overrides:
        options["padding"] = _require_int(overrides["padding"], "padding", 0, 160)
    if "denoise" in overrides:
        if overrides["denoise"] not in DENOISE_LEVELS:
            raise LineArtError("invalid_option", "denoise 必须是 strong / normal / light / none。")
        options["denoise"] = overrides["denoise"]
    if "edge_assist" in overrides:
        options["edge_assist"] = _require_bool(overrides["edge_assist"], "edge_assist")

    options["preset"] = preset
    options["method"] = PRESETS[preset]["method"]
    options["label"] = PRESETS[preset]["label"]
    return options


def decode_base64_image(value: Any) -> bytes:
    if not isinstance(value, str) or not value.strip():
        raise LineArtError("invalid_upload", "缺少图片数据。")
    payload = value.strip()
    if payload.startswith("data:"):
        comma = payload.find(",")
        if comma < 0:
            raise LineArtError("invalid_upload", "图片数据格式不正确。")
        payload = payload[comma + 1 :]
    try:
        return base64.b64decode(payload, validate=True)
    except (binascii.Error, ValueError):
        raise LineArtError("invalid_upload", "图片数据不是有效的 base64。") from None


def _safe_filename(filename: Any) -> str:
    if not isinstance(filename, str):
        filename = "image"
    filename = filename.replace("\\", "/").rsplit("/", 1)[-1].strip()
    filename = "".join(ch for ch in filename if ch >= " " and ch not in '<>:"|?*')
    if not filename:
        filename = "image"
    if len(filename) > 140:
        stem, dot, suffix = filename.rpartition(".")
        filename = (stem[:110].rstrip() + "." + suffix[:12]) if dot else filename[:140]
    return filename


def normalize_upload(data: bytes, filename: str = "image") -> tuple[bytes, dict[str, Any]]:
    """Validate, EXIF-orient and flatten an uploaded image to RGB PNG bytes."""
    if not isinstance(data, (bytes, bytearray)) or not data:
        raise LineArtError("invalid_upload", "图片文件为空。")
    if len(data) > MAX_UPLOAD_BYTES:
        raise LineArtError("upload_too_large", f"图片超过 {MAX_UPLOAD_BYTES // (1024 * 1024)} MB 限制。", 413)
    try:
        with Image.open(io.BytesIO(data)) as probe:
            image_format = (probe.format or "").upper()
            if image_format not in ALLOWED_FORMATS:
                raise LineArtError("unsupported_format", "仅支持 PNG、JPG、WebP、BMP 图片。")
            probe.verify()
        with Image.open(io.BytesIO(data)) as source:
            source.seek(0)
            image = ImageOps.exif_transpose(source)
            if image.width > MAX_INPUT_SIDE or image.height > MAX_INPUT_SIDE:
                raise LineArtError("image_too_large", f"图片边长超过 {MAX_INPUT_SIDE} px 限制。", 413)
            if image.width * image.height > MAX_INPUT_PIXELS:
                raise LineArtError("image_too_large", "图片像素数过大，请先缩小后再上传。", 413)
            if image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info):
                rgba = image.convert("RGBA")
                background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
                background.alpha_composite(rgba)
                image = background.convert("RGB")
            else:
                image = image.convert("RGB")
    except LineArtError:
        raise
    except (UnidentifiedImageError, OSError, ValueError):
        raise LineArtError("invalid_image", "无法读取图片，请确认文件是有效的图片。") from None

    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue(), {
        "width": image.width,
        "height": image.height,
        "format": image_format,
        "filename": _safe_filename(filename),
    }


def _load_rgb(png_bytes: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(png_bytes)) as image:
            return image.convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise LineArtError("invalid_image", "无法读取已上传的图片。") from None


def _resolve_upscale(width: int, height: int, mode: Any) -> int:
    if mode == "auto":
        long_edge = max(width, height)
        factor = max(1, math.ceil(AUTO_UPSCALE_TARGET / max(1, long_edge)))
        factor = min(factor, MAX_UPSCALE)
    else:
        factor = int(mode)
    if factor < 1 or factor > MAX_UPSCALE:
        raise LineArtError("invalid_option", f"放大倍数必须在 1 到 {MAX_UPSCALE} 之间。")
    if (width * factor) * (height * factor) > MAX_PROCESS_PIXELS:
        raise LineArtError("upscale_too_large", "放大后的像素数过大，请降低放大倍数。", 413)
    return factor


def _edge_assist_lines(line: np.ndarray, rgb: np.ndarray) -> np.ndarray:
    """Add thin edges detected by Canny where lineartization found no line.

    Low-contrast boundaries in gradient renders (side buttons, seams) are often
    lost by the minimum/Otsu path. Canny on the upscaled luminance recovers
    them; only edges at least a few pixels away from an existing lineart ink
    stroke are added, so the main clean contours stay unchanged.
    """
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY)
    edges = cv2.Canny(cv2.GaussianBlur(gray, (3, 3), 0), 20, 60)
    count, labels, stats, _centroids = cv2.connectedComponentsWithStats(edges, 8)
    keep = np.zeros_like(edges)
    for index in range(1, count):
        if stats[index, cv2.CC_STAT_AREA] >= 18:
            keep[labels == index] = 255
    edge_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    thick_edges = cv2.dilate(keep, edge_kernel)
    base_ink = np.where(line < 128, 255, 0).astype(np.uint8)
    exclude_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
    near_base = cv2.dilate(base_ink, exclude_kernel)
    added = cv2.bitwise_and(thick_edges, cv2.bitwise_not(near_base))
    close_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    added = cv2.morphologyEx(added, cv2.MORPH_CLOSE, close_kernel)
    combined = cv2.bitwise_or(base_ink, added)
    return np.where(combined > 0, 0, 255).astype(np.uint8)


def process_image(
    image_png: bytes,
    preset: str = DEFAULT_PRESET,
    overrides: dict[str, Any] | None = None,
) -> LineArtResult:
    options = resolve_options(preset, overrides)
    image = _load_rgb(image_png)
    factor = _resolve_upscale(image.width, image.height, options["upscale"])
    if factor > 1:
        image = image.resize((image.width * factor, image.height * factor), Image.Resampling.LANCZOS)

    started = time.perf_counter()
    rgb = np.asarray(image, dtype=np.uint8)
    bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
    config = LineArtConfig(
        method=options["method"],
        line_width=options["line_width"],
        min_true_black=options["min_true_black"],
        min_kernel=options["min_kernel"],
        denoise=options["denoise"],
        enable_color_smoothing=options["enable_color_smoothing"],
    )
    try:
        extracted = extract_lineart(bgr, config, verbose=False)
    except Exception as exc:  # noqa: BLE001 - surface a concise message to the user
        raise LineArtError("processing_failed", f"线稿提取失败：{exc}") from exc
    line = np.asarray(extracted)
    if line.ndim == 3:
        line = cv2.cvtColor(line, cv2.COLOR_BGR2GRAY)
    line = np.where(line < 128, 0, 255).astype(np.uint8)
    if options["edge_assist"]:
        line = _edge_assist_lines(line, rgb)

    ink = line < 128
    ink_ratio = float(ink.mean()) if ink.size else 0.0
    warnings: list[str] = []
    if ink_ratio == 0.0:
        warnings.append("没有检测到明显线条。可以切换提取预设，或提高放大倍数后重试。")
    elif ink_ratio > 0.45:
        warnings.append("黑色区域占比较高，可能保留了较大色块；可以尝试切换预设或启用真黑过滤。")
    elif ink_ratio < 0.001:
        warnings.append("检测到的线条很少，结果可能缺线；可以尝试切换预设或提高放大倍数。")

    if options["trim"] and ink.any():
        ys, xs = np.where(ink)
        padding = options["padding"]
        x0 = max(0, int(xs.min()) - padding)
        y0 = max(0, int(ys.min()) - padding)
        x1 = min(line.shape[1], int(xs.max()) + padding + 1)
        y1 = min(line.shape[0], int(ys.max()) + padding + 1)
        line = line[y0:y1, x0:x1]

    png_buffer = io.BytesIO()
    Image.fromarray(line, mode="L").save(png_buffer, format="PNG", optimize=True)
    return LineArtResult(
        png=png_buffer.getvalue(),
        width=int(line.shape[1]),
        height=int(line.shape[0]),
        ink_ratio=round(ink_ratio, 6),
        elapsed_ms=int(round((time.perf_counter() - started) * 1000)),
        upscale=factor,
        options=options,
        warnings=warnings,
    )


def _line_image(line_png: bytes) -> Image.Image:
    try:
        with Image.open(io.BytesIO(line_png)) as image:
            return image.convert("L")
    except (UnidentifiedImageError, OSError):
        raise LineArtError("invalid_result", "无法读取线稿结果。") from None


def default_annotation_font_size(width: int, height: int) -> int:
    """Choose a readable default label size relative to the shortest canvas side."""
    shortest = max(1, min(int(width), int(height)))
    size = int(round(shortest * DEFAULT_ANNOTATION_FONT_RATIO))
    return max(MIN_ANNOTATION_FONT, min(MAX_ANNOTATION_FONT, size))


def _annotation_coordinate(value: Any, name: str, upper: int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise LineArtError("invalid_annotation", f"标注坐标 {name} 必须是数字。")
    number = float(value)
    if not math.isfinite(number):
        raise LineArtError("invalid_annotation", f"标注坐标 {name} 必须是有限数字。")
    if number < 0 or number > float(upper):
        raise LineArtError(
            "invalid_annotation",
            f"标注坐标 {name} 必须在 0 到 {upper} 之间。",
        )
    return round(number, 2)


def normalize_annotations(
    raw: Any,
    width: int,
    height: int,
    font_size: int | None = None,
) -> tuple[list[dict[str, Any]], int]:
    """Validate callout annotations and return cleaned copies plus the resolved font size."""
    if font_size is None:
        resolved_font = default_annotation_font_size(width, height)
    else:
        if isinstance(font_size, bool) or not isinstance(font_size, int):
            raise LineArtError("invalid_annotation", "标注字号必须是整数。")
        if not MIN_ANNOTATION_FONT <= font_size <= MAX_ANNOTATION_FONT:
            raise LineArtError(
                "invalid_annotation",
                f"标注字号必须在 {MIN_ANNOTATION_FONT} 到 {MAX_ANNOTATION_FONT} 之间。",
            )
        resolved_font = font_size

    if raw is None:
        raw = []
    if not isinstance(raw, list):
        raise LineArtError("invalid_annotation", "annotations 必须是数组。")
    if len(raw) > MAX_ANNOTATIONS:
        raise LineArtError(
            "invalid_annotation",
            f"一次最多导出 {MAX_ANNOTATIONS} 条标注。",
        )

    cleaned: list[dict[str, Any]] = []
    for index, item in enumerate(raw, start=1):
        if not isinstance(item, dict):
            raise LineArtError("invalid_annotation", f"第 {index} 条标注格式不正确。")
        label = item.get("label")
        if not isinstance(label, str):
            raise LineArtError("invalid_annotation", f"第 {index} 条标注缺少文字。")
        label = " ".join(label.split())
        if not label:
            raise LineArtError("invalid_annotation", f"第 {index} 条标注文字不能为空。")
        if len(label) > MAX_ANNOTATION_LABEL:
            raise LineArtError(
                "invalid_annotation",
                f"第 {index} 条标注文字不能超过 {MAX_ANNOTATION_LABEL} 个字符。",
            )
        cleaned.append(
            {
                "label": label,
                "tx": _annotation_coordinate(item.get("tx"), "tx", width),
                "ty": _annotation_coordinate(item.get("ty"), "ty", height),
                "bx": _annotation_coordinate(item.get("bx"), "bx", width),
                "by": _annotation_coordinate(item.get("by"), "by", height),
            }
        )
    return cleaned, resolved_font


def _annotation_font_candidates() -> list[str]:
    candidates: list[str] = []
    override = os.environ.get("LINEART_ANNOTATION_FONT", "").strip()
    if override:
        candidates.append(override)
    if os.name == "nt":
        windir = os.environ.get("WINDIR") or os.environ.get("SystemRoot") or r"C:\Windows"
        fonts = Path(windir) / "Fonts"
        candidates.extend(
            str(fonts / name)
            for name in (
                "msyhbd.ttc",
                "msyh.ttc",
                "simhei.ttf",
                "simsun.ttc",
                "arialbd.ttf",
                "arial.ttf",
            )
        )
    candidates.extend(
        [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Medium.ttc",
            "/Library/Fonts/Arial Unicode.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Bold.ttc",
            "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        ]
    )
    return candidates


@lru_cache(maxsize=1)
def _find_annotation_font_path() -> str | None:
    for candidate in _annotation_font_candidates():
        try:
            if Path(candidate).is_file():
                return str(candidate)
        except OSError:
            continue
    return None


def _load_annotation_font(font_size: int) -> tuple[ImageFont.FreeTypeFont | ImageFont.ImageFont, int]:
    """Load an annotation font and a small faux-bold stroke when only a regular face exists."""
    path = _find_annotation_font_path()
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont
    if path:
        try:
            font = ImageFont.truetype(path, font_size)
        except OSError:
            path = None
            font = _fallback_annotation_font(font_size)
    else:
        font = _fallback_annotation_font(font_size)
    lowered = (path or "").lower()
    looks_bold = any(token in lowered for token in ("bold", "bd", "simhei", "pingfang", "heiti", "black", "heavy"))
    stroke_width = 0 if looks_bold else max(1, int(round(font_size * 0.018)))
    return font, stroke_width


def _fallback_annotation_font(font_size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=max(1, font_size))
    except TypeError:  # Pillow < 10.1 has no size argument for the default font.
        return ImageFont.load_default()


@dataclass(frozen=True)
class _AnnotationMetrics:
    badge_radius: float
    label_gap: float
    dot_radius: float
    line_width: int
    number_font_size: int
    label_half_height: float


def _annotation_metrics(font_size: int) -> _AnnotationMetrics:
    return _AnnotationMetrics(
        badge_radius=max(8.0, float(round(font_size * 0.62))),
        label_gap=max(4.0, float(round(font_size * 0.28))),
        dot_radius=max(2.0, float(round(font_size * 0.11))),
        line_width=max(1, int(round(font_size * 0.06))),
        number_font_size=max(8, int(round(font_size * 0.82))),
        label_half_height=max(float(round(font_size * 0.62)), font_size * 0.55),
    )


def _annotation_text_width(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    stroke_width: int = 0,
) -> float:
    box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    return max(0.0, float(box[2] - box[0]))


def _annotation_text_origin(
    draw: ImageDraw.ImageDraw,
    text: str,
    x: float,
    y: float,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    stroke_width: int,
    centered: bool,
) -> tuple[float, float]:
    box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    if centered:
        return x - (box[0] + box[2]) / 2.0, y - (box[1] + box[3]) / 2.0
    return x - box[0], y - (box[1] + box[3]) / 2.0


def _leader_start(
    tx: float,
    ty: float,
    bx: float,
    by: float,
    text_width: float,
    font_size: int,
    metrics: _AnnotationMetrics,
) -> tuple[float, float]:
    """Start the leader line from the closer outer edge of the badge+label box."""
    left = bx - metrics.badge_radius
    right = bx + metrics.badge_radius + metrics.label_gap + text_width
    top = by - metrics.label_half_height
    bottom = by + metrics.label_half_height
    margin = max(2.0, float(round(font_size * 0.12)))
    if tx > right:
        return right + margin, by
    if tx < left:
        return left - margin, by
    clamped_x = min(max(tx, left), right)
    if ty >= by:
        return clamped_x, bottom + margin
    return clamped_x, top - margin


def _draw_annotations(image: Image.Image, annotations: list[dict[str, Any]], font_size: int) -> None:
    draw = ImageDraw.Draw(image)
    metrics = _annotation_metrics(font_size)
    label_font, label_stroke = _load_annotation_font(font_size)
    number_font, number_stroke = _load_annotation_font(metrics.number_font_size)
    ink = (0, 0, 0) if image.mode == "RGB" else (0, 0, 0, 255)
    white = (255, 255, 255) if image.mode == "RGB" else (255, 255, 255, 255)
    for index, annotation in enumerate(annotations, start=1):
        tx, ty = annotation["tx"], annotation["ty"]
        bx, by = annotation["bx"], annotation["by"]
        label = annotation["label"]
        text_width = _annotation_text_width(draw, label, label_font, label_stroke)
        start_x, start_y = _leader_start(tx, ty, bx, by, text_width, font_size, metrics)
        draw.line((start_x, start_y, tx, ty), fill=ink, width=metrics.line_width)
        radius = metrics.dot_radius
        draw.ellipse((tx - radius, ty - radius, tx + radius, ty + radius), fill=ink)
        radius = metrics.badge_radius
        draw.ellipse((bx - radius, by - radius, bx + radius, by + radius), fill=ink)
        number = str(index)
        origin_x, origin_y = _annotation_text_origin(
            draw, number, bx, by, number_font, number_stroke, centered=True
        )
        draw.text(
            (origin_x, origin_y),
            number,
            font=number_font,
            fill=white,
            stroke_width=number_stroke,
            stroke_fill=white if number_stroke else None,
        )
        label_x = bx + metrics.badge_radius + metrics.label_gap
        origin_x, origin_y = _annotation_text_origin(
            draw, label, label_x, by, label_font, label_stroke, centered=False
        )
        draw.text(
            (origin_x, origin_y),
            label,
            font=label_font,
            fill=ink,
            stroke_width=label_stroke,
            stroke_fill=ink if label_stroke else None,
        )


def _format_svg_number(value: float) -> str:
    rendered = f"{float(value):.2f}".rstrip("0").rstrip(".")
    return rendered if rendered not in {"", "-0"} else "0"


def _render_svg_annotations(annotations: list[dict[str, Any]], font_size: int) -> str:
    metrics = _annotation_metrics(font_size)
    label_font, label_stroke = _load_annotation_font(font_size)
    measure_image = Image.new("L", (1, 1), 255)
    measure_draw = ImageDraw.Draw(measure_image)
    parts: list[str] = []
    for index, annotation in enumerate(annotations, start=1):
        tx, ty = annotation["tx"], annotation["ty"]
        bx, by = annotation["bx"], annotation["by"]
        label = annotation["label"]
        text_width = _annotation_text_width(measure_draw, label, label_font, label_stroke)
        start_x, start_y = _leader_start(tx, ty, bx, by, text_width, font_size, metrics)
        label_x = bx + metrics.badge_radius + metrics.label_gap
        parts.extend(
            [
                '<g class="annotation">',
                (
                    f'<line x1="{_format_svg_number(start_x)}" y1="{_format_svg_number(start_y)}" '
                    f'x2="{_format_svg_number(tx)}" y2="{_format_svg_number(ty)}" '
                    f'stroke="#000000" stroke-width="{metrics.line_width}" stroke-linecap="round"/>'
                ),
                (
                    f'<circle cx="{_format_svg_number(tx)}" cy="{_format_svg_number(ty)}" '
                    f'r="{_format_svg_number(metrics.dot_radius)}" fill="#000000"/>'
                ),
                (
                    f'<circle cx="{_format_svg_number(bx)}" cy="{_format_svg_number(by)}" '
                    f'r="{_format_svg_number(metrics.badge_radius)}" fill="#000000"/>'
                ),
                (
                    f'<text x="{_format_svg_number(bx)}" y="{_format_svg_number(by)}" '
                    'text-anchor="middle" dominant-baseline="central" fill="#ffffff" '
                    f'font-family="{ANNOTATION_FONT_FAMILY}" font-size="{metrics.number_font_size}" '
                    f'font-weight="700">{index}</text>'
                ),
                (
                    f'<text x="{_format_svg_number(label_x)}" y="{_format_svg_number(by)}" '
                    'dominant-baseline="central" fill="#000000" '
                    f'font-family="{ANNOTATION_FONT_FAMILY}" font-size="{font_size}" '
                    f'font-weight="700">{saxutils.escape(label)}</text>'
                ),
                "</g>",
            ]
        )
    return "\n".join(parts)


def render_png(
    line_png: bytes,
    background: str = "white",
    annotations: Any = None,
    font_size: int | None = None,
) -> bytes:
    if background not in {"white", "transparent"}:
        raise LineArtError("invalid_background", "背景必须是 white 或 transparent。")
    image = _line_image(line_png)
    cleaned, resolved_font = normalize_annotations(annotations, image.width, image.height, font_size)
    if not cleaned:
        if background == "white":
            return line_png
        gray = np.asarray(image, dtype=np.uint8)
        rgba = np.zeros((gray.shape[0], gray.shape[1], 4), dtype=np.uint8)
        rgba[..., 3] = 255 - gray
        output = io.BytesIO()
        Image.fromarray(rgba, mode="RGBA").save(output, format="PNG", optimize=True)
        return output.getvalue()

    gray = np.asarray(image, dtype=np.uint8)
    if background == "white":
        rgb = np.stack((gray, gray, gray), axis=-1)
        annotated: Image.Image = Image.fromarray(rgb, mode="RGB")
    else:
        rgba = np.zeros((gray.shape[0], gray.shape[1], 4), dtype=np.uint8)
        rgba[..., 3] = 255 - gray
        annotated = Image.fromarray(rgba, mode="RGBA")
    _draw_annotations(annotated, cleaned, resolved_font)
    output = io.BytesIO()
    annotated.save(output, format="PNG", optimize=True)
    return output.getvalue()


def render_svg(
    line_png: bytes,
    background: str = "white",
    simplify: float = 0.5,
    annotations: Any = None,
    font_size: int | None = None,
) -> str:
    """Trace dark regions into filled SVG paths (vector outline, not centerline strokes)."""
    if background not in {"white", "transparent"}:
        raise LineArtError("invalid_background", "背景必须是 white 或 transparent。")
    image = _line_image(line_png)
    gray = np.asarray(image, dtype=np.uint8)
    height, width = gray.shape
    cleaned, resolved_font = normalize_annotations(annotations, width, height, font_size)
    ink = np.where(gray < 128, 255, 0).astype(np.uint8)
    contours, _hierarchy = cv2.findContours(ink, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
    parts: list[str] = []
    epsilon = max(0.35, float(simplify))
    for contour in contours:
        if len(contour) < 3:
            continue
        simplified = cv2.approxPolyDP(contour, epsilon, True)
        if len(simplified) < 3:
            continue
        points = simplified.reshape(-1, 2)
        commands = [f"M{int(points[0][0])} {int(points[0][1])}"]
        commands.extend(f"L{int(x)} {int(y)}" for x, y in points[1:])
        commands.append("Z")
        parts.append(" ".join(commands))
    background_rect = "" if background == "transparent" else f'<rect width="{width}" height="{height}" fill="#ffffff"/>'
    path = f'<path d="{" ".join(parts)}" fill="#000000" fill-rule="evenodd"/>' if parts else ""
    annotation_block = _render_svg_annotations(cleaned, resolved_font) if cleaned else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n{background_rect}\n{path}\n{annotation_block}\n</svg>\n'
    )


def render_ico(
    line_png: bytes,
    background: str = "white",
    annotations: Any = None,
    font_size: int | None = None,
) -> bytes:
    """Create a square, multi-size Windows icon from the line art."""
    if background not in {"white", "transparent"}:
        raise LineArtError("invalid_background", "背景必须是 white 或 transparent。")
    image = _line_image(line_png)
    cleaned, _resolved_font = normalize_annotations(annotations, image.width, image.height, font_size)
    if cleaned:
        with Image.open(io.BytesIO(render_png(line_png, background, cleaned, font_size))) as rendered:
            decorated = rendered.convert("RGBA")
        base_image = np.asarray(decorated, dtype=np.uint8)
        height, width = decorated.height, decorated.width
    else:
        gray = np.asarray(image, dtype=np.uint8)
        height, width = gray.shape
        if background == "transparent":
            base_image = np.zeros((height, width, 4), dtype=np.uint8)
            base_image[..., 3] = 255 - gray
        else:
            base_image = np.full((height, width, 4), 255, dtype=np.uint8)
    side = max(width, height, 1)
    canvas = np.zeros((side, side, 4), dtype=np.uint8)
    if background != "transparent":
        canvas[..., :] = 255
    x_offset = (side - width) // 2
    y_offset = (side - height) // 2
    canvas[y_offset : y_offset + height, x_offset : x_offset + width] = base_image
    icon = Image.fromarray(canvas, mode="RGBA")
    output = io.BytesIO()
    try:
        icon.save(output, format="ICO", sizes=ICO_SIZES)
    except Exception as exc:  # noqa: BLE001
        raise LineArtError("icon_failed", f"生成 ICO 失败：{exc}") from exc
    return output.getvalue()
