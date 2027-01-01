# Optional: DeepSeek Harness integration

Line Art Studio is a normal local Python tool and browser workbench. Registering it as a DSH skill is optional and adds convenience: an agent can start/open the workbench, or run its CLI against an image path.

## Prepare the runtime

The tool needs its Python dependencies installed in `lineart-studio/.venv` (recommended) or in whichever Python the skill will use. From `lineart-studio/`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS/Linux:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

The virtual environment is intentionally not committed to git and should not be copied between machines or Python installations. Recreate it on each machine.

## Register as a DSH user skill

DSH discovers user skills from `<dshHome>/skills/<kebab-name>/SKILL.md`; the default `dshHome` is `~/.dsh`. This tool's root `SKILL.md` is already the skill body, and the folder name matches the skill name `lineart-studio`.

### Option A — link the whole folder (recommended)

Run inside `lineart-studio/`. Make sure no skill folder with the same name exists at the destination. The link must include `server/`, `scripts/`, `web/` and the `.venv/` you just created.

Windows PowerShell (directory junction):

```powershell
$skills = Join-Path $HOME '.dsh\skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
New-Item -ItemType Junction -Path (Join-Path $skills 'lineart-studio') -Target (Get-Location).Path
```

macOS / Linux (symbolic link):

```bash
mkdir -p "$HOME/.dsh/skills"
ln -s "$(pwd)" "$HOME/.dsh/skills/lineart-studio"
```

A junction or symlink keeps the skill in sync with the repository, including the `.venv` (which is a machine-local directory).

### Option B — copy the files

Copy `SKILL.md`, `scripts/`, `server/`, `web/` and `docs/assets/` into a folder under `<dshHome>/skills/lineart-studio/`, then create the `.venv` there and install `requirements.txt` as described above. Do not copy a `.venv` from another machine. The READMEs, tests, docs and license are for people and contributors.

If your DSH installation sets `DSH_HOME`, use that location instead of `~/.dsh`.

## Verify

Open a new DSH session (or a session whose skill catalog refreshes) and look for `lineart-studio`. Then ask:

> 启动线稿工作台

or:

> 用 lineart-studio 把这张图转成说明书黑白线稿，并导出 PNG 和 SVG：`D:\path\to\image.png`

The agent should:

- check `http://127.0.0.1:8790/api/config` and reuse an existing workbench;
- otherwise start `server/lineart_web_server.py --port 8790` in the background with `.venv` and open the page;
- for a supplied image path, use `scripts/lineart_cli.py` with the chosen preset and verify the generated file before reporting.

## What the skill teaches the agent

- Choose between the interactive browser workbench (drag/preview/tune) and the CLI (direct file output).
- Pick `color_illustration`, `clean_lineart` or `black_scan` based on the input, and use auto-upscaling for small inputs.
- Use trimming/padding, white vs transparent background, SVG outline tracing and multi-size ICO thoughtfully.
- Do not overwrite the user's original image; verify outputs; report warnings.
- Be honest about lineartization's limits on photorealistic gradients, tiny text and low-resolution sources.
- Keep the local-only privacy boundary: loopback server, in-memory images, no logging/upload.

## Notes

- Starting the server from DSH is optional; the CLI works without DSH at all.
- The workbench uses `http://127.0.0.1:8790/` by default; the translation workbench uses 8788 and the voice recorder uses 8787, so they can run side by side.
- See [../SECURITY.md](../SECURITY.md) for the local boundary and image handling details.
