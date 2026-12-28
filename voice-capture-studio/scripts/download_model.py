#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Fetch the optional offline Whisper model (Systran/faster-whisper-small).

The model is not committed to git because model.bin is ~461 MB.
Run this once, or simply let analyze_voice.py --stt on download it on first use.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

TOOLKIT = Path(__file__).resolve().parent.parent
REQUIRED = ("config.json", "model.bin", "tokenizer.json", "vocabulary.txt")


def main():
    ap = argparse.ArgumentParser(description="下载 faster-whisper-small 离线模型")
    ap.add_argument("--dest", default=str(TOOLKIT / "models" / "faster-whisper-small"))
    ap.add_argument("--repo", default="Systran/faster-whisper-small")
    ap.add_argument("--mirror", default=None, help="Hugging Face 镜像，例如 https://hf-mirror.com")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--check", action="store_true", help="只检查模型文件是否齐全，不下载")
    args = ap.parse_args()
    dest = Path(args.dest)

    def ok():
        return all((dest / x).is_file() for x in REQUIRED)

    if args.check:
        print(f"{dest}: {'OK' if ok() else 'MISSING'}")
        return 0 if ok() else 1
    if ok() and not args.force:
        print(f"Model already present: {dest}")
        return 0
    if args.mirror:
        os.environ["HF_ENDPOINT"] = args.mirror
        print(f"HF_ENDPOINT={args.mirror}")
    try:
        from huggingface_hub import snapshot_download
    except Exception as e:
        print("huggingface_hub is missing. Install dependencies with: python -m pip install -r requirements.txt")
        print("Reason:", e)
        return 2
    dest.mkdir(parents=True, exist_ok=True)
    try:
        snapshot_download(repo_id=args.repo, local_dir=str(dest), allow_patterns=list(REQUIRED))
    except Exception as e:
        print("Download failed:", e)
        print("Tip: retry with --mirror https://hf-mirror.com, or point analyze_voice.py at another local model via --model.")
        return 1
    if not ok():
        print("Download finished but files are incomplete:", [x for x in REQUIRED if not (dest / x).is_file()])
        return 1
    print(f"Model ready: {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
