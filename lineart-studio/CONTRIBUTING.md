# Contributing

Thanks for improving Line Art Studio!

## Good first contributions

- Test and tune presets for new illustration styles (flat vector, manga, scanned manuals, photographed drawings) using synthetic or redistributable examples.
- Improve SVG contour tracing (curve fitting, simplification presets, compact paths) while keeping the dependency-free frontend.
- Improve ICO rendering for small icon sizes.
- Add UI languages, accessibility improvements and responsive/keyboard polish.
- Document real failure cases with reproducible, synthetic images.

## Content and privacy rules

- Never commit real client product renders, manuals, company logos, personal data or screenshots without permission. Add synthetic fixtures or small redistributable images with an explicit license note.
- Keep `requirements.txt` minimal and pin important versions; document any new dependency in `THIRD_PARTY_NOTICES.md`.
- Keep the browser page self-contained: no third-party JavaScript libraries, fonts or CDN assets.
- Preserve the loopback-only server, Host/Origin validation, strict CSP and no-disk/no-log handling of uploaded images.
- Keep README.md and README.zh-CN.md in sync and update CHANGELOG.md for user-visible changes.

## Local checks

```bash
cd lineart-studio
python -m venv .venv
# Windows: .venv\Scripts\python.exe -m pip install -r requirements.txt
# macOS/Linux: .venv/bin/python -m pip install -r requirements.txt
python -m pip install -r requirements.txt
python -m unittest discover -v -s tests
```

From the repository root the same suite runs with `python -m unittest discover -v -s lineart-studio/tests` after installing `lineart-studio/requirements.txt`.

Tests must use synthetic images (generated in code) or explicitly redistributable fixtures. Avoid depending on a real Qt/QML or product image in CI.

## Pull requests

1. Keep one focused change per pull request.
2. Add or update tests for core processing, API endpoints and UI behaviour when changing them.
3. Run the local checks and report the commands used.
4. By contributing, you agree your contributions are licensed under the MIT License (see `LICENSE`).
