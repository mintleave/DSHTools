# Changelog

## 1.0.0 — 2026-12-28

First public release.

### Added
- Local per-segment voice-over recorder with device selection, live input meter, 3-2-1 countdown, silent-take rejection, re-record and auto-save.
- Microphone diagnostics for Windows (`立体声混音` vs `麦克风阵列`; muted device detection).
- Audio analysis: decode, silence trim, duration/RMS/peak/clipping stats, optional reference-duration delta.
- Optional local faster-whisper transcription, with script-prompted + vocabulary-prompted comparison to review actual script edits.
- Timeline planner driven by the user's real speaking pace.
- Narration builder with per-clip loudness normalization and synchronized ASS/SRT subtitle generation.
- Generic examples, launcher, model fetch helper, unit tests and GitHub Actions workflow.
