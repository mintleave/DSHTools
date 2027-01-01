#!/usr/bin/env python
"""Command-line wrapper for Line Art Studio."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import lineart_core as core


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="把彩色图片转换成说明书用的黑白线稿（PNG / SVG / ICO）。",
    )
    parser.add_argument("input", help="输入图片路径（PNG/JPG/WebP/BMP）")
    parser.add_argument("output", nargs="?", help="输出文件路径；省略时与输入同目录")
    parser.add_argument(
        "--preset",
        default=core.DEFAULT_PRESET,
        choices=core.PRESET_ORDER,
        help=f"提取预设，默认 {core.DEFAULT_PRESET}",
    )
    parser.add_argument("--format", dest="output_format", choices=("png", "svg", "ico"), help="输出格式")
    parser.add_argument("--transparent", action="store_true", help="导出透明背景（PNG/SVG/ICO）")
    parser.add_argument("--upscale", default=None, help="auto 或 1-4")
    parser.add_argument("--line-width", type=int, default=None, help="skeleton 线宽 1-8")
    parser.add_argument("--min-kernel", type=int, default=None, help="minimum 最小滤镜半径 1-3")
    parser.add_argument("--denoise", choices=core.DENOISE_LEVELS, default=None)
    parser.add_argument("--true-black", dest="true_black", action="store_true", default=None,
                        help="minimum 模式启用真黑过滤")
    parser.add_argument("--no-true-black", dest="true_black", action="store_false",
                        help="minimum 模式关闭真黑过滤")
    parser.add_argument("--color-smoothing", dest="color_smoothing", action="store_true", default=None,
                        help="skeleton 模式启用彩色平滑")
    parser.add_argument("--no-color-smoothing", dest="color_smoothing", action="store_false",
                        help="skeleton 模式关闭彩色平滑")
    parser.add_argument("--trim", dest="trim", action="store_true", default=None, help="裁掉空白边")
    parser.add_argument("--no-trim", dest="trim", action="store_false", help="保留原始画布")
    parser.add_argument("--padding", type=int, default=None, help="裁边后留白像素，0-160")
    parser.add_argument("--edge-assist", dest="edge_assist", action="store_true", default=None,
                        help="用 Canny 补齐渐变/低对比边缘（彩色渲染图可明显改善侧键、接缝）")
    parser.add_argument("--no-edge-assist", dest="edge_assist", action="store_false",
                        help="关闭边缘增强")
    parser.add_argument("--simplify", type=float, default=0.5, help="SVG 轮廓简化阈值（像素）")
    parser.add_argument("--json", action="store_true", help="只输出 JSON 摘要")
    return parser


def _infer_format(output: Path, explicit: str | None) -> str:
    if explicit:
        return explicit
    suffix = output.suffix.lower()
    if suffix == ".svg":
        return "svg"
    if suffix == ".ico":
        return "ico"
    if suffix in {".png", ".jpg", ".jpeg", ".webp", ".bmp"}:
        return "png"
    return "png"


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    input_path = Path(args.input).expanduser()
    if not input_path.is_file():
        print(f"error: 输入文件不存在：{input_path}", file=sys.stderr)
        return 1
    output_path = Path(args.output).expanduser() if args.output else input_path.with_name(input_path.stem + "-lineart.png")
    output_format = _infer_format(output_path, args.output_format)
    if output_format != "png" and output_path.suffix.lower() != f".{output_format}":
        output_path = output_path.with_suffix(f".{output_format}")
    if not args.output:
        output_path = input_path.with_name(input_path.stem + "-lineart." + ("svg" if output_format == "svg" else "ico" if output_format == "ico" else "png"))

    overrides: dict[str, object] = {}
    mapping = {
        "upscale": args.upscale,
        "line_width": args.line_width,
        "min_kernel": args.min_kernel,
        "denoise": args.denoise,
        "min_true_black": args.true_black,
        "enable_color_smoothing": args.color_smoothing,
        "trim": args.trim,
        "padding": args.padding,
        "edge_assist": args.edge_assist,
    }
    overrides.update({key: value for key, value in mapping.items() if value is not None})
    try:
        data = input_path.read_bytes()
        normalized_png, _info = core.normalize_upload(data, input_path.name)
        result = core.process_image(normalized_png, preset=args.preset, overrides=overrides)
        if output_format == "png":
            payload = core.render_png(result.png, "transparent" if args.transparent else "white")
        elif output_format == "svg":
            payload = core.render_svg(result.png, "transparent" if args.transparent else "white", simplify=args.simplify).encode("utf-8")
        else:
            payload = core.render_ico(result.png, "transparent" if args.transparent else "white")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(payload)
    except core.LineArtError as exc:
        print(f"error [{exc.code}]: {exc.message}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: 无法读写文件：{exc}", file=sys.stderr)
        return 1

    summary = {
        "ok": True,
        "input": str(input_path),
        "output": str(output_path),
        "format": output_format,
        "preset": result.options["preset"],
        "method": result.options["method"],
        "width": result.width,
        "height": result.height,
        "upscale": result.upscale,
        "ink_ratio": result.ink_ratio,
        "elapsed_ms": result.elapsed_ms,
        "transparent": bool(args.transparent),
        "warnings": result.warnings,
    }
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        print(f"saved {output_path} ({output_format.upper()}, {result.width}x{result.height}, {len(payload)} bytes)")
        print(f"preset={result.options['preset']} method={result.options['method']} upscale={result.upscale}x ink={result.ink_ratio:.2%} time={result.elapsed_ms}ms")
        for warning in result.warnings:
            print("warning: " + warning)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
