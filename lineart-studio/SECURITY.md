# Security and privacy

## Design boundary

Line Art Studio is a **local-only** image utility:

- the browser workbench server binds to `127.0.0.1` only and has no authentication by design; do not expose the port to a network or put it behind a public reverse proxy;
- uploaded images and generated results are kept in a bounded **in-memory** cache and are never written to server disk or sent to a third-party service by this tool;
- `lineartization`, OpenCV, scikit-image and Pillow run locally in the Python process; no network call is made during image processing;
- the page is served with a strict Content-Security-Policy and loads no third-party scripts, fonts or CDN assets;
- POST requests require `application/json`; the server validates the loopback Host header and same-port loopback Origin header;
- request content is not logged. The server only prints startup/version information.

The browser tab you use is trusted with the images you drop into it. If the server is embedded in a machine used by others, restrict local access or stop it when finished. Do not change the server to bind to `0.0.0.0`.

## Image and design data

Product renders, manual illustrations, logos and screenshots can be confidential or subject to third-party rights. The tool processes them only in this machine's memory, but please still:

- use your own images or images you have permission to edit;
- keep proprietary images out of issues, pull requests, screenshots and test fixtures;
- use synthetic or intentionally public images when reporting bugs;
- stop the workbench when finished if the machine is shared.

## Dependencies

The tool installs PyPI packages (`lineartization`, OpenCV, scikit-image, Pillow and their transitive dependencies) into a Python environment. Review and pin dependencies according to your organisation's policy before deploying in a sensitive environment. The lock-free `requirements.txt` deliberately names the main packages only; `pip` resolves transitive packages and wheels for your platform.

## Input limits and robustness

- Maximum upload: 25 MB; maximum input side: 10,000 px; maximum input pixels: 30 million; processing cap after upscaling: 64 million pixels.
- Uploads and outputs expire from the in-memory cache as new items replace the oldest; restarting the server clears them.
- Malformed images, unsupported formats and invalid animation frames are rejected with user-facing errors. Non-image uploads are rejected before decoding with OpenCV.
- Processing runs with a single server-side lock so large skeleton-mode jobs do not multiply memory use. This is a local single-user tool, not a multi-user service.

## Reporting

Please avoid posting exploit details or real product images in a public issue. Use GitHub's private vulnerability reporting for the repository (Security → Report a vulnerability), or open a minimal issue asking for a private channel.
