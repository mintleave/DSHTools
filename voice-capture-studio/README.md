# Voice Capture Studio

**Local voice-over recording · speech analysis · transcript-vs-script review · narration + subtitle assembly**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/) [![Tests](https://img.shields.io/badge/tests-unittest-2ea44f.svg)](.github/workflows/tests.yml)

English | [简体中文](README.zh-CN.md)

![Voice Capture Studio recorder](docs/assets/recorder-quickstart.png)

Voice Capture Studio is a small, local-first toolchain for producing a **real human voice-over** without assembling a recording studio from scratch. It was extracted from a real project where a user read an 18-segment script, recorded every segment in a browser, fixed microphone issues, checked the actual words against the script, re-timed the screen recording to the user's real speaking pace, and generated a narration track plus burned-in subtitles.

It is intentionally narrow: **record the user's own voice, analyse it, and align it**. It does not synthesise or clone voices.

---

## Features

| Module | What it does | Entry point |
|---|---|---|
| Per-segment recorder | Local web teleprompter: microphone selector, live input level, 3-2-1 countdown, silent-take rejection, per-segment re-record, auto-save, progress recovery | `server/record_voice_server.py` + `server/recorder.html` |
| Microphone diagnostics | Lists Windows capture endpoints, detects muted mics and the "Stereo Mix" trap; optional explicit unmute | `scripts/mic_diagnose.py` |
| Voice analysis | Decode any browser recording, trim leading/trailing silence, measure duration / RMS / peak / clipped samples, compare against reference durations, write a report + manifest | `scripts/analyze_voice.py` |
| Transcript review | Optional local faster-whisper passes: script-prompted vs vocabulary-only prompted; helps spot where the speaker actually deviated from the script | `scripts/analyze_voice.py --stt on` |
| Timeline planning | Plans scene and segment start/end times from real speaking durations, including action/transition tails | `scripts/plan_timeline.py` |
| Narration + subtitles | Joins trimmed clips, normalises per-clip loudness, emits WAV + ASS/SRT with Chinese-aware punctuation wrapping | `scripts/build_narration.py` |
| Model fetch helper | Downloads the optional `faster-whisper-small` model on demand (not committed to git) | `scripts/download_model.py` |

**Design principles**

- If the user asks for *their own voice*, we only record and process real audio. No TTS, no voice cloning, no stand-in.
- Everything runs locally: the recorder binds to `127.0.0.1`; recordings stay in the project directory; Whisper inference is local.
- Every sentence is a separate recording. A mistake costs one re-record.
- Text, timing, audio and subtitles are derived from what was actually said, not silently forced back to the original script.
- The toolkit is project-agnostic: pass any project directory via `--data-dir`.

---

## How it works

```text
script.json (scenes + segments)
        │
        ▼
[ Browser recorder ] ──► user_audio/<scene>_<n>.webm
        │
        ▼
[ analyze_voice.py ] ──► analysis/trimmed/*.wav + report + manifest
        │                 └─ optional Whisper transcripts / comparison
        ▼
[ plan_timeline.py ] ──► timings.json (scene durations, starts, tails)
        │
        ├──► (optional) re-record screen using these durations
        │                 └─ timeline.json (actual start/end + capture offset)
        ▼
[ build_narration.py ] ──► narration.wav + subtitles.ass + captions.srt
        │
        ▼
ffmpeg (burn ASS, encode H.264/AAC) ──► final MP4
```

The repository also ships the **optional** `SKILL.md` used to register this toolkit as a DeepSeek Harness user skill; see [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md). It is not required for normal use.

---

## Requirements

- **Python 3.10+**
- **Google Chrome or Microsoft Edge** for the recorder page (uses `getUserMedia` + `MediaRecorder` over `http://127.0.0.1`).
- **FFmpeg** for decoding recordings (and for the final video mux). On Windows, the scripts can automatically fall back to FFmpeg installed inside WSL; alternatively set `VOICE_FFMPEG_BIN` to a Windows `ffmpeg.exe`.
- Optional analysis dependencies: `numpy`, `faster-whisper`, `pycaw`, `comtypes` (`pip install -r requirements.txt`).
- Optional model: `Systran/faster-whisper-small` (~461 MB `model.bin`). **Not committed to git.** Download once with `python scripts/download_model.py`; `analyze_voice.py --stt on` can also fetch it on first use. If Hugging Face is slow, use `--mirror https://hf-mirror.com` or set `HF_ENDPOINT`.
- The recorder server itself uses **only the Python standard library**. You can start recording before installing any analysis dependencies.

```bash
python -m pip install -r requirements.txt
python scripts/download_model.py          # optional; only for --stt
```

---

## Quick start

The examples below use a directory `./my-project` (any path works). PowerShell examples assume you are in the `voice-capture-studio/` tool directory.

```powershell
$py   = 'python'                    # or the Python where requirements are installed
$proj = 'D:\voice-projects\my-demo' # any directory you like
```

### 1. Write the script

Create `$proj\script.json`:

```json
{
  "scenes": [
    { "id": "intro", "title": "Intro", "segments": ["Hello, this is my demo."] },
    { "id": "body",  "title": "Body",  "segments": ["First paragraph.", "Second paragraph."] },
    { "id": "outro", "title": "Outro", "segments": ["Thanks for watching."] }
  ]
}
```

- `id`: letters, digits, `_` or `-`.
- `segments`: array of strings; each is one recording step and typically 10–25 s.
- `title` is optional; you can also provide display titles via `manifest.json`'s `scene_titles`.

Optional `manifest.json` customises the page and transcription vocabulary:

```json
{
  "brand_mark": "声",
  "brand": "Voice Studio · 配音录制工作台",
  "page_title": "Voice Capture Studio",
  "heading": "Use your own voice",
  "intro": "The script has {total} segments. Read each one naturally; nothing is timed.",
  "done_text": "All {total} recordings are saved!",
  "stt_vocab": "Project-specific names, acronyms and technical terms"
}
```

`{total}` is replaced with the real segment count. If you have an existing reference narration, create `audio/durations.json`, e.g. `{"intro_1": 12.3, "intro_2": 8.0}`; the analyzer will show the delta.

### 2. Record — have the user speak

```powershell
# Windows launcher (auto-finds Python)
powershell -ExecutionPolicy Bypass -File .\start-recorder.ps1 -DataDir $proj -Port 8787 -Open

# Or directly on any platform
python server\record_voice_server.py --data-dir $proj --port 8787 --open
```

The page provides:

- microphone selector (prefers a concrete microphone array over Stereo Mix);
- live input level bar ("有声音，正在拾音 ✓" when the mic is actually picking up speech);
- 3-2-1 countdown after clicking **开始录音**;
- **停止并保存** saves `user_audio/<scene>_<index>.webm` locally; **重新录** overwrites only that segment;
- **silent-take guard**: if no speech energy is detected, the take is rejected and the previous good file is untouched;
- saved segments survive a page reload; **刷新设备** re-enumerates inputs.

> The recorder UI text is Chinese by default. `manifest.json` can replace the brand, heading, intro and done text.

### 3. If a recording is silent

First inspect Windows capture endpoints:

```powershell
python scripts\mic_diagnose.py --list
```

Common findings:

- `立体声混音 (Realtek(R) Audio)` / `Stereo Mix` is **system playback**, not a human microphone. Select a real microphone in the recorder page.
- The microphone array is **muted** (`mute=True`). Unmuting changes a system setting, so confirm with the user first:
  ```powershell
  python scripts\mic_diagnose.py --unmute --match "麦克风阵列"
  ```
  Then reload the recorder page and confirm the live meter moves. `mic_diagnose.py` requires `pycaw` + `comtypes` and is Windows-only.

### 4. Analyze

```powershell
python scripts\analyze_voice.py --data-dir $proj --stt on
```

Outputs under `$proj\analysis\`:

- `report.md` — duration, reference delta, peak, RMS, clipped samples, trim range, missing/quiet warnings;
- `manifest.json` — machine-readable measurements for the next stage;
- `wav/*.wav` (22.05 kHz mono), `wav16k/*.wav` (for Whisper), `trimmed/*.wav` (speech-trimmed; used downstream);
- `transcripts.json` + `transcript_comparison.md` — two-pass Whisper comparison.

**How to use the two transcript passes**

- `script_prompted`: the original segment text is passed as the Whisper prompt. If it matches the script, the speaker probably read it as written.
- `vocab_prompted`: only a brief domain-vocabulary prompt is passed. This is better at revealing actual omissions or rewording.
- Whisper `small` still makes mistakes on proper nouns, English abbreviations and numbers. A low similarity score is **not proof** of an edit. Compare both passes with the duration and the original text.
- If the user really omitted or reworded sentences, write `script_user.json` with the actual words. Build subtitles from that file. Do not add text the user did not say.

### 5. Plan timing and build narration + subtitles

```powershell
python scripts\plan_timeline.py --data-dir $proj
python scripts\build_narration.py --data-dir $proj `
  --script $proj\script_user.json `
  --skip-scenes intro,outro
```

`plan_timeline.py` writes `timings.json` with per-scene and per-segment `start`/`end`/`duration`, `gap`, and total length. Useful options:

- `--gap 0.30` — pause between segments;
- `--tail 1.50` — action/transition tail for ordinary scenes;
- `--intro-tail 1.40`, `--outro-tail 1.50` — tails for the first/last scene.

`build_narration.py` writes:

- `narration.wav` — trimmed clips placed on the timeline, each gain-normalised towards `--target-rms 0.07` (capped at peak 0.98), with fade-in/out;
- `subtitles.ass` — burned-in caption style (Microsoft YaHei 28, dark navy box, up to 48 chars/line, punctuation-aware wrapping);
- `captions.srt` — all scenes (including intro/outro) for upload as a soft subtitle track;
- `narration.txt` — timecoded actual narration text.

Useful options: `--timeline <json>`, `--offset <sec>`, `--skip-scenes`, `--font`, `--font-size`, `--max-chars`, `--target-rms`, `--fade-in`, `--fade-out`.

---

## Project data layout

```text
<project>/
├─ script.json              # original prompt script
├─ script_user.json         # optional: words as actually spoken (subtitles use this)
├─ manifest.json            # optional: UI copy + stt_vocab
├─ audio/durations.json     # optional reference durations
├─ user_audio/              # recordings written by recorder (webm/wav/m4a/ogg)
├─ analysis/                # analyze_voice.py outputs
├─ timings.json             # plan_timeline.py output
├─ timeline.json             # optional actual screen-recording timeline
├─ narration.wav
├─ subtitles.ass
├─ captions.srt
└─ narration.txt
```

`script.json`:

```json
{
  "scenes": [
    { "id": "intro", "title": "Intro", "segments": ["First line.", "Second line."] }
  ]
}
```

`timeline.json` can be either actual capture data (`sessionStartMs`, `endMs`, scenes with `start`/`end`), or simply planned scene starts/ends (`gap`, `total`, scenes with `start`/`end`). `build_narration.py` accepts `timings.json` directly when no screen recording timeline exists.

### Screen-recording offset

If you re-record a screen recording using the planned durations, the first real frame is often a fraction of a second before or after the recording session timestamp. Calibrate `--offset` from the first transition frame: `video_time = timeline.start - offset`. In the original 18-segment project the calibrated offset was `0.82 s`. Subtitles and the audio track both use the same offset, so they stay in sync.

---

## Recorder HTTP API

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | recorder page |
| GET | `/api/meta` | `{project, scenes:[{id,title,segments:[{index,text,target}]}], total}` |
| GET | `/api/status` | `{saved:{scene_index:{size,mtime,url}}, total}` |
| GET | `/api/health` | health check |
| GET | `/user_audio/<file>` | play back an uploaded recording |
| POST | `/api/upload?scene=<id>&index=<1-based>` | raw audio body (`audio/webm;codecs=opus`, wav/m4a/ogg accepted); saves `<scene>_<index>.<ext>` |
| POST | `/api/delete?scene=<id>&index=<1-based>` | delete one recording |

Uploads > 30 MB or < 1 KB are rejected. Unknown scene/index pairs are rejected. The server binds to `127.0.0.1` by default.

---

## Final video muxing example

Given a 1600×900 `screen.webm`, `narration.wav`, `subtitles.ass`, and total duration `328.333 s` (using WSL ffmpeg here):

```bash
BASE=/mnt/d/path/to/project
ffmpeg -y -i "$BASE/screen.webm" -i "$BASE/narration.wav" \
  -filter_complex "[0:v]ass=$BASE/subtitles.ass,fade=t=in:st=0:d=0.35,fade=t=out:st=327.55:d=0.75[v];[1:a]loudnorm=I=-16:TP=-1.5:LRA=9,afade=t=out:st=327.6:d=0.7[a]" \
  -map "[v]" -map "[a]" -t 328.333 -r 25 \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart "$BASE/final.mp4"
```

- Set `-t` to `timeline_end - offset`.
- Use an ASS-capable FFmpeg build and make the chosen font visible to fontconfig/WSL (e.g. `Microsoft YaHei`).
- Aim for about **-16 LUFS integrated**, true peak <= **-2 dBFS**. Measure with `ffmpeg -filter_complex ebur128=peak=true`; if needed, remux audio-only with a few dB of gain.
- Check duration, start sync, end fade, and that the right subtitle cue is visible at several timestamps.

---

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Preview has no sound | Inspect levels with `analysis/report.md` or `ffmpeg volumedetect`; digital silence is often -91 dB. Run `mic_diagnose.py --list`: Stereo Mix selected or microphone array muted. |
| Recorded Stereo Mix | It captures system playback, not speech. Pick the concrete microphone array in the page; unmute it if needed. |
| Saved but nearly silent | The recorder meters live input and rejects takes with almost no signal. Move closer, raise input volume, or use a headset mic. |
| Segment is 1–2 s longer/shorter than the original TTS | Normal. Re-plan timing from actual durations (`analyze_voice.py` → `plan_timeline.py`). |
| User "slightly changed" the script | Read `analysis/transcript_comparison.md`; compare both passes with the script. Only then write `script_user.json`. |
| User skipped a sentence | Remove it from `script_user.json`; do not add words the user never said. Re-record only if the user wants. |
| Whisper misrecognises terminology | `script_prompted` often fixes it; add terms in `manifest.json.stt_vocab`; always review. |
| Model download fails | Run `python scripts/download_model.py --mirror https://hf-mirror.com`, or pass `--model <local model dir>` to `analyze_voice.py`. |
| FFmpeg not found | Install FFmpeg in PATH, set `VOICE_FFMPEG_BIN` to ffmpeg.exe, or have WSL FFmpeg available. |
| Subtitles cover important UI | Use `--skip-scenes intro,outro` when title/outro slides already contain the text; adjust `--font-size`/`--max-chars`. |
| Browser asks for microphone permission | Use Chrome/Edge on `http://127.0.0.1:<port>/`, click Allow, then **刷新设备**. |

---

## Privacy, security and limitations

- **Local by default**: HTTP server binds to `127.0.0.1` with no authentication. Never expose it to a network by setting `--host 0.0.0.0`.
- **Sensitive data**: recordings and transcripts are personal data. Keep them in the project directory, do not commit them, and delete them when no longer needed.
- **Model**: Whisper runs locally after the one-time download. No audio is sent to a cloud API by this project.
- **Mic control**: `mic_diagnose.py --unmute` changes a Windows system setting. It only runs with explicit `--unmute --match ...`; review `--list` first and obtain user consent.
- **Limits**: Chinese-oriented subtitle wrapping; single narrator; Whisper `small` output must be reviewed; timelines require cooperation from your screen-recording script; UI copy defaults to Chinese (customisable via `manifest.json`).

---

## Optional: DeepSeek Harness integration

The repository's `SKILL.md` can be installed as a user-level DeepSeek Harness skill named `voice-capture-studio`, so DSH sessions can discover and load it. This is optional and the toolkit does not depend on DSH. See [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md) for a symlink/junction setup and example prompts.

---

## Tests and validation

```bash
python -m pip install numpy
python -m unittest discover -v -s tests
```

The suite covers subtitle wrapping, silence trimming, timeline planning, audio/subtitle generation (with synthetic WAVs; no ffmpeg/model required) and recorder state/API models. GitHub Actions runs it on Ubuntu and Windows with Python 3.10 and 3.12.

The v1.0.0 smoke test with an actual 18-segment user recording is recorded in [`tests/SMOKE_TEST.md`](tests/SMOKE_TEST.md).

---

## Contributing, security, license

- [CONTRIBUTING.md](CONTRIBUTING.md) — local checks, PR expectations, privacy rules.
- [SECURITY.md](SECURITY.md) — local-only boundary and reporting.
- [CHANGELOG.md](CHANGELOG.md) — release history.
- **License: MIT** — see [LICENSE](LICENSE). Third-party components and the separately downloaded Whisper model are described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

If you use this in academic or derivative work, a link back to the repository is appreciated.
