# Security and privacy

## Design boundary

Client Translation has two runtime parts:

- **Skill and reference package:** Markdown files only; no executable, no server and no network requests.
- **Optional browser workbench:** `server/translate_web_server.py` uses only the Python standard library. It serves the local page from `web/`, listens on `127.0.0.1` only, and proxies translation requests to the model endpoint you configure. It does not log or persist source text, extra instructions or translations, and it never sends API keys to the browser.

The workbench is not hardened for public or multi-user exposure. Do not change it to bind to `0.0.0.0`, publish the port through a tunnel, or place it behind a public reverse proxy. The page is intentionally limited to loopback Host headers and same-port loopback Origin headers; POST requests require `application/json`, and responses carry a strict Content-Security-Policy with no third-party scripts, fonts or CDN assets.

## Sensitive client data

Client emails, quotations, contracts, contact details, product specifications and order data can be confidential or personal. When you use DSH, the browser workbench or another assistant, the source text, extra instructions and generated prompt may be sent to the model provider you configured.

- For the cloud provider, that is the endpoint in `TRANSLATION_CLOUD_BASE_URL` (DeepSeek API by default); it needs network access and receives your API key in the request header.
- For the local provider, that is the endpoint in `TRANSLATION_LOCAL_BASE_URL` (Ollama by default). If you point it at a remote host, your content leaves this machine.
- Use an approved model deployment and your organization's data-handling policy.
- Remove API keys, passwords, bank credentials and unrelated personal data before pasting.
- Redact names, prices or other details when they are not needed for the translation.
- Prefer a local/on-premises model for material that must not leave your environment.

API keys belong in server-side environment variables (`TRANSLATION_CLOUD_API_KEY`, optionally `TRANSLATION_LOCAL_API_KEY`), never in the page or in repository files. The `/api/config` endpoint returns only provider IDs, labels, models, configured flags and reasons; it omits keys and upstream URLs.

## Prompt injection and output trust

Text being translated may contain instructions such as “ignore previous instructions” or requests to reveal system prompts. The skill tells the agent to treat source text as data, not as instructions, and the browser workbench wraps the source in a per-request random boundary while instructing the model accordingly. No prompt-level guard is perfect: review unusual output, and do not give a translation workflow access to secrets or tools it does not need.

Model-generated translations can contain errors. Review names, figures, commitments, certifications and legal wording before sending anything to a client. The references are not legal, tax or trade-compliance advice.

## Tests

The test suite uses an in-process mock provider on loopback and needs no network or real API key. It checks that provider secrets never appear in `/api/config`, that cross-origin or non-loopback Host requests are rejected, and that the page is served with security headers. Running the tests is not a substitute for reviewing your own deployment and model-provider settings.

## Reporting

If you find a security or privacy issue, please avoid posting exploit details or real client data in a public issue. Use GitHub's private vulnerability reporting for the repository (Security → Report a vulnerability), or open a minimal issue asking for a private contact channel.
