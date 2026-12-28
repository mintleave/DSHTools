# Offline models

`faster-whisper-small/` is a local copy of **Systran/faster-whisper-small** (CTranslate2, int8), downloaded with `HF_ENDPOINT=https://hf-mirror.com`. It lets `scripts/analyze_voice.py` run offline without querying Hugging Face.

Files: `config.json`, `model.bin` (~461 MB), `tokenizer.json`, `vocabulary.txt`.

Use it with:

```powershell
python scripts\analyze_voice.py --data-dir D:\path\to\project --stt on
```

If this folder is removed, `analyze_voice.py --stt on` will ask faster-whisper to download a `small` model into `models/faster-whisper-cache/` instead (set `HF_ENDPOINT=https://hf-mirror.com` if needed).
