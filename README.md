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

### [Client Translation](cn-en-client-translation/README.md)

[![Client Translation browser workbench](cn-en-client-translation/docs/assets/workbench.png)](cn-en-client-translation/README.md)

**Chinese–English translation skill for communicating with overseas clients**, with a local-first reference library:

- **Agent workflow and quality gate** in `SKILL.md`: intent over word-for-word translation, locked facts and numbers, preserved commitment strength, clean client-facing output, and a pre-send checklist.
- **Offline reference library**: categorized business and trade glossary, 14 email/notice templates plus chat replies, Incoterms® 2020 and payment/document notes, technical-spec conventions, exhibition and negotiation language, Chinglish fixes and a one-page quick card.
- **Optional local browser workbench**: a loopback-only page with direction, scenario, tone and provider controls, streaming output, stop and copy. Switch between a cloud OpenAI-compatible API and a local Ollama / LM Studio model. The page uses no third-party frontend assets.
- **Bilingual documentation** and an optional DeepSeek Harness skill entry point. References and page assets are local; generating translations needs an active model.

Chinese documentation: [README.zh-CN.md](cn-en-client-translation/README.zh-CN.md)

### [Line Art Studio](lineart-studio/README.md)

[![Line Art Studio browser workbench](lineart-studio/docs/assets/workbench.png)](lineart-studio/README.md)

**Local browser workbench for turning color illustrations into print-ready black-and-white line art for manuals**, built on the MIT-licensed [`lineartization`](https://pypi.org/project/lineartization/) 1.7.0 engine:

- **Drag-and-drop preview**: drop a PNG/JPG/WebP/BMP image, compare the color original with the black-and-white line art side by side, add manual-style numbered callouts, and regenerate after tuning presets.
- **Presets for manual artwork**: color illustration/manual base, color render/hard-surface with Canny edge assist for low-contrast gradients, clean line art/poster, and black-scan/handwriting; automatic upscaling for small inputs, whitespace trimming and extra controls.
- **PNG / SVG / ICO export**: full-resolution PNG with optional transparent background, vector-traced SVG outlines, and multi-size Windows icons (16–256 px), with numbered callout annotations composited into the export.
- **Local only**: images stay in an in-memory cache, no model download, no cloud service, no third-party frontend assets. Also includes a CLI and an optional DeepSeek Harness skill.

Chinese documentation: [README.zh-CN.md](lineart-studio/README.zh-CN.md)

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

For Client Translation, register the full skill folder as a DSH user skill and ask DSH to “启动翻译工作台” (or “启动 cn-en-client-translation”) to start or open the workbench on demand. You can also run `python server/translate_web_server.py --open` from the tool folder or open the offline quick card directly. See the [Client Translation README](cn-en-client-translation/README.md) and [DSH integration notes](cn-en-client-translation/docs/DSH_INTEGRATION.md).

For Line Art Studio, create its virtual environment and install its requirements, then start the workbench — see the [Line Art Studio README](lineart-studio/README.md). It can also be registered as a DSH skill and started by saying “启动线稿工作台”. A CLI (`scripts/lineart_cli.py`) is available for direct image-path processing.

---

## Repository layout

```text
DSHTools/
├─ README.md / README.zh-CN.md   # this index
├─ LICENSE / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
├─ .github/workflows/tests.yml    # runs all tool tests
├─ voice-capture-studio/          # local voice-over workflow
│  ├─ README.md / README.zh-CN.md
│  ├─ server/                     # local recorder server + teleprompter UI
│  ├─ scripts/                    # analysis, model fetch, timeline, narration builder
│  ├─ docs/                       # DSH integration notes + screenshot
│  ├─ examples/quickstart/
│  └─ tests/                      # unit tests + real-project smoke test record
├─ cn-en-client-translation/      # Chinese–English client translation skill
│  ├─ SKILL.md / README.md / README.zh-CN.md
│  ├─ references/                  # offline glossary, templates, trade notes, quick card
│  ├─ server/ + web/               # optional loopback browser workbench
│  ├─ docs/DSH_INTEGRATION.md      # optional DSH registration
│  └─ tests/                       # standard-library package and web server checks
└─ lineart-studio/                # color illustration -> manual line-art workbench
   ├─ SKILL.md / README.md / README.zh-CN.md
   ├─ scripts/                     # lineartization core + CLI (PNG/SVG/ICO)
   ├─ server/ + web/               # loopback browser workbench
   ├─ docs/DSH_INTEGRATION.md      # optional DSH registration
   └─ tests/                       # core, web and package checks
```

Each tool is deliberately usable on its own: copy the folder, follow its README, no dependency on the umbrella repository. Large models and personal data are never committed.

## Optional DeepSeek Harness integration

Tools may include a `SKILL.md` for optional registration as a DeepSeek Harness user skill. See the integration notes for [Voice Capture Studio](voice-capture-studio/docs/DSH_INTEGRATION.md), [Client Translation](cn-en-client-translation/docs/DSH_INTEGRATION.md) and [Line Art Studio](lineart-studio/docs/DSH_INTEGRATION.md). None of the tools requires DSH: they are standalone command-line/browser tools, and their skill files are optional extras.

## Tests

```bash
python -m pip install numpy
python -m unittest discover -v -s voice-capture-studio/tests
python -m unittest discover -v -s cn-en-client-translation/tests
python -m pip install -r lineart-studio/requirements.txt
python -m unittest discover -v -s lineart-studio/tests
```

The Client Translation checks need only the Python standard library; Line Art Studio needs its `requirements.txt` (lineartization, OpenCV, scikit-image, Pillow). GitHub Actions runs all three test suites on Ubuntu and Windows with Python 3.10 and 3.12.

## License

Original code in this repository is released under the **MIT License** — see [LICENSE](LICENSE). Third-party components, separately downloaded models and system prerequisites are described in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## Contributing & security

- [CONTRIBUTING.md](CONTRIBUTING.md) — adding a tool, local checks, privacy rules.
- [SECURITY.md](SECURITY.md) — local-only security boundary and how to report an issue.
- Never commit recordings, transcripts, tokens, personal paths or downloaded model weights.
