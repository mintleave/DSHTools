# Smoke test record — v1.0.0 (2026-12-28)

Tested with Python 3.12 (Windows 11), Chrome, and WSL FFmpeg 4.4.2.

## 1. Generic recorder + quickstart

- Started `server/record_voice_server.py --data-dir examples\quickstart --port 8790`.
- `/api/meta`: total = 4, scenes = 3; manifest title/heading applied.
- Playwright + fake microphone: page showed title `配音录制工作台 · Quickstart`, total 4, selected a recording device, saved `intro_1.webm` (~45 KB), progress = 1/4, no JS errors.
- Launcher `start-recorder.ps1 -DataDir examples\quickstart -Port 8791` started successfully and `/api/health` returned `{"ok":true,"total":4}`.
- Screenshot: `docs/assets/recorder-quickstart.png`.
- The quickstart recording and generated test logs were removed after the test.

## 2. Real 18-segment recording project

Project used: a private 18-segment Chinese voice-over project (local only; recordings, subtitles and transcripts are not committed).

- `scripts/analyze_voice.py --stt on`:
  - found 18/18, trimmed total **312.98 s**, warnings 0;
  - reference duration deltas populated (e.g. intro_1 -5.83s, intro_2 +3.86s);
  - STT status `ok`, 18/18 transcripts; `script_prompted` vs original mostly 0.89–1.00; both passes written to `analysis/transcript_comparison.md`;
  - confirmed actual edits in `intro_1`, `intro_2`, `network_1`, `batch_1`, `manufacturer_1`, `trace_1`, `outro_1`, which were then reflected in `script_user.json`.
- `scripts/plan_timeline.py`: wrote `timings_demo.json`; total **329.08 s**, per-scene durations:
  intro 36.60, login 33.76, network 33.26, batch 43.58, newbatch 44.06, manufacturer 40.46, confirm 49.52, trace 30.34, outro 17.50.
- `scripts/build_narration.py --timeline timeline.json --offset 0.82 --skip-scenes intro,outro`:
  - output `narration.wav` **328.33 s**, 18 cues, per-clip gains 0.757–1.216, peak 0.97;
  - ASS/SRT generated; subtitle times matched the actual user speech, including omitted intro greeting and omitted outro thanks.
- Also tested `build_narration.py` from the planned timings (no actual screen timeline): worked, 329.08 s.
- Reference final video built from these assets: 5:28, H.264/AAC 1600×900, loudness normalized to about -16 LUFS.

## 3. Microphone diagnostics

- `scripts/mic_diagnose.py --list` reported:
  - `立体声混音 (Realtek(R) Audio)` state Disabled, mute 0;
  - `麦克风 (Realtek(R) Audio)` state Unplugged, mute 0;
  - `麦克风阵列 (Realtek(R) Audio)` state Active, mute **0** (after unmute), vol 1.00.
- During the original demo work the mic array was `mute=1`; unmuting it (via pycaw) restored non-silent recordings. The recorder’s input meter and silent-take rejection are the safeguards in the toolkit.

All test outputs that contained project-specific narration (logs / generated wav / ASS / subtitles) were removed from the toolkit folder; they remain only in the private project directory.
