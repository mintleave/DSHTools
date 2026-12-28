# Optional: DeepSeek Harness integration

Voice Capture Studio is a normal command-line toolkit. Nothing here is required to use it.

## Register as a DSH user skill

DeepSeek Harness discovers user skills from `<dshHome>/skills/<kebab-name>/SKILL.md`. This repository's root `SKILL.md` is already written as that skill body.

On Windows PowerShell, from the `voice-capture-studio/` directory:

```powershell
$skillsDir = Join-Path $HOME '.dsh\skills'
New-Item -ItemType Directory -Force -Path $skillsDir | Out-Null
New-Item -ItemType Junction -Path (Join-Path $skillsDir 'voice-capture-studio') -Target (Get-Location).Path
```

On macOS/Linux:

```bash
mkdir -p "$HOME/.dsh/skills"
ln -s "$(pwd)" "$HOME/.dsh/skills/voice-capture-studio"
```

A directory junction/symlink keeps the skill updated with this repository. If symlinks are undesirable, copy `SKILL.md` into `~/.dsh/skills/voice-capture-studio/SKILL.md` instead.

After registration, a new DSH session should list `voice-capture-studio` in its available skills. Example prompt:

> Use `voice-capture-studio` to build a per-segment recorder for this script, let me record my own voice, then analyse durations and compare the transcript against the script.

## Python environment in DSH Desktop

In DSH Desktop on Windows, the bundled runtime Python is typically:

```text
%USERPROFILE%\.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe
```

Use a Python where `requirements.txt` is installed for the analysis commands. The recorder server itself can run with any Python 3.10+ standard library.

## What the skill teaches the agent

- Never substitute synthetic voice when the user asked for their own.
- Start the local per-segment recorder; wait for the user to record.
- Diagnose silent recordings by checking microphone mute state and Stereo Mix.
- Analyze durations/levels and review both Whisper transcript passes before deciding whether the script was changed.
- Build subtitles from `script_user.json` (actual speech), not blindly from the original script.
- Re-time the screen capture with `plan_timeline.py` and synchronize audio/subtitles with `build_narration.py`.
