#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Analyze per-segment voice recordings: decode, trim, measure, optionally transcribe.

Outputs under <data-dir>/analysis/:
  wav/<key>.wav            full decoded audio (mono, 22.05 kHz)
  trimmed/<key>.wav        speech-trimmed audio ready for timeline assembly
  manifest.json            durations / levels / trim points / reference comparison
  report.md                human-readable analysis report
  transcripts.json         Whisper comparison (script-prompted vs vocabulary-prompted)
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
import time
import wave
from pathlib import Path

import numpy as np

TOOLKIT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ffmpeg_utils import decode_to_wav, describe_ffmpeg

DEFAULT_VOCAB = (
    "以下是普通话的简体中文口述内容，请使用简体中文转写。"
)


def load_script(path: Path):
    raw = json.loads(path.read_text(encoding="utf-8-sig"))
    if isinstance(raw, list):
        return raw, {}
    return raw.get("scenes", []), raw


def find_recording(audio_dir: Path, key: str):
    for ext in (".webm", ".wav", ".m4a", ".mp3", ".ogg"):
        f = audio_dir / (key + ext)
        if f.is_file():
            return f
    return None


def read_wav(path: Path):
    w = wave.open(str(path), "rb")
    sr = w.getframerate()
    a = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.int16)
    w.close()
    return sr, a


def write_wav(path: Path, sr: int, a: np.ndarray):
    path.parent.mkdir(parents=True, exist_ok=True)
    w = wave.open(str(path), "wb")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(sr)
    w.writeframes(a.astype("<i2").tobytes())
    w.close()


def trim_audio(a: np.ndarray, sr: int, threshold_db: float, pad_before: float, pad_after: float):
    af = a.astype(np.float32) / 32768.0
    hop = max(1, int(sr * 0.02))
    n = len(af) // hop
    if n == 0:
        return 0, len(a)
    rms = np.sqrt(np.mean(af[: n * hop].reshape(n, hop) ** 2, axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-9)
    idx = np.where(db > threshold_db)[0]
    if not len(idx):
        return 0, len(a)
    s = max(0.0, (idx[0] * hop) / sr - pad_before)
    e = min(len(a) / sr, ((idx[-1] + 1) * hop) / sr + pad_after)
    return int(round(s * sr)), int(round(e * sr))


def text_norm(s: str):
    return re.sub(r"[\s，。；：、！？,.!?;:\"'“”‘’（）()《》【】—\-]", "", s or "").lower()


def similarity(a: str, b: str):
    return round(difflib.SequenceMatcher(None, text_norm(a), text_norm(b)).ratio(), 3)


def transcribe_segment(model, wav_path: Path, prompt: str, language: str):
    sr, a = read_wav(wav_path)
    if sr != 16000:
        raise RuntimeError(f"STT 需要 16 kHz WAV，实际 {sr} Hz：{wav_path}")
    audio = a.astype(np.float32) / 32768.0
    segs, info = model.transcribe(
        audio,
        language=language,
        beam_size=5,
        vad_filter=True,
        initial_prompt=prompt,
        condition_on_previous_text=False,
    )
    return "".join(s.text for s in segs).strip()


def markdown_report(meta, scenes):
    lines = []
    lines.append("# 配音录音分析报告")
    lines.append("")
    lines.append(f"- 生成时间：{meta['generated']}")
    lines.append(f"- 项目目录：`{meta['data_dir']}`")
    lines.append(f"- 脚本：`{meta['script']}`")
    lines.append(f"- 录音目录：`{meta['recordings_dir']}`")
    lines.append(f"- 已找到：**{meta['found']} / {meta['expected']}** 段")
    lines.append(f"- 有效语音总时长（trim 后）：**{meta['total_trim_duration']:.2f} s**")
    lines.append("")
    if meta.get("warnings"):
        lines.append("## 需要关注")
        for w in meta["warnings"]:
            lines.append(f"- {w}")
        lines.append("")
    else:
        lines.append("## 检查结果")
        lines.append("- 全部片段均已找到；未发现静音、过短或明显削波。")
        lines.append("")
    lines.append("## 逐段测量")
    lines.append("")
    lines.append("| 段落 | 时长(trim) | 原配时长 | 差值 | 峰值 | RMS | 削波采样 | trim 区间 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---|")
    for sc in scenes:
        for i in range(1, len(sc["segments"]) + 1):
            key = f"{sc['id']}_{i}"
            m = meta["segments"].get(key)
            if not m:
                lines.append(f"| {key} | — | — | — | — | — | — | 缺失 |")
                continue
            ref = f"{m['reference']:.2f}" if m.get("reference") is not None else "—"
            delta = f"{m['delta']:+.2f}" if m.get("delta") is not None else "—"
            lines.append(
                f"| {key} | {m['duration']:.2f} | {ref} | {delta} | {m['peak']:.3f} | {m['rms']:.4f} | {m['clipped_samples']} | {m['trim_start']:.2f}–{m['trim_end']:.2f} s |"
            )
    lines.append("")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="分析逐段配音录音：解码、去静音、时长/音量统计，可选 Whisper 转写")
    ap.add_argument("--data-dir", required=True)
    ap.add_argument("--script", default=None)
    ap.add_argument("--recordings", default=None, help="录音目录（默认 <data-dir>/user_audio）")
    ap.add_argument("--out-dir", default=None, help="分析输出目录（默认 <data-dir>/analysis）")
    ap.add_argument("--reference", default=None, help="参考时长 JSON；默认自动寻找 audio/durations.json")
    ap.add_argument("--sample-rate", type=int, default=22050)
    ap.add_argument("--threshold-db", type=float, default=-32.0)
    ap.add_argument("--pad-before", type=float, default=0.18)
    ap.add_argument("--pad-after", type=float, default=0.30)
    ap.add_argument("--stt", choices=["auto", "on", "off"], default="auto", help="Whisper 转写：auto/on/off")
    ap.add_argument("--language", default="zh")
    ap.add_argument("--model", default=None, help="faster-whisper 模型名或本地目录（默认使用工具包 models/）")
    ap.add_argument("--model-dir", default=None, help="Whisper 模型缓存目录")
    ap.add_argument("--vocab", default=None, help="附加专有词汇提示")
    ap.add_argument("--allow-missing", action="store_true", help="允许缺失部分片段并继续")
    args = ap.parse_args()

    data_dir = Path(args.data_dir).resolve()
    script_path = Path(args.script).resolve() if args.script else data_dir / "script.json"
    audio_dir = Path(args.recordings).resolve() if args.recordings else data_dir / "user_audio"
    out_dir = Path(args.out_dir).resolve() if args.out_dir else data_dir / "analysis"
    scenes, script_meta = load_script(script_path)
    manifest = {}
    if (data_dir / "manifest.json").is_file():
        manifest = json.loads((data_dir / "manifest.json").read_text(encoding="utf-8-sig"))

    reference = {}
    ref_path = Path(args.reference) if args.reference else None
    if ref_path is None:
        for c in (data_dir / "audio" / "durations.json", data_dir / "reference" / "durations.json", data_dir / "targets.json"):
            if c.is_file():
                ref_path = c
                break
    if ref_path and ref_path.is_file():
        obj = json.loads(ref_path.read_text(encoding="utf-8-sig"))
        for k, v in obj.items():
            k = re.sub(r"\.(wav|webm|mp3|m4a|ogg)$", "", str(k), flags=re.I)
            if isinstance(v, dict):
                try:
                    reference[k] = float(v.get("dur", v.get("duration")))
                except (TypeError, ValueError):
                    pass
            else:
                try:
                    reference[k] = float(v)
                except (TypeError, ValueError):
                    pass

    wav_dir = out_dir / "wav"
    trim_dir = out_dir / "trimmed"
    stt16_dir = out_dir / "wav16k"
    wav_dir.mkdir(parents=True, exist_ok=True)
    trim_dir.mkdir(parents=True, exist_ok=True)

    print(f"[ffmpeg] {describe_ffmpeg()}")
    print(f"[data]   {data_dir}")
    print(f"[audio]  {audio_dir}")

    segments = {}
    warnings = []
    missing = []
    keys = []
    for sc in scenes:
        for i, text in enumerate(sc["segments"], 1):
            key = f"{sc['id']}_{i}"
            keys.append((key, text))
            src = find_recording(audio_dir, key)
            if not src:
                missing.append(key)
                warnings.append(f"{key}: 未找到录音文件")
                continue
            full_wav = wav_dir / f"{key}.wav"
            decode_to_wav(src, full_wav, args.sample_rate)
            if args.stt != "off":
                decode_to_wav(src, stt16_dir / f"{key}.wav", 16000)
            sr, a = read_wav(full_wav)
            s, e = trim_audio(a, sr, args.threshold_db, args.pad_before, args.pad_after)
            clip = a[s:e].copy()
            nf = int(sr * 0.02)
            if len(clip) > 2 * nf:
                clip[:nf] = (clip[:nf] * np.linspace(0, 1, nf)).astype(np.int16)
                clip[-nf:] = (clip[-nf:] * np.linspace(1, 0, nf)).astype(np.int16)
            write_wav(trim_dir / f"{key}.wav", sr, clip)
            af = clip.astype(np.float32) / 32768.0
            peak = float(np.max(np.abs(af))) if len(af) else 0.0
            rms = float(np.sqrt(np.mean(af * af))) if len(af) else 0.0
            full = a.astype(np.float32) / 32768.0
            full_peak = float(np.max(np.abs(full))) if len(full) else 0.0
            clipped = int(np.sum(np.abs(full) >= 0.999))
            dur = round(len(clip) / sr, 3)
            ref = reference.get(key)
            m = {
                "source": str(src),
                "original_duration": round(len(a) / sr, 3),
                "trim_start": round(s / sr, 3),
                "trim_end": round(e / sr, 3),
                "duration": dur,
                "peak": round(peak, 3),
                "full_peak": round(full_peak, 3),
                "rms": round(rms, 4),
                "clipped_samples": clipped,
                "reference": ref,
                "delta": round(dur - ref, 3) if ref is not None else None,
            }
            segments[key] = m
            if peak < 0.01 or rms < 0.003:
                warnings.append(f"{key}: 音量过低，疑似静音（peak={peak:.3f}, rms={rms:.4f}）")
            if clipped > 100:
                warnings.append(f"{key}: 削波采样 {clipped} 个，建议靠近麦克风稍微远一点重录")
            print(f"[ok] {key:14s} dur={dur:6.2f}s peak={peak:.2f} rms={rms:.3f} clips={clipped}")

    if missing and not args.allow_missing:
        print("\n缺少录音：" + ", ".join(missing))
        print("可加 --allow-missing 仅分析现有录音，或重新打开录音页补录。")
        return 2

    # ---------- optional faster-whisper transcription ----------
    transcripts = None
    stt_status = "off"
    if args.stt != "off":
        try:
            from faster_whisper import WhisperModel
        except Exception as e:
            stt_status = f"unavailable: {e}"
            if args.stt == "on":
                raise
            print(f"[stt] faster-whisper 不可用，跳过转写：{e}")
        else:
            model_arg = args.model
            if model_arg is None:
                local = TOOLKIT_DIR / "models" / "faster-whisper-small"
                model_arg = str(local) if local.is_dir() else "small"
            cache_dir = args.model_dir
            if cache_dir is None and model_arg == "small":
                cache_dir = str(TOOLKIT_DIR / "models" / "faster-whisper-cache")
            print(f"[stt] 加载 Whisper：{model_arg}")
            model = WhisperModel(model_arg, device="cpu", compute_type="int8",
                                 download_root=cache_dir, cpu_threads=8)
            vocab = args.vocab or manifest.get("stt_vocab") or ""
            vocab_prompt = DEFAULT_VOCAB + vocab
            transcripts = {"model": str(model_arg), "language": args.language, "segments": {}}
            for key, original in keys:
                if key not in segments:
                    continue
                wav = stt16_dir / f"{key}.wav"
                try:
                    t0 = time.time()
                    unprompted = transcribe_segment(model, wav, vocab_prompt, args.language)
                    prompted = transcribe_segment(model, wav, original, args.language)
                    transcripts["segments"][key] = {
                        "original": original,
                        "vocab_prompted": unprompted,
                        "script_prompted": prompted,
                        "similarity_vocab": similarity(original, unprompted),
                        "similarity_script": similarity(original, prompted),
                    }
                    print(f"[stt] {key} {time.time()-t0:.1f}s sim(vocab)={similarity(original, unprompted):.2f} sim(script)={similarity(original, prompted):.2f}")
                except Exception as e:
                    stt_status = f"partial: {e}"
                    print(f"[stt] {key} failed: {e}")
            stt_status = "ok" if len(transcripts["segments"]) == len(segments) else "partial"
            (out_dir / "transcripts.json").write_text(json.dumps(transcripts, ensure_ascii=False, indent=2), encoding="utf-8")

    meta = {
        "generated": time.strftime("%Y-%m-%d %H:%M:%S"),
        "data_dir": str(data_dir),
        "script": str(script_path),
        "recordings_dir": str(audio_dir),
        "out_dir": str(out_dir),
        "sample_rate": args.sample_rate,
        "trim": {"threshold_db": args.threshold_db, "pad_before": args.pad_before, "pad_after": args.pad_after},
        "reference_file": str(ref_path) if ref_path else None,
        "expected": len(keys),
        "found": len(segments),
        "missing": missing,
        "total_trim_duration": round(sum(m["duration"] for m in segments.values()), 2),
        "warnings": warnings,
        "stt": stt_status,
        "segments": segments,
    }
    (out_dir / "manifest.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "report.md").write_text(markdown_report(meta, scenes), encoding="utf-8")
    if transcripts:
        with open(out_dir / "transcript_comparison.md", "w", encoding="utf-8") as f:
            f.write("# 转写对照（供人工确认删改处）\n\n")
            f.write("| 段落 | 原稿 | 提示原稿后转写 | 无原稿提示转写 |\n|---|---|---|---|\n")
            for key, original in keys:
                t = transcripts["segments"].get(key)
                if not t:
                    continue
                f.write(f"| {key} | {t['original']} | {t['script_prompted']} | {t['vocab_prompted']} |\n")
            f.write("\n说明：Whisper small 对专有名词会误识别，`script_prompted` 通常更接近原稿；`vocab_prompted` 有助于发现实际删改。请人工确认后再生成 `script_user.json`。\n")

    print("\n" + "=" * 60)
    print(f"已分析 {len(segments)}/{len(keys)} 段，语音总长 {meta['total_trim_duration']:.2f}s")
    print(f"报告：{out_dir / 'report.md'}")
    print(f"数据：{out_dir / 'manifest.json'}")
    if transcripts:
        print(f"转写：{out_dir / 'transcripts.json'} / {out_dir / 'transcript_comparison.md'}")
    if warnings:
        print("提示：")
        for w in warnings:
            print("  - " + w)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
