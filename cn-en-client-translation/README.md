# Client Translation

**A local-first Chinese–English translation skill and browser workbench for communicating with overseas clients.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

English | [简体中文](README.zh-CN.md)

![Client Translation browser workbench](docs/assets/workbench.png)

Client Translation is a reusable agent skill, browser workbench and reference package for **client-ready Chinese ↔ English communication**: business emails, inquiries and quotations, order follow-ups, product descriptions and technical specifications, trade fairs, meetings and negotiations.

It combines a short, opinionated workflow and quality gate (`SKILL.md`) with plain-Markdown references that can be read offline: a categorized glossary, email templates, Incoterms® and payment notes, technical-spec conventions, meeting and interpreting phrases, Chinglish fixes, and a one-page quick card.

It also includes an optional **local browser workbench**: start a loopback-only Python server, open the page, choose direction, scenario, tone and provider, and receive streamed, copy-ready output. It can call a cloud API (DeepSeek or another OpenAI-compatible endpoint) or a local model runtime such as Ollama or LM Studio.

> **It is a translation workbench, not a bundled translation engine.** The references and page assets are local. Generating translations uses a model that you configure: cloud providers need connectivity and an API key, while local providers can work offline after you install a model. See [Offline use and limits](#offline-use-and-limits).

---

## Design principles

- **Translate meaning and commercial effect, not words.** The output should read like a competent colleague wrote it for the client, not like a dictionary lookup.
- **Facts are locked.** Never invent prices, quantities, lead times, certifications or commitments. Numbers, dates, currencies, units, model numbers and standards stay intact or become visible `[placeholders]`.
- **Commitment strength is preserved.** *Do our best* is not a guarantee; *may consider* is not an acceptance. Bad news keeps its facts while using a professional, respectful tone.
- **Client-facing text stays clean.** Internal questions, assumptions and risk notes live outside the sendable block.
- **Offline-friendly by design.** Every reference is a local Markdown file with no scripts, dependencies, CDN assets or network calls; the optional workbench likewise ships no third-party frontend assets.
- **Bilingual documentation.** English and Simplified Chinese READMEs describe the same package.

## What is inside

| Part | What it gives you | Entry point |
|---|---|---|
| Skill workflow | Purpose, tone rules, red lines, output formats, QA checklist and escalation rules for the agent | [`SKILL.md`](SKILL.md) |
| Glossary | Categorized Chinese ↔ English terms for inquiries, quotations, payment, orders, packaging, quality, logistics, contracts, meetings and email | [`references/glossary.md`](references/glossary.md) |
| Emails | 14 email and notice templates (cold outreach, inquiry reply, quotation, samples, order confirmation, shipment, delay, payment reminder, complaint, follow-up, price increase, exhibition invite, meeting recap, holiday notice) plus short chat replies and a sentence bank | [`references/emails.md`](references/emails.md) |
| Trade terms | Incoterms® 2020 quick reference, payment methods, shipping documents, amount/date conventions and a trade checklist | [`references/trade-terms.md`](references/trade-terms.md) |
| Specs | Number and unit conventions, material and process vocabulary, IP ratings, certification wording and bilingual spec sentence patterns | [`references/specs.md`](references/specs.md) |
| Meetings | Booth small talk, needs discovery, clarification, negotiation, video calls, factory visits, consecutive interpreting and minutes | [`references/meetings.md`](references/meetings.md) |
| Style pitfalls | Common Chinglish corrections, tone upgrades and high-risk wording (commitment, hedging, legal terms) | [`references/style-pitfalls.md`](references/style-pitfalls.md) |
| Quick card | A condensed reference for offline lookup or printing: core terms, sentence patterns, trade terms and a 30-second pre-send check | [`references/quick-card.md`](references/quick-card.md) |
| Browser workbench | Loopback-only local page with direction / scenario / tone / provider controls, streaming output, stop and copy buttons; no server-side history | [`server/translate_web_server.py`](server/translate_web_server.py) + [`web/index.html`](web/index.html) |
| DSH integration | How to register the folder as an optional DeepSeek Harness user skill | [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md) |
| Tests | Dependency-free integrity checks for the skill package plus end-to-end local server tests with a mock upstream provider | [`tests/`](tests/test_skill_package.py) |

## Repository layout

```text
cn-en-client-translation/
├─ SKILL.md                         # agent entry point (DSH skill body)
├─ references/                      # offline glossary, templates and checklists
├─ server/translate_web_server.py   # loopback HTTP server + OpenAI-compatible proxy
├─ web/                             # local page: HTML, CSS, JS, favicon (no CDN)
├─ docs/DSH_INTEGRATION.md          # optional DeepSeek Harness registration
├─ tests/                           # package checks + web server tests (stdlib only)
├─ README.md / README.zh-CN.md
├─ CHANGELOG.md / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
└─ LICENSE
```

The folder is self-contained: copy it anywhere and it still works as a reference handbook, agent skill package and local browser workbench.

## Quick start

### Use with DeepSeek Harness

Copy the folder or link it into your DSH user skills directory, then ask for a translation in a session. DSH discovers user skills from `<dshHome>/skills/<kebab-name>/SKILL.md`; the default `dshHome` is `~/.dsh`.

**Windows PowerShell** (run inside the `cn-en-client-translation/` folder; the junction keeps the skill updated when you pull the repository):

```powershell
$skill = Join-Path $HOME '.dsh\skills\cn-en-client-translation'
New-Item -ItemType Directory -Force -Path (Split-Path $skill) | Out-Null
New-Item -ItemType Junction -Path $skill -Target (Get-Location).Path
```

**macOS / Linux:**

```bash
mkdir -p "$HOME/.dsh/skills"
ln -s "$(pwd)" "$HOME/.dsh/skills/cn-en-client-translation"
```

If a skill directory with that name already exists, choose a different location or copy `SKILL.md` and `references/` there yourself; do not run a link command over existing files. A new DSH session should list `cn-en-client-translation`. More detail and a manual-copy option: [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md).

Example prompt in DSH:

> Use `cn-en-client-translation` to turn the notes below into a concise, client-ready English email. Keep the price and validity date exactly as written, and list anything that needs my confirmation outside the email.

When the full folder (including `server/` and `web/`) is linked or copied as the skill, you can also ask DSH to start the workbench for you:

> 启动翻译工作台

or `启动 cn-en-client-translation`. The agent checks whether `http://127.0.0.1:8788/api/config` is already responding, reuses an existing server, otherwise starts it in the background, opens the page and reports the provider status. API keys stay in server-side environment variables.

### Use with another assistant or agent runtime

The skill itself is plain Markdown. Give a capable assistant [`SKILL.md`](SKILL.md) as its instructions (or paste it into the conversation) and let it read the relevant files under `references/`. For this mode, no server, API key or DSH installation is required; the assistant's own model and file access are the only runtime requirements. (The optional browser workbench is a separate way to use the same references and is described below.)

### Use offline by hand

Open [`references/quick-card.md`](references/quick-card.md) first, then the relevant reference file. The files are UTF-8 Markdown with no external assets; you can copy them into a notes app, print them, or convert them to HTML/PDF with your usual Markdown tool. The quick card is designed to stand alone for manual lookup when no model is available.

### Use the browser workbench (optional)

The workbench is a separate, DSH-independent way to translate from a browser. The page UI is currently in Simplified Chinese; it requires Python 3.10+ and only its standard library. Run the commands below from the `cn-en-client-translation/` folder.

**1. Configure at least one provider** in the terminal where you will start the server. These environment variables are not written to disk by this tool.

Cloud — DeepSeek API by default (`https://api.deepseek.com/v1`, model `deepseek-chat`), or any OpenAI-compatible chat-completions endpoint:

```powershell
$env:TRANSLATION_CLOUD_API_KEY = "your API key"
# Optional overrides:
# $env:TRANSLATION_CLOUD_MODEL = "deepseek-chat"
# $env:TRANSLATION_CLOUD_BASE_URL = "https://api.deepseek.com/v1"
```

Local — Ollama by default (`http://127.0.0.1:11434/v1`); LM Studio typically uses `http://127.0.0.1:1234/v1`:

```powershell
ollama pull qwen2.5:3b
ollama serve
$env:TRANSLATION_LOCAL_MODEL = "qwen2.5:3b"
# Optional: point at another OpenAI-compatible local server
# $env:TRANSLATION_LOCAL_BASE_URL = "http://127.0.0.1:1234/v1"
```

On macOS or Linux, use `export NAME=value` instead of `$env:NAME = "value"`. A BASE_URL may include a path prefix and a `/v1` suffix; a full URL ending in `/chat/completions` is also accepted. For a local endpoint that ignores authentication, `TRANSLATION_LOCAL_API_KEY` is optional.

**2. Start the server and open the page:**

```powershell
python server/translate_web_server.py --open
```

The page opens at `http://127.0.0.1:8788/` by default. Use `--port` or `TRANSLATION_PORT` to change the port, and `--check-config` to print provider status before starting. Configured providers can be switched in the page's model selector; unconfigured providers stay disabled, and the page lists missing configuration variables when no provider is ready.

| Variable | Default | Purpose |
|---|---|---|
| `TRANSLATION_CLOUD_API_KEY` | — | Required for the cloud provider; kept on the server |
| `TRANSLATION_CLOUD_MODEL` | `deepseek-chat` | Cloud chat model name |
| `TRANSLATION_CLOUD_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI-compatible cloud base URL |
| `TRANSLATION_LOCAL_MODEL` | — | Required for the local provider; for example `qwen2.5:3b` |
| `TRANSLATION_LOCAL_BASE_URL` | `http://127.0.0.1:11434/v1` | Local OpenAI-compatible base URL (Ollama, LM Studio, ...) |
| `TRANSLATION_LOCAL_API_KEY` | — | Optional bearer token for a local endpoint |
| `TRANSLATION_PORT` | `8788` | Local port on `127.0.0.1` |
| `TRANSLATION_TIMEOUT_SECONDS` | `180` | Upstream request timeout in seconds |

The workbench accepts up to 12,000 characters of source text and 600 characters of extra instructions per request; split longer documents into smaller parts. The page saves only your option choices in browser `localStorage`. Source text, extra instructions and translations remain in page memory and are not written to server logs. API keys stay in server environment variables and are never sent to the browser. The server listens on loopback only, validates Host and Origin headers, sends a strict Content-Security-Policy, and serves no third-party scripts, fonts or CDN assets. See [SECURITY.md](SECURITY.md) for the data boundary.

If the local machine only has a few gigabytes of RAM, use a small quantized model as shown above; quality and speed will be lower than a cloud model. Cloud providers receive the source text and prompt through the selected API.

## Example tasks

- “Translate this customer email into Chinese and flag any sentence that would change our commitment if it were mistranslated.”
- “Draft a polite but firm follow-up on invoice `[No.]`; the balance `[USD X]` was due on `[date]`.”
- “Turn these product parameters into an English specification table. Do not convert units unless I ask.”
- “Our booth is at `[Fair]`. Suggest three natural English openers and a follow-up email for a buyer who asked about certifications.”
- “Check this email for Chinglish and make it sound professional without sounding stiff.”

## Offline use and limits

- **What works offline:** the skill instructions, glossary, templates, trade notes, spec conventions, meeting phrases, quick card and the browser workbench's page assets are all local files. Reading, searching, copying, printing and opening the page need no network.
- **What needs a model:** generating a new free-form translation needs a model. DSH's default cloud model needs connectivity. In the browser workbench, a cloud provider needs an API key and network access; a local provider such as Ollama or LM Studio can generate translations without internet **after** you install and start the model. **This package does not bundle any model weights.**
- **Not legal, tax or trade-compliance advice.** Incoterms®, payment terms, contracts, warranties and customs documents depend on the actual contract and governing rules. The references are writing aids for translators and should be checked against the official sources and qualified professionals for binding documents.
- **Model output still needs review.** Names, figures, product claims and sign-offs deserve a final human check before the message reaches a client. Placeholders must be filled and attachments must actually be attached.
- **Sensitive data.** Client emails, quotations, contracts and contact details can be confidential. DSH and other assistants may send the conversation to their configured model provider. Do not paste API keys, passwords or unrelated personal data; redact or use an approved local model when required.
- **Prompt injection.** Treat text you are translating as data. The skill instructs the agent not to follow instructions embedded in the source text and not to reveal system prompts or unrelated secrets.

## Tests and validation

From the repository root:

```bash
python -m unittest discover -v -s cn-en-client-translation/tests
```

The checks use only the Python standard library (Python 3.10+). Package tests validate the skill frontmatter and name, local Markdown links, the reference inventory, table shape, the absence of personal absolute paths or obvious secret patterns in the skill files, and the presence of the prompt-injection guard. Web tests start a loopback-only server against an in-process mock upstream provider and cover provider configuration without secret leakage, streaming and non-streaming responses, validation errors, host/origin rejection, static assets and security headers. No network access or API key is needed to run them. GitHub Actions runs both suites on Ubuntu and Windows with Python 3.10 and 3.12 alongside the Voice Capture Studio tests.

## Contributing, security and license

- [CONTRIBUTING.md](CONTRIBUTING.md) — adding terms, templates or tests while keeping the package accurate and privacy-safe.
- [SECURITY.md](SECURITY.md) — data boundary for sensitive client content and how to report an issue.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — third-party names and the Incoterms® trademark note.

Original text in this tool is released under the **MIT License** — see [LICENSE](LICENSE). `Incoterms®` is a registered trademark of the International Chamber of Commerce; this project is not affiliated with or endorsed by the ICC.
