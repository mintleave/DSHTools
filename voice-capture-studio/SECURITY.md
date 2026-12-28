# Security

## Design boundary

Voice Capture Studio is a **local-only** utility:

- the recorder HTTP server binds to `127.0.0.1` by default and has no authentication by design;
- recordings and analysis results stay inside the project directory you pass with `--data-dir`;
- the optional Whisper model runs locally; no audio is sent to a cloud API by this repository;
- the HTTP API accepts raw audio uploads only for known `(scene, index)` pairs and up to 30 MB per request.

Do **not** change `--host` to `0.0.0.0` or expose the recorder port to a public network. The service is not hardened for multi-user or internet-facing use.

## Reporting

If you find a security issue, please avoid posting exploit details in a public issue. Use GitHub's private vulnerability reporting for the repository (Security → Report a vulnerability), or open a minimal issue asking for a private contact channel.

## Optional system changes

`scripts/mic_diagnose.py --unmute` changes Windows microphone mute state through the Core Audio API. It only acts when explicitly invoked with `--unmute` and `--match`; review `--list` first and only run it with explicit user consent.
