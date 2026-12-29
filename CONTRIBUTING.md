# Contributing

Thanks for improving DSHTools!

## Adding a tool

Create a self-contained directory at the repository root:

```text
<tool-name>/
├─ README.md / README.zh-CN.md   # purpose, install, usage, privacy, troubleshooting
├─ SKILL.md                      # optional: agent/harness entry point
├─ tests/                        # runnable checks
└─ …                             # source, examples, model-fetch helpers
```

Then add it to the tools table in both `README.md` and `README.zh-CN.md`, and make sure the root `.github/workflows/tests.yml` runs its tests.

Tools should work without DeepSeek Harness; DSH skill integration is an optional extra.

## Local checks

```bash
python -m pip install numpy
python -m unittest discover -v -s voice-capture-studio/tests
python -m unittest discover -v -s cn-en-client-translation/tests
```

The Client Translation checks need no extra packages. Tool-specific guidance: [Voice Capture Studio](voice-capture-studio/CONTRIBUTING.md) and [Client Translation](cn-en-client-translation/CONTRIBUTING.md).

## Privacy and repository hygiene

- Never commit voice recordings, transcripts, real client emails, quotations, contracts, API keys, tokens, `.env` files, personal paths or downloaded model weights.
- `voice-capture-studio/examples/quickstart` stays text-only.
- Anonymize and minimize any client communication before using it in an example; the shipped references must contain only generic placeholders.
- Do not attach user audio or confidential client documents to issues or pull requests.
- Keep README examples generic and reproducible.

## Pull requests

1. Keep one focused change per pull request.
2. Update tests and both README languages when user-facing behaviour changes.
3. Run the tests and report the commands used.
4. By contributing, you agree your contributions are licensed under the MIT License (see `LICENSE`).
