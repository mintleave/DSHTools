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

## Client Translation

See [cn-en-client-translation/THIRD_PARTY_NOTICES.md](cn-en-client-translation/THIRD_PARTY_NOTICES.md) for the notes. In short:

- the original text and documentation are released under the MIT License (see the tool's `LICENSE`);
- no third-party code, model weights, fonts, images or other assets are bundled; the browser page uses no third-party JavaScript, CSS, fonts or CDN assets, and the server uses only the Python standard library;
- `Incoterms®` is a registered trademark of the International Chamber of Commerce; references are for general translation context only and this project is not affiliated with or endorsed by the ICC;
- generated translations depend on the model and provider configured by the user; this tool includes no model or inference code.
