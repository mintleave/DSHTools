# -*- coding: utf-8 -*-
"""Dependency-light tests for Voice Capture Studio core (no ffmpeg/model/browser needed)."""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "server"))

import analyze_voice as av
import build_narration as bn
from record_voice_server import VoiceState


def write_wav(path: Path, seconds: float, sr=22050, amp=0.18, freq=220.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    t = np.arange(int(seconds * sr), dtype=np.float32) / sr
    data = (np.sin(2 * np.pi * freq * t) * amp * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(data.tobytes())


class CoreTests(unittest.TestCase):
    def test_wrap_cn_punctuation_and_width(self):
        text = "系统基于四个组织的联盟链，使用 Go 编写链码，Node.js 与 Express 提供后端服务，Vue 3 构建管理端和消费者溯源页面，实现批次存证、跨组织协同与全链路溯源。"
        lines = bn.wrap_cn(text, 48)
        self.assertGreaterEqual(len(lines), 2)
        for line in lines:
            self.assertLessEqual(len(line), 49)
            self.assertFalse(line[0] in "，。；：、！？", line)
        self.assertIn("Node.js", "".join(lines))
        self.assertIn("Go", "".join(lines))

    def test_trim_audio_removes_silence(self):
        sr = 22050
        t = np.arange(int(2.0 * sr), dtype=np.float32) / sr
        body = (np.sin(2 * np.pi * 240 * t) * 0.2 * 32767).astype(np.int16)
        a = np.concatenate([np.zeros(sr, dtype=np.int16), body, np.zeros(sr, dtype=np.int16)])
        s, e = av.trim_audio(a, sr, -32.0, 0.18, 0.30)
        self.assertGreater(s / sr, 0.7)
        self.assertLess(s / sr, 0.95)
        self.assertGreater(e / sr, 3.15)
        self.assertLess(e / sr, 3.4)

    def test_plan_timeline(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td)
            (data / "script.json").write_text(json.dumps({
                "scenes": [
                    {"id": "intro", "segments": ["a", "b"]},
                    {"id": "body", "segments": ["c"]},
                    {"id": "outro", "segments": ["d"]},
                ]
            }, ensure_ascii=False), encoding="utf-8")
            (data / "analysis").mkdir()
            (data / "analysis" / "manifest.json").write_text(json.dumps({
                "segments": {
                    "intro_1": {"duration": 1.0}, "intro_2": {"duration": 2.0},
                    "body_1": {"duration": 1.5}, "outro_1": {"duration": 1.0},
                }
            }), encoding="utf-8")
            r = subprocess.run([
                sys.executable, str(ROOT / "scripts" / "plan_timeline.py"),
                "--data-dir", str(data), "--gap", "0.2", "--tail", "1.0",
                "--intro-tail", "0.5", "--outro-tail", "0.7",
            ], capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stderr)
            obj = json.loads((data / "timings.json").read_text(encoding="utf-8"))
            self.assertAlmostEqual(obj["total"], 7.9, places=3)
            self.assertEqual([s["id"] for s in obj["scenes"]], ["intro", "body", "outro"])
            self.assertAlmostEqual(obj["scenes"][1]["start"], 3.7, places=3)
            self.assertAlmostEqual(obj["scenes"][1]["segments"][0]["start"], 3.7, places=3)
            self.assertAlmostEqual(obj["scenes"][2]["end"], 7.9, places=3)

    def test_build_narration(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td)
            script = {
                "scenes": [
                    {"id": "intro", "title": "Intro", "segments": ["Hello intro."]},
                    {"id": "body", "title": "Body", "segments": ["First body line.", "Second body line."]},
                    {"id": "outro", "title": "Outro", "segments": ["Thanks."]},
                ]
            }
            (data / "script.json").write_text(json.dumps(script), encoding="utf-8")
            clip_dir = data / "analysis" / "trimmed"
            write_wav(clip_dir / "intro_1.wav", 0.5)
            write_wav(clip_dir / "body_1.wav", 1.0)
            write_wav(clip_dir / "body_2.wav", 0.75)
            write_wav(clip_dir / "outro_1.wav", 0.5)
            timeline = {
                "gap": 0.2, "total": 3.15,
                "scenes": [
                    {"id": "intro", "start": 0.0, "end": 0.7},
                    {"id": "body", "start": 0.7, "end": 2.65},
                    {"id": "outro", "start": 2.65, "end": 3.15},
                ],
            }
            (data / "timeline.json").write_text(json.dumps(timeline), encoding="utf-8")
            r = subprocess.run([
                sys.executable, str(ROOT / "scripts" / "build_narration.py"),
                "--data-dir", str(data), "--skip-scenes", "intro,outro",
                "--out-audio", str(data / "narration.wav"),
                "--out-ass", str(data / "subtitles.ass"),
                "--out-srt", str(data / "captions.srt"),
                "--out-text", str(data / "narration.txt"),
            ], capture_output=True, text=True, encoding="utf-8", errors="replace")
            self.assertEqual(r.returncode, 0, r.stderr)
            with wave.open(str(data / "narration.wav"), "rb") as w:
                self.assertAlmostEqual(w.getnframes() / w.getframerate(), 3.15, places=2)
            ass = (data / "subtitles.ass").read_text(encoding="utf-8-sig")
            self.assertEqual(ass.count("Dialogue:"), 2)
            self.assertIn("First body line.", ass)
            self.assertNotIn("Hello intro.", ass)
            self.assertIn("0:00:00.70", ass)
            self.assertIn("0:00:01.90", ass)
            srt = (data / "captions.srt").read_text(encoding="utf-8-sig")
            self.assertIn("Hello intro.", srt)
            self.assertEqual(srt.count("-->"), 4)

    def test_server_state_and_targets(self):
        with tempfile.TemporaryDirectory() as td:
            data = Path(td)
            (data / "script.json").write_text(json.dumps({
                "scenes": [
                    {"id": "intro", "title": "Opening", "segments": ["one", "two"]},
                    {"id": "end", "segments": ["three"]},
                ]
            }), encoding="utf-8")
            (data / "manifest.json").write_text(json.dumps({
                "brand": "Test Studio", "heading": "Test heading", "titles": {"end": "Ending"},
            }), encoding="utf-8")
            (data / "audio").mkdir()
            (data / "audio" / "durations.json").write_text(json.dumps({
                "intro_1.wav": 12.5, "intro_2": {"dur": 8.0},
            }), encoding="utf-8")
            (data / "user_audio").mkdir()
            (data / "user_audio" / "intro_1.webm").write_bytes(b"x" * 10)
            s = VoiceState(data, None, None)
            m = s.meta()
            self.assertEqual(m["total"], 3)
            self.assertEqual(m["project"]["brand"], "Test Studio")
            self.assertEqual(m["scenes"][0]["title"], "Opening")
            self.assertEqual(m["scenes"][1]["title"], "Ending")
            self.assertEqual(m["scenes"][0]["segments"][0]["target"], 12.5)
            self.assertEqual(m["scenes"][0]["segments"][1]["target"], 8.0)
            self.assertEqual(list(s.saved()), ["intro_1"])


if __name__ == "__main__":
    unittest.main()
