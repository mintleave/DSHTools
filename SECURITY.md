# Security

DSHTools contains local-first tools intended to run on a developer's own machine.

## General boundary

- Do not expose local tool servers to public networks. Voice Capture Studio's recorder binds to `127.0.0.1` and has no authentication by design.
- Recordings, transcripts and generated media are sensitive personal data. Keep them in project directories, outside version control.
- Do not commit credentials, tokens, personal paths or private model weights.
- Tools that change system state must require an explicit opt-in flag (for example `mic_diagnose.py --unmute`).

## Tool-specific security

- [Voice Capture Studio security notes](voice-capture-studio/SECURITY.md)

## Reporting

Please avoid posting exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository (Security → Report a vulnerability), or open a minimal issue asking for a private channel.
