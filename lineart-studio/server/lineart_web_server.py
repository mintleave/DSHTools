#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Line Art Studio local web server.

Serves the browser workbench and processes images entirely on this machine.
All uploaded images and results live in an in-memory LRU cache; nothing is
written to disk and nothing is sent to an external service.

Security boundary mirrors the other DSHTools workbenches: loopback only, strict
Host/Origin checks, JSON-only POST bodies, CSP and no request-content logging.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import secrets
import sys
import threading
import webbrowser
from collections import OrderedDict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, quote, urlsplit

TOOL_DIR = Path(__file__).resolve().parent.parent
WEB_DIR = TOOL_DIR / "web"
sys.path.insert(0, str(TOOL_DIR / "scripts"))

import lineart_core as core  # noqa: E402

VERSION = core.VERSION
DEFAULT_PORT = 8790
MAX_REQUEST_BYTES = 40 * 1024 * 1024
LOOPBACK_HOSTNAMES = {"127.0.0.1", "localhost", "::1"}
STATIC_FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/styles.css": ("styles.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "application/javascript; charset=utf-8"),
    "/favicon.svg": ("favicon.svg", "image/svg+xml"),
}
RESULT_PATH = re.compile(r"^/api/results/([A-Za-z0-9_-]{8,64})/(png|svg|ico)$")
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self'; style-src 'self'; "
        "connect-src 'self'; img-src 'self' data: blob:; font-src 'self'; "
        "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"
    ),
}


class ApiError(Exception):
    def __init__(self, code: str, message: str, status: int = 400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class MemoryStore:
    """Small bounded in-memory cache for source images and processed results."""

    def __init__(self, max_images: int = 6, max_results: int = 12):
        self._lock = threading.Lock()
        self._images: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._results: OrderedDict[str, dict[str, Any]] = OrderedDict()
        self._max_images = max_images
        self._max_results = max_results

    @staticmethod
    def _new_id(prefix: str) -> str:
        return prefix + secrets.token_urlsafe(12)

    def _prune(self, items: OrderedDict[str, Any], limit: int) -> None:
        while len(items) > limit:
            items.popitem(last=False)

    def put_image(self, png: bytes, info: dict[str, Any]) -> str:
        image_id = self._new_id("i_")
        with self._lock:
            self._images[image_id] = {"png": png, "info": info}
            self._prune(self._images, self._max_images)
        return image_id

    def get_image(self, image_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._images.get(image_id)
            if item is not None:
                self._images.move_to_end(image_id)
            return item

    def put_result(self, result: core.LineArtResult, filename: str) -> str:
        result_id = self._new_id("r_")
        with self._lock:
            self._results[result_id] = {
                "png": result.png,
                "width": result.width,
                "height": result.height,
                "filename": filename,
                "preset": result.options["preset"],
            }
            self._prune(self._results, self._max_results)
        return result_id

    def get_result(self, result_id: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._results.get(result_id)
            if item is not None:
                self._results.move_to_end(result_id)
            return item


def _safe_stem(filename: str) -> str:
    stem = Path(filename).stem.strip()
    stem = "".join(ch for ch in stem if ch >= " " and ch not in '<>:"/\\|?*').strip(" .")
    return stem or "lineart"


class LineArtHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, server_address: tuple[str, int], handler: type[BaseHTTPRequestHandler]):
        super().__init__(server_address, handler)
        self.store = MemoryStore()
        self.processing_lock = threading.Lock()


class LineArtHandler(BaseHTTPRequestHandler):
    server_version = f"LineArtStudio/{VERSION}"
    protocol_version = "HTTP/1.1"

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _request_allowed(self) -> bool:
        host_header = self.headers.get("Host", "")
        try:
            hostname = urlsplit("//" + host_header).hostname
        except ValueError:
            return False
        if hostname not in LOOPBACK_HOSTNAMES:
            return False
        origin = self.headers.get("Origin")
        if origin is not None:
            try:
                parsed = urlsplit(origin)
            except ValueError:
                return False
            if (
                parsed.scheme != "http"
                or parsed.hostname not in LOOPBACK_HOSTNAMES
                or parsed.port != self.server.server_port
            ):
                return False
        return True

    def _send_bytes(
        self,
        status: int,
        body: bytes,
        content_type: str,
        extra_headers: dict[str, str] | None = None,
    ) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for key, value in SECURITY_HEADERS.items():
            self.send_header(key, value)
        for key, value in (extra_headers or {}).items():
            self.send_header(key, value)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _send_json(self, payload: Any, status: int = 200) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(
            status,
            body,
            "application/json; charset=utf-8",
            {"Cache-Control": "no-store"},
        )

    def _send_text(self, status: int, message: str) -> None:
        self._send_bytes(
            status,
            message.encode("utf-8"),
            "text/plain; charset=utf-8",
            {"Cache-Control": "no-store"},
        )

    def _send_api_error(self, exc: Exception) -> None:
        if isinstance(exc, (ApiError, core.LineArtError)):
            code = exc.code
            status = exc.status
            message = exc.message
        else:
            code = "internal_error"
            status = 500
            message = "服务端处理失败，请稍后重试。"
        self._send_json({"error": message, "code": code}, status)

    def _read_json(self, max_bytes: int) -> dict[str, Any]:
        content_type = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
        if content_type != "application/json":
            raise ApiError("invalid_content_type", "请求需要使用 application/json。", 415)
        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            raise ApiError("invalid_request", "请求长度无效。") from None
        if length <= 0:
            raise ApiError("invalid_request", "请求内容为空。")
        if length > max_bytes:
            raise ApiError("request_too_large", "请求内容过大。", 413)
        raw = self.rfile.read(length)
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            raise ApiError("invalid_request", "请求内容不是有效的 JSON。") from None
        if not isinstance(payload, dict):
            raise ApiError("invalid_request", "请求格式错误：需要 JSON 对象。")
        return payload

    def do_GET(self) -> None:
        if not self._request_allowed():
            self._send_json({"error": "不允许的请求来源。", "code": "forbidden_origin"}, 403)
            return
        parsed = urlsplit(self.path)
        path = parsed.path
        if path == "/api/config":
            self._send_json(core.public_config())
            return

        match = RESULT_PATH.match(path)
        if match:
            result_id, output_format = match.groups()
            self._serve_result(result_id, output_format, parse_qs(parsed.query))
            return

        entry = STATIC_FILES.get(path)
        if entry is None:
            if path.startswith("/api/"):
                self._send_json({"error": "接口不存在。", "code": "not_found"}, 404)
            else:
                self._send_text(404, "Not found")
            return
        filename, content_type = entry
        try:
            body = (WEB_DIR / filename).read_bytes()
        except OSError:
            self._send_json({"error": "页面文件缺失，请重新获取完整工具目录。", "code": "missing_static"}, 500)
            return
        self._send_bytes(200, body, content_type, {"Cache-Control": "no-store"})

    def do_HEAD(self) -> None:
        if not self._request_allowed():
            self._send_json({"error": "不允许的请求来源。", "code": "forbidden_origin"}, 403)
            return
        entry = STATIC_FILES.get(urlsplit(self.path).path)
        if entry is None:
            self._send_text(404, "Not found")
            return
        filename, content_type = entry
        try:
            body = (WEB_DIR / filename).read_bytes()
        except OSError:
            self._send_json({"error": "页面文件缺失，请重新获取完整工具目录。", "code": "missing_static"}, 500)
            return
        self._send_bytes(200, body, content_type, {"Cache-Control": "no-store"})

    def do_OPTIONS(self) -> None:
        self._send_json({"error": "不支持跨域请求。", "code": "cors_disabled"}, 405)

    def do_POST(self) -> None:
        if not self._request_allowed():
            self._send_json({"error": "不允许的请求来源。", "code": "forbidden_origin"}, 403)
            return
        path = urlsplit(self.path).path
        if path not in {"/api/upload", "/api/process", "/api/export"}:
            self._send_json({"error": "接口不存在。", "code": "not_found"}, 404)
            return
        try:
            if path == "/api/upload":
                payload = self._read_json(MAX_REQUEST_BYTES)
                self._handle_upload(payload)
            elif path == "/api/process":
                payload = self._read_json(1024 * 1024)
                self._handle_process(payload)
            else:
                payload = self._read_json(1024 * 1024)
                self._handle_export(payload)
        except (ApiError, core.LineArtError) as exc:
            self._send_api_error(exc)
        except Exception as exc:  # noqa: BLE001 - concise user-facing failure, no request content logged
            self._send_api_error(exc)

    def _handle_upload(self, payload: dict[str, Any]) -> None:
        filename = core._safe_filename(payload.get("filename", "image"))
        raw = core.decode_base64_image(payload.get("data"))
        normalized_png, info = core.normalize_upload(raw, filename)
        image_id = self.server.store.put_image(normalized_png, info)
        self._send_json(
            {
                "image_id": image_id,
                "width": info["width"],
                "height": info["height"],
                "format": info["format"],
                "filename": info["filename"],
                "source_bytes": len(raw),
            },
            201,
        )

    def _handle_process(self, payload: dict[str, Any]) -> None:
        image_id = payload.get("image_id")
        if not isinstance(image_id, str) or not image_id:
            raise ApiError("missing_image", "请先上传图片。")
        image = self.server.store.get_image(image_id)
        if image is None:
            raise ApiError("image_not_found", "原图已过期或不存在，请重新上传图片。", 404)
        preset = payload.get("preset", core.DEFAULT_PRESET)
        options = payload.get("options") or {}
        with self.server.processing_lock:
            result = core.process_image(image["png"], preset=preset, overrides=options)
        result_id = self.server.store.put_result(result, image["info"]["filename"])
        self._send_json(
            {
                "result_id": result_id,
                "width": result.width,
                "height": result.height,
                "ink_ratio": result.ink_ratio,
                "elapsed_ms": result.elapsed_ms,
                "upscale": result.upscale,
                "options": result.options,
                "warnings": result.warnings,
                "preview_url": f"/api/results/{result_id}/png",
            }
        )

    def _handle_export(self, payload: dict[str, Any]) -> None:
        result_id = payload.get("result_id")
        if not isinstance(result_id, str) or not result_id:
            raise ApiError("missing_result", "请先生成线稿，再导出文件。")
        item = self.server.store.get_result(result_id)
        if item is None:
            raise ApiError("result_not_found", "线稿结果已过期，请重新生成。", 404)
        output_format = payload.get("format", "png")
        if not isinstance(output_format, str) or output_format not in {"png", "svg", "ico"}:
            raise ApiError("invalid_format", "导出格式必须是 png、svg 或 ico。")
        background = payload.get("background", "white")
        if not isinstance(background, str) or background not in {"white", "transparent"}:
            raise ApiError("invalid_background", "背景必须是 white 或 transparent。")
        annotations, font_size = core.normalize_annotations(
            payload.get("annotations", []), item["width"], item["height"], payload.get("font_size")
        )
        try:
            if output_format == "png":
                data = core.render_png(item["png"], background, annotations, font_size)
                content_type = "image/png"
                ext = "png"
                suffix = "-annotated" if annotations else "-lineart"
            elif output_format == "svg":
                data = core.render_svg(item["png"], background, 0.5, annotations, font_size).encode("utf-8")
                content_type = "image/svg+xml; charset=utf-8"
                ext = "svg"
                suffix = "-annotated" if annotations else "-lineart"
            else:
                data = core.render_ico(item["png"], background, annotations, font_size)
                content_type = "image/x-icon"
                ext = "ico"
                suffix = "-annotated-icon" if annotations else "-icon"
        except core.LineArtError as exc:
            self._send_api_error(exc)
            return
        filename = f"{_safe_stem(item['filename'])}{suffix}.{ext}"
        fallback = f"lineart{suffix}.{ext}"
        self._send_bytes(
            200,
            data,
            content_type,
            {
                "Cache-Control": "no-store",
                "Content-Disposition": (
                    f'attachment; filename="{fallback}"; filename*=UTF-8\'\'{quote(filename)}'
                ),
            },
        )

    def _serve_result(self, result_id: str, output_format: str, query: dict[str, list[str]]) -> None:
        item = self.server.store.get_result(result_id)
        if item is None:
            self._send_json({"error": "线稿结果已过期，请重新生成。", "code": "result_not_found"}, 404)
            return
        background = (query.get("bg") or ["white"])[0]
        if background not in {"white", "transparent"}:
            self._send_json({"error": "背景参数无效。", "code": "invalid_background"}, 400)
            return
        download = (query.get("download") or ["0"])[0] in {"1", "true", "yes"}
        stem = _safe_stem(item["filename"])
        try:
            if output_format == "png":
                data = core.render_png(item["png"], background)
                content_type = "image/png"
                ext = "png"
                suffix = "-lineart"
            elif output_format == "svg":
                data = core.render_svg(item["png"], background).encode("utf-8")
                content_type = "image/svg+xml; charset=utf-8"
                ext = "svg"
                suffix = "-lineart"
            else:
                data = core.render_ico(item["png"], background)
                content_type = "image/x-icon"
                ext = "ico"
                suffix = "-icon"
        except core.LineArtError as exc:
            self._send_api_error(exc)
            return
        extra = {"Cache-Control": "no-store"}
        if download:
            filename = f"{stem}{suffix}.{ext}"
            fallback = f"lineart{suffix}.{ext}"
            extra["Content-Disposition"] = (
                f'attachment; filename="{fallback}"; filename*=UTF-8\'\'{quote(filename)}'
            )
        self._send_bytes(200, data, content_type, extra)


def create_server(host: str = "127.0.0.1", port: int = 0) -> LineArtHTTPServer:
    if host not in LOOPBACK_HOSTNAMES:
        raise ValueError("为了安全，线稿工作台只允许监听本机回环地址。")
    return LineArtHTTPServer((host, port), LineArtHandler)


def resolve_port(cli_port: int | None, env: dict[str, str] | None = None) -> int:
    if cli_port is not None:
        return cli_port
    source = os.environ if env is None else env
    raw = source.get("LINEART_PORT", "").strip()
    if raw:
        try:
            port = int(raw)
            if 1 <= port <= 65535:
                return port
        except ValueError:
            pass
    return DEFAULT_PORT


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Line Art Studio 本地线稿工作台（依赖 lineartization + OpenCV + Pillow）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=None,
        help=f"本地端口，默认取 LINEART_PORT 或 {DEFAULT_PORT}",
    )
    parser.add_argument("--open", action="store_true", help="启动后自动打开默认浏览器")
    args = parser.parse_args(argv)
    port = resolve_port(args.port)
    if not 1 <= port <= 65535:
        parser.error("--port 必须在 1 到 65535 之间。")
    try:
        server = create_server(port=port)
    except OSError as exc:
        print(f"无法启动本地服务（端口 {port} 可能已被占用）：{exc}", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{server.server_port}/"
    config = core.public_config()
    print("Line Art Studio 线稿工作台已启动：")
    print(f"  {url}")
    print(f"  lineartization {config['software'].get('lineartization', '?')} · OpenCV {config['software'].get('opencv', '?')}")
    print("  图片只在本机内存中处理，不写入磁盘、不发送到外部服务。")
    print("按 Ctrl+C 停止服务。")
    if args.open:
        threading.Timer(0.3, webbrowser.open, args=(url,)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n服务已停止。")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
