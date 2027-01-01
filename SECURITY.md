# Security

DSHTools contains local-first tools intended to run on a developer's own machine.

## General boundary

- Do not expose local tool servers to public networks. Voice Capture Studio's recorder binds to `127.0.0.1` and has no authentication by design.
- Recordings, transcripts and generated media are sensitive personal data. Keep them in project directories, outside version control.
- Do not commit credentials, tokens, personal paths or private model weights.
- Skills that call models may send pasted content to the configured model provider. Client Translation also offers an optional loopback-only browser workbench: never expose its port publicly, keep API keys in server-side environment variables, do not paste credentials, and follow your organization's data-handling policy.
- Line Art Studio runs its image processing locally in memory and never sends images to a third-party service; its workbench is loopback-only. Do not expose its port publicly, and treat product renders, manuals and logos as potentially confidential when choosing what to commit or share.
- Tools that change system state must require an explicit opt-in flag (for example `mic_diagnose.py --unmute`).

## Tool-specific security

- [Voice Capture Studio security notes](voice-capture-studio/SECURITY.md)
- [Client Translation security and privacy notes](cn-en-client-translation/SECURITY.md)
- [Line Art Studio security notes](lineart-studio/SECURITY.md)

## Reporting

Please avoid posting exploit details in a public issue. Use GitHub's private vulnerability reporting for this repository (Security → Report a vulnerability), or open a minimal issue asking for a private channel.
