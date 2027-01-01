# Line Art Studio

**Turn color illustrations into print-ready black-and-white line art for manuals — locally, in your browser.**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

English | [简体中文](README.zh-CN.md)

![Line Art Studio browser workbench](docs/assets/workbench.png)

Line Art Studio is a local-first line-art workbench built on [`lineartization`](https://pypi.org/project/lineartization/) 1.7.0. Drop a colored illustration into the browser page, get an immediate black-and-white preview, tune the extraction presets, add manual-style numbered callouts if needed, then download **PNG**, **SVG** or a multi-size **ICO** icon. Everything runs on your machine: no cloud service, no model weights and no uploaded files written to disk.

It is designed for **manual-style artwork**: colored illustrations, colored line drawings, manual base diagrams and black-ink scans. It is *not* a magic photo-to-clean-vector converter; see [Limitations](#limitations-and-what-to-expect).

---

## Highlights

- **Built on `lineartization` 1.7.0** — pure Python + OpenCV + scikit-image, MIT licensed, offline, no deep-learning model download.
- **Four tuned presets** — color illustration/manual base, color render/hard-surface with edge assist, clean line art/poster, and black scan/handwriting.
- **Automatic upscaling before extraction** — small inputs are scaled toward a 1200 px long edge (up to 4×), because `lineartization` recovers thin strokes and labels better at higher resolution. You can also pick 1×–4× explicitly.
- **Drag-and-drop browser workbench** — original and line-art previews side by side, regeneration on demand, clear status/warning messages, no third-party frontend libraries or CDN assets.
- **Numbered callout annotations** — add black circular badges with white numbers, bold labels, thin leader lines and target dots; drag the badge/label or target independently, edit text, delete, clear and rescale. Annotations are composited into PNG/SVG/ICO exports.
- **Three useful exports** — full-resolution PNG (with optional transparent background), SVG (vector-traced filled outlines), and a multi-size ICO icon (16/24/32/48/64/128/256 px, auto square-centred). With annotations, PNG/ICO contain the rasterized callouts and SVG keeps badge numbers and labels as real text objects.
- **Offline after install** — no network requests during processing; uploaded images and results are kept only in a bounded in-memory cache.
- **CLI + DSH skill** — the same core engine powers a command-line tool and an optional DeepSeek Harness skill that can launch/download the workbench on request.

## Presets

| Preset | Methods | Best for | Default setting |
|---|---|---|---|
| **Color illustration / manual base** (`color_illustration`) | `minimum`, true-black gate **off** | Colored illustrations, flat-filled manuals, colored line drawings with readable labels | Auto upscale, trim on, padding 24 px |
| **Color render / hard-surface** (`color_render`) | `minimum`, true-black gate **off**, plus Canny edge assist | Product renders with soft gradients, shading and low-contrast seams/buttons | Auto upscale, **edge assist on**, trim on, padding 24 px |
| **Clean line art / poster** (`clean_lineart`) | `skeleton` | High-resolution images that already have clean, well-separated lines | Line width 2 px, color smoothing on, auto upscale |
| **Black scan / handwriting** (`black_scan`) | `minimum`, true-black gate **on** | Black-ink line work, scans, worksheets, photographed drawings | Denoise strong, minimum radius 2 px, auto upscale |

All presets can be refined in the UI: explicit upscale 1×–4×, minimum filter radius 1–3, true-black toggle, denoise level, skeleton line width 1–8, color smoothing toggle, **edge assist**, whitespace trimming and padding.

> Try **Color illustration** first for a colored manual base image. For a product render with soft gradients, choose **Color render** so Canny edge assist can add low-contrast contours that `lineartization` misses. If strokes break up on a clean line drawing, try **Clean line art** or raise the upscaling. For a mostly black-and-white scan, try **Black scan**.

Edge assist runs Canny on the upscaled luminance and adds only edge segments that are at least a few pixels away from the existing lineartization strokes. In local testing with a 300×400 colored mouse render, the base color preset missed the two low-contrast side buttons; **Color render** restored closed outlines around both buttons. It may add a few fine double lines or subtle shadow edges, so inspect the preview and toggle **边缘增强 / Edge assist** if needed.

## Requirements

- Python 3.10+ (locally verified on Python 3.14 with `lineartization` 1.7.0, OpenCV 5.1, scikit-image 0.26 and Pillow 13).
- The dependencies in [`requirements.txt`](requirements.txt): `lineartization==1.7.0` and `pillow>=10.0` (which bring NumPy, OpenCV and scikit-image). The first install downloads roughly 150–200 MB of wheels.
- No browser extension, model download, GPU or network access is needed at runtime.

## Quick start (browser workbench)

Run from the `lineart-studio/` directory.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server\lineart_web_server.py --open
```

**macOS / Linux:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server/lineart_web_server.py --open
```

The page opens at **http://127.0.0.1:8790/** by default. Use `--port` or the `LINEART_PORT` environment variable to change it. The server binds to loopback only. Press `Ctrl+C` to stop it.

### Using the page

1. **Drop** a PNG, JPG/JPEG, WebP or BMP image (max 25 MB) onto the left panel, or click to choose a file. A preview is generated automatically with the selected preset.
2. **Tune the preset/options** if needed, then click **生成线稿 / Generate line art**. When options are changed after a result exists, the download buttons are disabled until you regenerate.
3. **Add callouts if needed**: in the “编号标注” panel click **＋ 添加标注 / Add annotation**, click the target point on the line art, click where the numbered badge should sit, then enter the label text.
4. **Adjust callouts**: drag a badge or its label to move the whole label block, or drag the small target dot to move only the leader endpoint. Edit or delete rows in the list, clear all, and use the **标注字号 / annotation font size** slider to rescale all callouts.
5. **Choose export background**: 白底 (white) or 透明 (transparent, shown on a checkerboard preview).
6. **Download** 下载 PNG / 下载 SVG / 下载 ICO.

| Export | Details |
|---|---|
| **PNG** | Full processed resolution, pure black lines on white or transparent background. Trimmed to the ink bounding box + padding when trimming is on. Callouts are rasterized into the image. |
| **SVG** | Vector paths traced from the dark regions of the line art (filled outlines with holes, `fill-rule="evenodd"`), optional white background. Scales cleanly in layout software; the line art itself is outline tracing, not editable centreline strokes or text. Added badge numbers and labels are real `<text>` objects. |
| **ICO** | Square, centred, multi-size Windows icon (16, 24, 32, 48, 64, 128, 256 px). White or transparent background. Useful as an application icon derived from the line art; current callouts are included. |

The original image and its result live only in the server process's in-memory cache (6 images / 12 results, oldest evicted). Nothing is saved to disk and no request content is logged. Large skeleton-mode jobs are serialized by a server lock; a typical small image takes a fraction of a second to a few seconds.

### How numbered callouts work

- Each callout has a **target dot**, a **numbered badge**, a **label** and a **leader line**. The default style follows common manual diagrams: a black circle with a white bold number, bold black text on the circle’s right, and a thin line from the outside of the badge/label box to the target.
- Click **＋ 添加标注 / Add annotation**, then choose the target point on the line art, the badge position, and finally the label text. Drag the badge, number or label to move that label block; drag the target dot to move only the leader endpoint. Press `Esc` to cancel a placement in progress.
- Each row in the list shows the current number, an editable text field and a delete button; numbers are renumbered automatically. Limits: 60 callouts, 80 characters per label and a font size of 10–300 px.
- Annotations belong to the current result and do **not** require re-extracting the line art; download buttons stay enabled while editing them. Changing extraction presets/options and regenerating creates a new canvas and **clears existing callouts** (the UI warns first). Switching white/transparent export background keeps callouts.
- PNG and ICO text is drawn at export time with a local system font: Windows prefers Microsoft YaHei Bold, and macOS/Linux try Noto Sans CJK, PingFang, DejaVu and others. Set `LINEART_ANNOTATION_FONT` to a font file to override this. Without any CJK font, Latin text still renders but Chinese may become missing-glyph boxes. SVG labels use a font-family list and may be substituted on another machine, which can shift label widths slightly.

## Command line

The CLI is handy for batch work and for agents that already have an image path.

```powershell
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.png --preset color_illustration
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.svg --preset clean_lineart
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.ico --preset color_illustration --transparent
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png result.png --preset black_scan --upscale 2 --json
```

Common flags: `--preset color_illustration|color_render|clean_lineart|black_scan`, `--upscale auto|1|2|3|4`, `--transparent`, `--trim` / `--no-trim`, `--padding 0-160`, `--line-width 1-8`, `--min-kernel 1-3`, `--true-black` / `--no-true-black`, `--denoise strong|normal|light|none`, `--color-smoothing` / `--no-color-smoothing`, `--edge-assist` / `--no-edge-assist`, `--simplify` (SVG contour simplification), `--json`. The output format follows the output extension (`.png`, `.svg`, `.ico`) or `--format`.

Numbered callouts are placed interactively on the preview and are currently available only in the browser workbench; the CLI exports the line art itself.

## Optional: DeepSeek Harness skill

The folder is also a DSH skill. Register the **whole folder** (so `server/`, `web/`, `scripts/` and `.venv/` are available), then ask for example:

- “启动线稿工作台” / “启动 lineart-studio”
- “把这张彩图转成说明书黑白线稿，导出 PNG 和 SVG：`D:\path\to\image.png`”
- “用 lineart-studio 处理这张图，先看看彩色插画预设的效果”

The skill checks an existing workbench at `http://127.0.0.1:8790/api/config`, starts it in the background if needed, or uses the CLI for a direct image path. To register it, see [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md). On Windows PowerShell (from the repository root, for example):

```powershell
$skills = Join-Path $HOME '.dsh\skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
New-Item -ItemType Junction -Path (Join-Path $skills 'lineart-studio') -Target (Resolve-Path '.\lineart-studio').Path
```

## Limitations and what to expect

`lineartization` is a geometry/morphology pipeline, not a semantic redrawer. In local tests on manual-style images:

- **Colored line-art/manual base images** can come out very close to hand-cleaned line art, including labels, when the input has clean strokes.
- **Photorealistic 3D renders with color gradients** (for example a colored product top view with soft shading) may lose parts of the silhouette, produce rough double edges or distort small labels. Raising the input resolution/upscale helps thin strokes and label legibility, but cannot invent missing detail. For production manuals, expect to use the preview to judge, then clean up, redraw or re-add labels in Word / Illustrator / Inkscape.
- **Edge assist has limits too.** `color_render` recovers low-contrast boundaries such as side buttons and seams on soft-shaded renders, but it can introduce thin double lines or shadow-edge fragments. Check the preview; if main strokes are already complete, keep edge assist off.
- **Tiny text or very low-resolution input** can be unrecoverable. Use a higher-resolution source or larger labels when possible.
- **SVG** is a contour trace of the binary line art: all detail becomes filled vector paths, colours are not preserved, and text already present in the line art is not editable text. It is well suited to scaling in layout software, not to editing individual strokes like a hand-drawn vector illustration. Only callout text added in the workbench is exported as `<text>`.
- **ICO** is generated from the current line-art image on a square canvas. Very detailed or wide manual drawings make cluttered icons; consider cropping or simplifying first for icon use.
- **Numbered callouts** are a manual overlay layer and do not change the underlying line art; they do not recognise button names or choose target points automatically. Text and leader geometry are computed from the chosen font size, so very long labels or badges near the edge can extend beyond the canvas. Inspect the preview and drag them into place before export.
- The browser page is in Simplified Chinese; the core/CLI and this English README are usable independently.

Always inspect the preview at full resolution before putting it in a manual. For sensitive or unpublished product images, keep using the local workbench and do not attach them to public issues.

## Tests and validation

From `lineart-studio/` (after installing requirements):

```bash
python -m unittest discover -v -s tests
```

From the repository root:

```bash
python -m pip install -r lineart-studio/requirements.txt
python -m unittest discover -v -s lineart-studio/tests
```

The suite uses only generated synthetic images (no real product photos) and covers core presets/upscaling/trimming, PNG/SVG/ICO output, callout validation and compositing, annotated export endpoints, upload validation, the full upload → process → download HTTP flow, wrong Origin/Host rejection and static page headers. GitHub Actions runs it on Ubuntu and Windows; on Ubuntu the workflow installs the OpenCV runtime libraries.

## Contributing, security and license

- [CONTRIBUTING.md](CONTRIBUTING.md) — adding presets/tests and privacy rules.
- [SECURITY.md](SECURITY.md) — local-only boundary, in-memory image handling and reporting.
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — dependency licenses (lineartization, OpenCV, scikit-image, Pillow, ...).

Original code in this tool is released under the **MIT License** — see [LICENSE](LICENSE).
