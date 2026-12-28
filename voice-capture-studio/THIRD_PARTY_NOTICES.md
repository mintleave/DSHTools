# Third-party notices

Voice Capture Studio's own source code is released under the MIT License (see `LICENSE`). It builds on and/or integrates with the following separate projects; their licenses are not changed by this repository:

| Component | Role | License / notes |
|---|---|---|
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) | Optional local speech-to-text engine | MIT |
| [CTranslate2](https://github.com/OpenNMT/CTranslate2) | Inference backend used by faster-whisper | MIT |
| [OpenAI Whisper](https://github.com/openai/whisper) | Original Whisper models / architecture | MIT |
| [Systran/faster-whisper-small](https://huggingface.co/Systran/faster-whisper-small) | Optional model weights (`small`, CTranslate2) | Not redistributed in this repository; fetched separately. See the model card for its license and terms. |
| [pycaw](https://github.com/AndreMiras/pycaw) / [comtypes](https://github.com/enthought/comtypes) | Optional Windows microphone mute diagnosis | MIT / MIT |
| [FFmpeg](https://ffmpeg.org/) | Audio decode/encode and final muxing (external executable, not bundled) | LGPL-2.1-or-later / GPL depending on build; install your own build and comply with its license |
| [Google Chrome](https://www.google.com/chrome/) / Microsoft Edge | Browser required for microphone recording (not bundled) | Their own terms |

The bundled recorder uses no third-party JavaScript libraries or CDN assets. The default subtitle font (Microsoft YaHei) is a system font and is not redistributed.

The Whisper model is deliberately **not** committed to git (the weights are ~461 MB). `scripts/download_model.py` downloads the public `Systran/faster-whisper-small` repository at the user's request.
