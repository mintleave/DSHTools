# -*- coding: utf-8 -*-
"""Find ffmpeg on this Windows/DSH setup and run it from Python.

Resolution order:
  1. environment variable VOICE_FFMPEG_BIN (or FFMPEG_BIN) — a direct executable path
  2. ffmpeg on PATH
  3. Windows + WSL: `wsl -e bash -lc "ffmpeg ..."` (works on the current machine,
     where WSL has ffmpeg installed but Windows PATH does not)
"""
from __future__ import annotations

import os
import re
import shlex
import shutil
import subprocess
from pathlib import Path


def _to_wsl_path(arg: str) -> str:
    if re.match(r"^[A-Za-z]:[\\/]", arg):
        p = Path(arg)
        return "/mnt/" + p.drive[0].lower() + p.as_posix()[2:]
    return arg


def resolve_ffmpeg():
    """Return ('native', [prefix]) or ('wsl', ['wsl', '-e', 'bash', '-lc'])."""
    for var in ("VOICE_FFMPEG_BIN", "FFMPEG_BIN"):
        v = os.environ.get(var)
        if v and Path(v).exists():
            return "native", [v]
    exe = shutil.which("ffmpeg")
    if exe:
        return "native", [exe]
    if os.name == "nt" and shutil.which("wsl"):
        return "wsl", ["wsl", "-e", "bash", "-lc"]
    raise RuntimeError(
        "找不到 ffmpeg。请安装 ffmpeg 并加入 PATH，或设置 VOICE_FFMPEG_BIN 指向 ffmpeg 可执行文件；"
        "在 Windows 上也可使用已安装 ffmpeg 的 WSL（当前机器已有）。"
    )


def describe_ffmpeg():
    mode, prefix = resolve_ffmpeg()
    return f"{mode}: {' '.join(prefix)}"


def run_ffmpeg(args, capture=True, timeout=None):
    """Run ffmpeg with a list of args. Paths may be Windows paths in WSL mode."""
    mode, prefix = resolve_ffmpeg()
    if mode == "native":
        return subprocess.run([*prefix, *args], capture_output=capture, text=True,
                              encoding="utf-8", errors="replace", timeout=timeout)
    cmd = "ffmpeg " + " ".join(shlex.quote(_to_wsl_path(str(a))) for a in args)
    return subprocess.run([*prefix, cmd], capture_output=capture, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout)


def decode_to_wav(src, dst, sample_rate=22050):
    """Decode any browser recording (webm/opus, m4a, mp3, wav…) to mono PCM WAV."""
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    r = run_ffmpeg([
        "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src), "-vn", "-ac", "1", "-ar", str(sample_rate),
        "-c:a", "pcm_s16le", str(dst),
    ])
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg 解码失败：{src}\n{(r.stderr or '')[-800:]}")
    return Path(dst)


if __name__ == "__main__":
    print(describe_ffmpeg())
