# DSHTools

**Local-first utilities for DeepSeek Harness and agent-assisted workflows.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Tests](https://img.shields.io/badge/tests-unittest-2ea44f.svg)](.github/workflows/tests.yml) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

English | [简体中文](README.zh-CN.md)

DSHTools is a growing collection of reusable, self-contained tools extracted from real work with DeepSeek Harness. The rule for every tool: **keep it local, make it reusable, document it properly**.

---

## Tools

### [Voice Capture Studio](voice-capture-studio/README.md)

[![Voice Capture Studio recorder](voice-capture-studio/docs/assets/recorder-quickstart.png)](voice-capture-studio/README.md)

A complete, local voice-over workflow for **the user's own voice**:

- **Per-segment browser recorder** with microphone selection, live input meter, 3-2-1 countdown, silent-take rejection, single-segment re-record and auto-save.
- **Microphone diagnostics** for Windows: catches "Stereo Mix" confusion and muted microphone arrays.
- **Voice analysis**: decode, silence trim, duration / RMS / peak / clipping stats, reference-duration comparison.
- **Transcript-vs-script review** with local faster-whisper: script-prompted and vocabulary-prompted passes expose actual omissions or rewording.
- **Timeline planning** from the user's real speaking pace.
- **Narration + subtitle assembly**: per-clip loudness normalisation, WAV, ASS/SRT with Chinese-aware wrapping, ffmpeg mux example.

Chinese documentation: [README.zh-CN.md](voice-capture-studio/README.zh-CN.md)

---

## Quick start

```bash
git clone https://github.com/mintleave/DSHTools.git
cd DSHTools/voice-capture-studio

# Optional full analysis setup (the recorder only needs Python stdlib)
python -m pip install -r requirements.txt
python scripts/download_model.py      # optional, for --stt; model is not in git

# Record: point --data-dir at any project folder containing script.json
python server/record_voice_server.py --data-dir ./examples/quickstart --port 8787 --open
```

From there:

```bash
python scripts/analyze_voice.py --data-dir ./examples/quickstart --stt on
python scripts/plan_timeline.py --data-dir ./examples/quickstart
python scripts/build_narration.py --data-dir ./examples/quickstart
```

See the [Voice Capture Studio README](voice-capture-studio/README.md) for the full workflow, data formats, API, recorder details and troubleshooting.

---

## Repository layout

```text
DSHTools/
├─ README.md / README.zh-CN.md   # this index
├─ LICENSE / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
├─ .github/workflows/tests.yml    # runs all tool tests
└─ voice-capture-studio/          # first tool; self-contained with its own docs
   ├─ README.md / README.zh-CN.md
   ├─ server/                     # local recorder server + teleprompter UI
   ├─ scripts/                    # analysis, model fetch, timeline, narration builder
   ├─ docs/                       # DSH integration notes + screenshot
   ├─ examples/quickstart/
   └─ tests/                      # unit tests + real-project smoke test record
```

Each tool is deliberately usable on its own: copy the folder, follow its README, no dependency on the umbrella repository. Large models and personal data are never committed.

## Optional DeepSeek Harness integration

Tools may include a `SKILL.md` for optional registration as a DeepSeek Harness user skill. For Voice Capture Studio, see [docs/DSH_INTEGRATION.md](voice-capture-studio/docs/DSH_INTEGRATION.md). The tools do not require DSH.

## Tests

```bash
python -m pip install numpy
python -m unittest discover -v -s voice-capture-studio/tests
```

GitHub Actions runs the same tests on Ubuntu and Windows with Python 3.10 and 3.12.

## License

Original code in this repository is released under the **MIT License** — see [LICENSE](LICENSE). Third-party components, separately downloaded models and system prerequisites are described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Contributing & security

- [CONTRIBUTING.md](CONTRIBUTING.md) — adding a tool, local checks, privacy rules.
- [SECURITY.md](SECURITY.md) — local-only security boundary and how to report an issue.
- Never commit recordings, transcripts, tokens, personal paths or downloaded model weights.
