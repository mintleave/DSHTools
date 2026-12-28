# Third-party notices

Original code in DSHTools is licensed under the MIT License (see `LICENSE`). Individual tools may use or build on separate third-party components.

## Voice Capture Studio

See [voice-capture-studio/THIRD_PARTY_NOTICES.md](voice-capture-studio/THIRD_PARTY_NOTICES.md) for the complete list and notes:

- faster-whisper, CTranslate2, OpenAI Whisper — optional local speech-to-text stack;
- Systran/faster-whisper-small model weights — **not committed in this repository**, downloaded separately by the user and subject to the model card's terms;
- pycaw / comtypes — optional Windows microphone diagnostics;
- FFmpeg — external executable, not bundled; install your own build and comply with its license;
- Google Chrome / Microsoft Edge and the Microsoft YaHei system font are prerequisites, not redistributed.

The bundled recorder web page uses no third-party JavaScript libraries or CDN assets.
