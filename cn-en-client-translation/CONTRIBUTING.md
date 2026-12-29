# Contributing

Thanks for helping improve Client Translation!

## Good first contributions

- Add industry- or region-specific terminology with a short usage note and, where relevant, a source or rationale.
- Add email or chat scenarios that occur in real client communication.
- Improve the English or Chinese documentation and examples.
- Add tests for table validity, links, terminology consistency or translation-quality checklists.
- Improve the browser workbench's accessibility, responsive layout, keyboard support, error messages or UI translations (the page currently uses Simplified Chinese) within the no-CDN constraint.
- Propose a clearly documented adapter for another agent runtime or a local translation engine (as a separate optional module, never a hidden dependency).

## Principles for content changes

1. **Keep `SKILL.md` concise.** Put long word lists, templates and examples in the relevant file under `references/` and link it from `SKILL.md`.
2. **Accuracy over volume.** Do not add invented prices, certifications, standards or legal claims. Mark region-specific usage and ambiguous terms explicitly. Follow the existing hedging language for commitments.
3. **Keep client-facing text clean.** Templates should show where internal notes belong: outside the sendable message.
4. **Protect privacy.** Never add real client emails, names, phone numbers, prices, contracts or other personal/confidential data. Use generic `[placeholders]` and anonymized examples.
5. **Keep both languages in sync.** If user-facing content changes, update `README.md` and `README.zh-CN.md`; if core lookup content changes, update `references/quick-card.md` too.
6. **Record user-visible changes.** Add an entry to `CHANGELOG.md` for notable additions or changes.
7. **Preserve the safety rules.** Tests check that the prompt-injection/data-handling guard remains in `SKILL.md` and that skill files contain no personal absolute paths or obvious secrets.
8. **Keep the browser workbench dependency-free and local-only.** Do not add third-party frontend libraries, CDN assets or bundled fonts to `web/`. The server must stay loopback-only, keep API keys in environment variables, avoid logging source text or translations, keep Host/Origin checks, and send the existing security headers. Add or update tests under `tests/` when API or UI behaviour changes.

## Local checks

From the repository root:

```bash
python -m unittest discover -v -s cn-en-client-translation/tests
```

Or from this tool folder:

```bash
python -m unittest discover -v -s tests
```

The tests need only Python 3.10+ and its standard library. They check frontmatter, local links, the reference inventory, Markdown table shape, absence of personal paths or secret patterns in skill files, presence of the safety guard, and the local web server's request validation, secret handling, streaming path, static assets and security headers. They start only loopback servers and a mock upstream; no real API key or internet access is needed.

## Pull requests

1. Keep one focused change per pull request.
2. Add or update tests when you add references, scripts or validation rules.
3. Run the local checks and report the command used.
4. Do not commit real client data, credentials, personal paths or downloaded model weights.
5. By contributing, you agree your contributions are licensed under the MIT License (see `LICENSE`).
