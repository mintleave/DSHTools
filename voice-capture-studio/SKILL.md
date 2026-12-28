---
name: voice-capture-studio
description: Use when a task needs local voice-over recording with the user's own voice, microphone/silence troubleshooting, per-segment narration analysis, speech-to-text comparison against a script, voice-led timeline planning, or narration audio + ASS/SRT subtitle assembly. The reusable toolkit lives in this skill's base directory; reuse it instead of rebuilding a recorder and analysis scripts.
---

# Voice Capture Studio

This skill's base directory is the toolkit root. Read `README.md` (or `README.zh-CN.md`) there before starting. The recorder is local-only (127.0.0.1) and recordings are saved to the caller's project directory, never uploaded.

## Core rules

- If the user asks for **their own voice**, never substitute TTS or cloned/synthetic speech. Ask the user to record with the local recorder or supply their own audio.
- Never simulate recording with a fake microphone. Only the user can speak the lines.
- Do not delete or overwrite user recordings without consent; re-recording a segment replaces only that segment.
- If audio is silent, check microphone state first (see below) instead of assuming the preview player is broken.
- Rebuild subtitles from what the user **actually said** when they report edits/omissions; inspect both transcription passes and update `script_user.json`.
- Run the recorder server and analysis pipeline with the Python environment where `requirements.txt` is installed. On DSH Desktop (Windows) that is typically `%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`; `python` is fine in a normal venv/conda environment.

## Quick workflow

```powershell
# $tool = the toolkit root (this skill's base directory), e.g. set it to that path:
$tool = '<toolkit-root>'
$py   = 'python'
```

1. **Prepare a project directory.** Put `script.json` (scenes: `id`, optional `title`, `segments`) there; optionally `manifest.json` (branding / `stt_vocab`) and reference durations (`audio/durations.json`). See `examples\quickstart`.
2. **Start the recorder** and let the user record:
   ```powershell
   & $py "$tool\server\record_voice_server.py" --data-dir D:\path\to\project --port 8787 --open
   ```
   The page handles per-segment recording, mic selection, live input meter, 3-2-1 countdown, silent-take rejection, re-record and auto-save to `<data-dir>\user_audio\`.
3. **If the user reports no sound / silent preview:** inspect:
   ```powershell
   & $py "$tool\scripts\mic_diagnose.py" --list
   ```
   `立体声混音 / Stereo Mix` only records system playback. The `麦克风阵列` microphone must not be muted. If it is muted and the user agrees, run:
   ```powershell
   & $py "$tool\scripts\mic_diagnose.py" --unmute --match "麦克风阵列"
   ```
   Then reload the recorder page; confirm it selects the microphone array and the input level moves.
4. **Analyze recordings** after the user says they are done:
   ```powershell
   & $py "$tool\scripts\analyze_voice.py" --data-dir D:\path\to\project --stt on
   ```
   Outputs: `analysis\report.md`, `analysis\manifest.json`, `analysis\wav`, `analysis\trimmed`, optional `analysis\wav16k`, `analysis\transcripts.json`, `analysis\transcript_comparison.md`.
   Review both transcription passes. If the user omitted/changed words, create `script_user.json` reflecting the actual speech before building subtitles.
5. **Plan timings** (for screen recording / pacing):
   ```powershell
   & $py "$tool\scripts\plan_timeline.py" --data-dir D:\path\to\project
   ```
   Writes `<data-dir>\timings.json` (scene/segment starts, durations, gap, total).
6. **Build narration + subtitles**:
   ```powershell
   & $py "$tool\scripts\build_narration.py" --data-dir D:\path\to\project `
     --script D:\path\to\project\script_user.json --offset 0.82 --skip-scenes intro,outro
   ```
   Writes `<data-dir>\narration.wav`, `subtitles.ass`, `captions.srt`, `narration.txt`.
   If you have an actual screen recording timeline (`timeline.json` with scene `start`/`end`), pass it via `--timeline`; use `--offset` equal to the recording's lead-in.
7. **Encode** with ffmpeg (H.264/AAC, burn ASS), validate audio level, duration and subtitle sync; see README for the command template.

The toolkit was validated end-to-end on an 18-segment demo: user-recorded clips → silence trim → Whisper transcript comparison → re-timed screen recording → per-clip normalized voice track → ASS/SRT → final MP4.
