# Contributing

Thanks for considering a contribution!

## Good first contributions

- More unit tests for subtitle wrapping / timeline calculations
- English UI text (the recorder defaults to Chinese)
- Cross-platform microphone diagnostics
- A reusable screen-recording timeline example or Playwright helper
- Better model download / offline installation docs

## Local checks

```bash
python -m pip install numpy
python -m unittest discover -v -s tests
```

Optional full-stack checks need Chrome, ffmpeg and the optional Python packages:

```bash
python -m pip install -r requirements.txt
python scripts/download_model.py
```

## Pull requests

1. Keep one focused change per PR.
2. Add/update tests under `tests/` when behaviour changes.
3. Do not commit recordings, model weights, API keys, `.env` files, absolute user paths, or personal information.
4. Keep docs in both `README.md` and `README.zh-CN.md` in sync when user-facing usage changes.
5. Run the local checks before opening the PR.

By contributing, you agree your contributions are licensed under the MIT License (see `LICENSE`).

## Privacy

Voice recordings are sensitive personal data. Never attach a user's recordings or transcripts to issues/PRs unless the user explicitly asked you to and the content has been reviewed and minimized.
