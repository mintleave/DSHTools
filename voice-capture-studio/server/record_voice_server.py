#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Voice Studio local recorder server.

Serves the per-segment teleprompter page and stores browser recordings under
<data-dir>/user_audio/. Only Python's standard library is required.
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import re
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlparse

TOOLKIT_DIR = Path(__file__).resolve().parent.parent
RECORDER_HTML = Path(__file__).resolve().parent / "recorder.html"

DEFAULT_MANIFEST = {
    "brand_mark": "声",
    "brand": "Voice Studio · 配音录制工作台",
    "page_title": "配音录制工作台",
    "heading": "用你的声音，完成这段配音",
    "intro": "下面已经按顺序拆成 {total} 段配音。请按每段文字自然朗读，不必刻意卡时间。每段录完会自动保存在本机；后续可按你的实际语速分析、对齐画面和字幕。",
    "done_text": "全部 {total} 段录音已保存！请回到对话告诉助手“录好了”。",
    "footer_note": "录音建议：安静的房间，麦克风距离嘴部约 10～15 厘米，语速自然、音量稳定；录音时不要播放其他音频，避免回声。读错或口误时点该段「重新录」即可覆盖。",
}
AUDIO_EXTS = (".webm", ".wav", ".mp3", ".m4a", ".ogg")
AUDIO_MIME = {
    ".webm": "audio/webm", ".wav": "audio/wav", ".mp3": "audio/mpeg",
    ".m4a": "audio/mp4", ".ogg": "audio/ogg",
}


def load_json(path: Path, default=None):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


class VoiceState:
    def __init__(self, data_dir: Path, script_path: Path | None, audio_dir: Path | None):
        self.data_dir = data_dir.resolve()
        self.script_path = (script_path or self.data_dir / "script.json").resolve()
        if not self.script_path.is_file():
            raise SystemExit(
                f"\n找不到脚本文件：{self.script_path}\n"
                "请准备 script.json，或用 --script 指定脚本路径。\n"
                "格式见 README.md 的「数据结构」一节。"
            )
        raw = load_json(self.script_path)
        if isinstance(raw, list):
            scenes, meta = raw, {}
        elif isinstance(raw, dict):
            scenes, meta = raw.get("scenes", []), raw
        else:
            raise SystemExit("script.json 必须是数组或含 scenes 的对象。")
        if not scenes:
            raise SystemExit("script.json 中没有 scenes。")
        for sc in scenes:
            if "id" not in sc or not sc.get("segments"):
                raise SystemExit("每个 scene 需要 id 和非空 segments。")

        self.manifest = dict(DEFAULT_MANIFEST)
        self.manifest.update(load_json(self.data_dir / "manifest.json", {}) or {})
        self.manifest.update({k: v for k, v in meta.items() if k not in ("scenes",)})
        self.scenes = scenes

        # Optional reference durations: audio/durations.json or reference/durations.json
        self.targets = {}
        for candidate in (
            self.data_dir / "audio" / "durations.json",
            self.data_dir / "reference" / "durations.json",
            self.data_dir / "targets.json",
        ):
            obj = load_json(candidate, {})
            if isinstance(obj, dict) and obj:
                for k, v in obj.items():
                    try:
                        key = re.sub(r"\.(wav|webm|mp3|m4a|ogg)$", "", str(k), flags=re.I)
                        self.targets[key] = float(v.get("dur", v.get("duration", v)) if isinstance(v, dict) else v)
                    except (TypeError, ValueError):
                        pass
                break

        self.audio_dir = (audio_dir or self.data_dir / "user_audio").resolve()
        self.audio_dir.mkdir(parents=True, exist_ok=True)
        self.total = sum(len(sc["segments"]) for sc in scenes)
        self.seg_index = {(sc["id"], i): True for sc in scenes for i in range(1, len(sc["segments"]) + 1)}

    def scene_title(self, sc):
        titles = self.manifest.get("scene_titles") or self.manifest.get("titles") or {}
        return sc.get("title") or titles.get(sc["id"]) or sc["id"]

    def meta(self):
        proj = dict(self.manifest)
        out_scenes = []
        for sc in self.scenes:
            segs = []
            for i, text in enumerate(sc["segments"], 1):
                segs.append({
                    "index": i,
                    "text": text,
                    "target": round(self.targets.get(f"{sc['id']}_{i}", 0.0), 1),
                })
            out_scenes.append({"id": sc["id"], "title": self.scene_title(sc), "segments": segs})
        return {"project": proj, "scenes": out_scenes, "total": self.total}

    def saved(self):
        found = {}
        for f in sorted(self.audio_dir.iterdir()):
            if not f.is_file():
                continue
            m = re.match(r"^([A-Za-z0-9_-]+)_(\d+)\.(webm|wav|mp3|m4a|ogg)$", f.name)
            if not m:
                continue
            key = f"{m.group(1)}_{m.group(2)}"
            found[key] = {
                "size": f.stat().st_size,
                "mtime": int(f.stat().st_mtime),
                "url": "/user_audio/" + f.name + "?t=" + str(int(f.stat().st_mtime)),
            }
        return found


def make_handler(state: VoiceState):
    class Handler(BaseHTTPRequestHandler):
        server_version = "VoiceStudioRecorder/1.0"

        def log_message(self, fmt, *args):
            print(f"[{time.strftime('%H:%M:%S')}] {fmt % args}", flush=True)

        def send_bytes(self, body, ctype="application/octet-stream", status=200, cache="no-store"):
            if isinstance(body, str):
                body = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", cache)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(body)

        def send_json(self, obj, status=200):
            self.send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8", status)

        def do_GET(self):
            path = urlparse(self.path).path
            try:
                if path in ("/", "/index.html", "/record.html"):
                    return self.send_bytes(RECORDER_HTML.read_bytes(), "text/html; charset=utf-8")
                if path == "/api/meta":
                    return self.send_json(state.meta())
                if path == "/api/status":
                    return self.send_json({"saved": state.saved(), "total": state.total})
                if path == "/api/health":
                    return self.send_json({"ok": True, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "total": state.total})
                if path.startswith("/user_audio/"):
                    name = unquote(path[len("/user_audio/"):])
                    if "/" in name or "\\" in name or ".." in name:
                        return self.send_json({"error": "bad name"}, 400)
                    f = state.audio_dir / name
                    if not f.is_file():
                        return self.send_json({"error": "not found"}, 404)
                    return self.send_bytes(f.read_bytes(), AUDIO_MIME.get(f.suffix.lower(), "application/octet-stream"))
                if path == "/favicon.ico":
                    return self.send_bytes(b"", "image/x-icon", 204)
                return self.send_json({"error": "not found", "path": path}, 404)
            except Exception as e:
                print("GET ERROR:", repr(e), flush=True)
                return self.send_json({"error": str(e)}, 500)

        def do_POST(self):
            parsed = urlparse(self.path)
            qs = parse_qs(parsed.query)
            try:
                if parsed.path not in ("/api/upload", "/api/delete"):
                    return self.send_json({"error": "not found"}, 404)
                scene = (qs.get("scene") or [""])[0]
                try:
                    idx = int((qs.get("index") or [""])[0])
                except ValueError:
                    idx = 0
                if (scene, idx) not in state.seg_index:
                    return self.send_json({"error": "invalid segment"}, 400)
                if parsed.path == "/api/delete":
                    for ext in AUDIO_EXTS:
                        f = state.audio_dir / f"{scene}_{idx}{ext}"
                        if f.exists():
                            f.unlink()
                    return self.send_json({"ok": True, "deleted": f"{scene}_{idx}"})

                length = int(self.headers.get("Content-Length", "0"))
                if length <= 0:
                    return self.send_json({"error": "empty body"}, 400)
                if length > 30 * 1024 * 1024:
                    return self.send_json({"error": "file too large"}, 413)
                data = self.rfile.read(length)
                if len(data) < 1000:
                    return self.send_json({"error": "recording too short"}, 400)
                ctype = (self.headers.get("Content-Type") or "").lower()
                ext = ".webm"
                if "wav" in ctype:
                    ext = ".wav"
                elif "mp4" in ctype or "m4a" in ctype:
                    ext = ".m4a"
                elif "ogg" in ctype:
                    ext = ".ogg"
                for old in AUDIO_EXTS:
                    oldf = state.audio_dir / f"{scene}_{idx}{old}"
                    if oldf.exists():
                        oldf.unlink()
                target = state.audio_dir / f"{scene}_{idx}{ext}"
                target.write_bytes(data)
                print(f"SAVED {target} ({len(data)} bytes)", flush=True)
                return self.send_json({"ok": True, "file": target.name, "size": len(data), "url": "/user_audio/" + target.name + "?t=" + str(int(time.time()))})
            except Exception as e:
                print("POST ERROR:", repr(e), flush=True)
                return self.send_json({"error": str(e)}, 500)

    return Handler


def main():
    ap = argparse.ArgumentParser(description="Voice Studio: 逐段配音录制服务")
    ap.add_argument("--data-dir", default=".", help="项目数据目录（含 script.json；录音写入 <data-dir>/user_audio）")
    ap.add_argument("--script", default=None, help="script.json 路径（默认 <data-dir>/script.json）")
    ap.add_argument("--audio-dir", default=None, help="录音保存目录（默认 <data-dir>/user_audio）")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8787, help="端口；0 表示自动选择空闲端口")
    ap.add_argument("--open", action="store_true", help="启动后用默认浏览器打开录制页")
    args = ap.parse_args()

    state = VoiceState(Path(args.data_dir), Path(args.script) if args.script else None, Path(args.audio_dir) if args.audio_dir else None)
    httpd = ThreadingHTTPServer((args.host, args.port), make_handler(state))
    real_port = httpd.server_address[1]
    url = f"http://{args.host}:{real_port}/"
    print("=" * 64)
    print("Voice Studio recorder ready")
    print(f"  URL:       {url}")
    print(f"  Data dir:  {state.data_dir}")
    print(f"  Script:    {state.script_path}  ({state.total} segments)")
    print(f"  Recordings:{state.audio_dir}")
    print("  Press Ctrl+C to stop. Recordings are saved automatically per segment.")
    print("=" * 64, flush=True)
    if args.open:
        threading.Timer(0.7, lambda: webbrowser.open(url)).start()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nstopped")
    finally:
        httpd.server_close()


if __name__ == "__main__":
    main()
