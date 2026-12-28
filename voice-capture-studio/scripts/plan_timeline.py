#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Plan a scene/segment timeline from trimmed voice durations.

Output timings.json can be consumed by build_narration.py (and by a screen
recorder that wants the per-scene target duration, like the one used for the
supply-chain demo).
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="按录音实际时长生成配音/录屏时间计划")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--script", default=None)
    ap.add_argument("--analysis", default=None, help="analyze_voice.py 生成的 manifest.json；默认 <data-dir>/analysis/manifest.json")
    ap.add_argument("--out", default=None, help="输出 JSON；默认 <data-dir>/timings.json")
    ap.add_argument("--gap", type=float, default=0.30, help="段与段之间的停顿（秒）")
    ap.add_argument("--tail", type=float, default=1.50, help="每个场景结尾留给画面/动作的缓冲（秒）")
    ap.add_argument("--intro-tail", type=float, default=1.40, help="第一个场景结尾缓冲")
    ap.add_argument("--outro-tail", type=float, default=1.50, help="最后一个场景结尾缓冲")
    args = ap.parse_args()

    data = Path(args.data_dir).resolve()
    script_path = Path(args.script).resolve() if args.script else data / "script.json"
    analysis_path = Path(args.analysis).resolve() if args.analysis else data / "analysis" / "manifest.json"
    out_path = Path(args.out).resolve() if args.out else data / "timings.json"
    script = json.loads(script_path.read_text(encoding="utf-8-sig"))
    scenes = script["scenes"] if isinstance(script, dict) else script
    analysis = json.loads(analysis_path.read_text(encoding="utf-8-sig"))
    durations = {k: v["duration"] for k, v in analysis["segments"].items()}

    result = {"generated": time.strftime("%Y-%m-%d %H:%M:%S"), "gap": args.gap, "scenes": []}
    t = 0.0
    for si, sc in enumerate(scenes):
        sid = sc["id"]
        segs = []
        local = 0.0
        for i, text in enumerate(sc["segments"], 1):
            key = f"{sid}_{i}"
            if key not in durations:
                raise SystemExit(f"analysis 中缺少 {key} 的时长；请先运行 analyze_voice.py 或检查是否漏录。")
            dur = float(durations[key])
            segs.append({
                "index": i,
                "start": round(t + local, 3),
                "end": round(t + local + dur, 3),
                "duration": round(dur, 3),
            })
            local += dur + (args.gap if i < len(sc["segments"]) else 0.0)
        tail = args.intro_tail if si == 0 else (args.outro_tail if si == len(scenes) - 1 else args.tail)
        scene_dur = local + tail
        result["scenes"].append({
            "id": sid,
            "start": round(t, 3),
            "end": round(t + scene_dur, 3),
            "duration": round(scene_dur, 3),
            "audio_duration": round(local, 3),
            "segments": segs,
        })
        t += scene_dur
    result["total"] = round(t, 3)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {out_path}")
    print(f"total: {t:.2f}s ({int(t//60)}:{t%60:05.2f})")
    for s in result["scenes"]:
        print(f"  {s['id']:14s} {s['start']:7.2f} -> {s['end']:7.2f}  ({s['duration']:.2f}s, {len(s['segments'])} segs)")


if __name__ == "__main__":
    main()
