# Changelog

## 1.2.0 — 2027-01-01

### Added
- **Numbered callout annotations** in the browser workbench: click a target point, click a badge position, enter a label. Each callout renders a black circle with a white bold number, bold label text on the right, a thin leader line and a target dot.
- Drag a badge or label to move the whole label block, drag the target dot independently, edit labels in the list, delete individual callouts, clear all, and rescale every callout with the annotation font-size slider. Up to 60 callouts, 80 characters per label, 10-300 px font.
- `POST /api/export` composites the current result with annotations and exports annotated **PNG**, **SVG** or multi-size **ICO**. `GET /api/results/...` remains unchanged for previews and backwards compatibility.
- Core annotation API: `normalize_annotations`, `default_annotation_font_size`, plus optional `annotations` / `font_size` arguments on `render_png`, `render_svg` and `render_ico`. Existing calls behave exactly as before.
- SVG labels and badge numbers are real `<text>` elements (XML-escaped); line art remains contour paths. PNG/ICO callouts are rasterized with Pillow using a local system font; set `LINEART_ANNOTATION_FONT` to override font discovery.
- Annotation limits and default font ratio are exposed in `GET /api/config` under `annotations`.

### Changed
- Workbench download buttons now post the current annotations and background to `/api/export` and download the returned file; they remain disabled while extraction options are dirty until the user regenerates.
- Regenerating a line art result clears annotations because canvas geometry changes; toggling white/transparent background keeps them.

## 1.1.0 — 2027-01-01

### Added
- Fourth preset **Color render / hard-surface** (`color_render`) with **edge assist** enabled by default. Canny edges on the upscaled luminance add thin contours only where no lineartization ink is already close, recovering low-contrast boundaries such as side buttons and seams on gradient product renders.
- `edge_assist` option in the core/HTTP API and UI (边缘增强 / Edge assist), and `--edge-assist` / `--no-edge-assist` CLI flags. Existing presets keep edge assist off by default.

### Fixed
- Colored mouse top-view render with low-contrast side buttons: the base color preset missed both side buttons; the new color-render preset restores closed outlines around them. Edge assist may add a few fine double lines or shadow-edge fragments, so the preview should still be checked.

## 1.0.0 — 2027-01-01

First public release as part of DSHTools.

### Added
- Local browser workbench for turning color illustrations into print-ready black-and-white line art, built on `lineartization 1.7.0`.
- Three extraction presets: color illustration/manual base, clean line art/poster, and black-scan/handwriting; automatic upscaling before extraction (target 1200 px long edge, max 4×); optional whitespace trimming with configurable padding.
- Live SVG export (OpenCV contour tracing into filled vector paths) and multi-size Windows icon export (Pillow; 16, 24, 32, 48, 64, 128, 256 px), plus full-resolution PNG export with optional transparent background.
- Drag-and-drop upload, original/line-art side-by-side preview, parameter regeneration, warning/error reporting and in-memory only handling.
- Command-line interface (`scripts/lineart_cli.py`) for batch / agent use with PNG, SVG and ICO output.
- Optional DeepSeek Harness skill (`SKILL.md`) with on-demand browser workbench launch and CLI workflow guidance.
- Bilingual READMEs, security notes, contribution guidance, third-party notices and standard-library tests for the core, server and package.
