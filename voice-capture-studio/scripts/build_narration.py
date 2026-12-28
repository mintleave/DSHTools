#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Assemble a normalized narration track and synchronized ASS/SRT subtitles
from per-segment recordings + a scene timeline.
"""
from __future__ import annotations

import argparse
import json
import re
import time
import wave
from pathlib import Path

import numpy as np

SR = 22050


def ass_time(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int((t % 3600) // 60); s = t % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def srt_time(t):
    t = max(0.0, t)
    h = int(t // 3600); m = int((t % 3600) // 60); s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    if ms >= 1000:
        s += 1; ms -= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def wrap_cn(text, maxlen=48):
    """Chinese wrapping: prefer punctuation/space near the end, never split ASCII words."""
    text = re.sub(r"\s+", " ", text).strip()
    lines, i = [], 0
    breaks = "，。；：、！？ "
    while i < len(text):
        if len(text) - i <= maxlen:
            lines.append(text[i:].strip())
            break
        seg = text[i:i + maxlen]
        cut = -1
        for j in range(len(seg), max(12, len(seg) - 20), -1):
            if j <= len(seg) and seg[j - 1] in breaks:
                cut = j
                break
        if cut == -1:
            cut = maxlen
            k = i + cut
            if text[k - 1].isascii() and text[k - 1].isalnum() and k < len(text) and text[k].isascii() and text[k].isalnum():
                sp = text.rfind(" ", i + 12, k)
                if sp > i:
                    cut = sp - i
        while i + cut < len(text) and text[i + cut] in "，。；：、！？":
            cut += 1
        lines.append(text[i:i + cut].strip())
        i += cut
    return lines


def load_scenes(path: Path):
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    return raw["scenes"] if isinstance(raw, dict) else raw


def scene_starts(timeline):
    """Return (start_by_id, total_duration, offset_from_timeline)."""
    scenes = timeline["scenes"]
    starts = {}
    cur = 0.0
    for s in scenes:
        if "start" in s:
            starts[s["id"]] = float(s["start"])
            cur = max(cur, float(s.get("end", s["start"] + s.get("duration", 0))))
        else:
            starts[s["id"]] = cur
            cur += float(s.get("duration", 0))
    if "endMs" in timeline and "sessionStartMs" in timeline:
        total = (timeline["endMs"] - timeline["sessionStartMs"]) / 1000.0
    elif "total" in timeline:
        total = float(timeline["total"])
    else:
        total = cur
    return starts, total, timeline.get("offset")


def main():
    ap = argparse.ArgumentParser(description="用逐段录音生成旁白音轨和中英文字幕（ASS/SRT）")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--script", default=None, help="脚本（默认优先 script_user.json，否则 script.json）")
    ap.add_argument("--timeline", default=None, help="时间线（默认 timeline.json，否则 timings.json）")
    ap.add_argument("--clip-dir", default=None, help="trim 后的逐段音频（默认 <data-dir>/analysis/trimmed）")
    ap.add_argument("--offset", type=float, default=None, help="录屏实际起点相对 timeline 的提前量（秒）；默认取 timeline.offset 或 0")
    ap.add_argument("--gap", type=float, default=None, help="段间停顿（默认取 timeline.gap 或 0.30）")
    ap.add_argument("--out-audio", default=None)
    ap.add_argument("--out-ass", default=None)
    ap.add_argument("--out-srt", default=None)
    ap.add_argument("--out-text", default=None)
    ap.add_argument("--skip-scenes", default="", help="不烧录字幕的场景 id，逗号分隔（如 intro,outro；SRT 仍包含全部）")
    ap.add_argument("--font", default="Microsoft YaHei")
    ap.add_argument("--font-size", type=int, default=28)
    ap.add_argument("--max-chars", type=int, default=48)
    ap.add_argument("--target-rms", type=float, default=0.07)
    ap.add_argument("--fade-in", type=float, default=0.18)
    ap.add_argument("--fade-out", type=float, default=0.60)
    args = ap.parse_args()

    data = Path(args.data_dir).resolve()
    script_path = Path(args.script).resolve() if args.script else (data / "script_user.json" if (data / "script_user.json").is_file() else data / "script.json")
    if args.timeline:
        timeline_path = Path(args.timeline).resolve()
    else:
        timeline_path = data / "timeline.json" if (data / "timeline.json").is_file() else data / "timings.json"
    clip_dir = Path(args.clip_dir).resolve() if args.clip_dir else data / "analysis" / "trimmed"
    out_audio = Path(args.out_audio).resolve() if args.out_audio else data / "narration.wav"
    out_ass = Path(args.out_ass).resolve() if args.out_ass else data / "subtitles.ass"
    out_srt = Path(args.out_srt).resolve() if args.out_srt else data / "captions.srt"
    out_text = Path(args.out_text).resolve() if args.out_text else data / "narration.txt"
    skip_scenes = {x.strip() for x in args.skip_scenes.split(",") if x.strip()}

    scenes = load_scenes(script_path)
    timeline = json.loads(timeline_path.read_text(encoding="utf-8-sig"))
    starts, total, tl_offset = scene_starts(timeline)
    offset = tl_offset if (args.offset is None and tl_offset is not None) else (args.offset or 0.0)
    gap = args.gap if args.gap is not None else float(timeline.get("gap", 0.30))

    entries = []
    for sc in scenes:
        sid = sc["id"]
        if sid not in starts:
            raise SystemExit(f"时间线缺少场景 {sid}")
        t0 = max(0.0, starts[sid] - offset)
        cum = 0.0
        for i, text in enumerate(sc["segments"], 1):
            wav_path = clip_dir / f"{sid}_{i}.wav"
            if not wav_path.is_file():
                raise SystemExit(f"找不到 trim 后的录音：{wav_path}。请先运行 analyze_voice.py。")
            w = wave.open(str(wav_path), "rb")
            dur = w.getnframes() / w.getframerate()
            sr = w.getframerate()
            w.close()
            if sr != SR:
                raise SystemExit(f"{wav_path} 采样率 {sr}，期望 {SR}；请重新用 analyze_voice.py 生成。")
            entries.append({"scene": sid, "index": i, "start": t0 + cum, "end": t0 + cum + dur, "dur": dur, "text": text, "lines": wrap_cn(text, args.max_chars)})
            cum += dur + gap

    total_dur = total - offset
    if total_dur <= 0:
        total_dur = max(e["end"] for e in entries) + args.fade_out

    # ---------- ASS ----------
    ass = [
        "[Script Info]",
        "Title: Voice Studio narration",
        "ScriptType: v4.00+",
        "PlayResX: 1600",
        "PlayResY: 900",
        "WrapStyle: 2",
        "ScaledBorderAndShadow: yes",
        "YCbCr Matrix: TV.709",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Sub,{args.font},{args.font_size},&H00FFFFFF,&H00FFFFFF,&H6625170B,&H00000000,0,0,0,0,100,100,0.2,0,3,9,0,2,70,70,34,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for e in entries:
        if e["scene"] in skip_scenes:
            continue
        txt = r"\N".join(e["lines"])
        ass.append(f"Dialogue: 0,{ass_time(e['start'])},{ass_time(e['end'])},Sub,,0,0,0,,{txt}")
    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text("\n".join(ass) + "\n", encoding="utf-8-sig")

    # ---------- SRT (all scenes) ----------
    srt = []
    for i, e in enumerate(entries, 1):
        srt += [str(i), f"{srt_time(e['start'])} --> {srt_time(e['end'])}", *e["lines"], ""]
    out_srt.write_text("\n".join(srt) + "\n", encoding="utf-8-sig")

    # ---------- audio ----------
    track = np.zeros(int(round(total_dur * SR)), dtype=np.float32)
    gains = {}
    for e in entries:
        key = f"{e['scene']}_{e['index']}"
        w = wave.open(str(clip_dir / f"{key}.wav"), "rb")
        data = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        w.close()
        rms = float(np.sqrt(np.mean(data * data) + 1e-12))
        peak = max(float(np.max(np.abs(data))), 1e-4)
        gain = min(args.target_rms / max(rms, 1e-4), 0.98 / peak)
        gains[key] = round(gain, 3)
        data = data * gain
        a = int(round(e["start"] * SR)); b = min(len(track), a + len(data))
        if a < len(track):
            track[a:b] += data[: b - a]
    fi = int(args.fade_in * SR); fo = int(args.fade_out * SR)
    if fi > 0: track[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    if fo > 0: track[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)
    pk = float(np.max(np.abs(track))) if len(track) else 0
    if pk > 0.97:
        track *= 0.97 / pk
    w = wave.open(str(out_audio), "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes(np.clip(track * 32767.0, -32768, 32767).astype("<i2").tobytes()); w.close()

    # ---------- narration text with timecodes ----------
    with open(out_text, "w", encoding="utf-8") as f:
        f.write("配音时间线（实际录音文本）\n" + "=" * 70 + "\n")
        for sc in scenes:
            ex = next((e for e in entries if e["scene"] == sc["id"]), None)
            if ex:
                f.write(f"\n【{sc.get('title', sc['id'])}】 {int(ex['start']//60):02d}:{int(ex['start']%60):02d}\n")
            for e in [x for x in entries if x["scene"] == sc["id"]]:
                f.write(f"{e['text']}\n")
        f.write("\n")

    print(f"script:   {script_path}")
    print(f"timeline: {timeline_path}  offset={offset}s  gap={gap}s")
    print(f"audio:    {out_audio}  ({total_dur:.2f}s, peak={min(pk, 0.97):.2f})")
    print(f"ASS:      {out_ass}  (skipped scenes: {','.join(sorted(skip_scenes)) or 'none'})")
    print(f"SRT:      {out_srt}")
    print(f"text:     {out_text}")
    print(f"cues:     {len(entries)}  gains: {gains}")
    for e in entries:
        print(f"  {ass_time(e['start'])}-{ass_time(e['end'])}  {e['scene']} - {' / '.join(e['lines'])}")


if __name__ == "__main__":
    main()
