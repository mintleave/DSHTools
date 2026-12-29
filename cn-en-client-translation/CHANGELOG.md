# Changelog

## 1.1.0 — 2026-12-29

### Added
- Optional local browser workbench: `server/translate_web_server.py` (Python standard library only) and `web/` page with Chinese UI, direction / scenario / tone / provider controls, additional instructions, streaming output, stop and copy.
- Cloud and local provider switching through environment variables. Defaults: DeepSeek OpenAI-compatible endpoint (`deepseek-chat`) and Ollama (`qwen2.5:3b` example); LM Studio and other OpenAI-compatible endpoints are supported through BASE_URL.
- Loopback-only binding, Host/Origin validation, CSP and security headers, JSON-only POST requests, per-request limits, and server-side API key handling. `/api/config` exposes provider status without keys or upstream URLs.
- Permission/security documentation, tests with an in-process mock upstream provider, and no third-party frontend assets.
- On-demand DSH launch instructions in `SKILL.md`: asking DSH to “启动翻译工作台” / “启动 cn-en-client-translation” checks for an existing server, starts it in the background if needed, opens the page, and reports provider status without exposing API keys.

### Changed
- READMEs now describe when to use the DSH skill, the browser workbench, another assistant, or the offline quick card, and state the offline boundary for each mode.

## 1.0.0 — 2026-12-29

First public release as part of DSHTools.

### Added
- DeepSeek Harness skill (`SKILL.md`) for client-ready Chinese ↔ English business translation, covering emails, inquiries and quotations, order follow-ups, product and technical specifications, trade fairs, meetings and negotiations.
- Explicit safeguards for facts, numbers, commitment strength, placeholders, client-facing vs internal text, sensitive content and prompt-injection attempts.
- Offline reference library: categorized glossary, 14 email/notice templates plus chat replies, Incoterms® 2020 and payment/document notes, technical-spec and unit conventions, meeting/interpreting language, Chinglish corrections and a one-page quick card.
- Bilingual READMEs, optional DSH integration guide, security/privacy notes, third-party notices, contribution guide and license.
- Standard-library integrity tests for frontmatter, local links, reference inventory, table shape, privacy/secret hygiene and the prompt-injection guard.
