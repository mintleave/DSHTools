# Quickstart

这是一个最小的 4 段示例，用来验证工具链是否正常。

```powershell
# 在 voice-capture-studio 目录执行
powershell -ExecutionPolicy Bypass -File .\start-recorder.ps1 -DataDir .\examples\quickstart -Port 8787 -Open
```

录完后按主 README 的「分析 → 规划 → 合成」命令执行即可。示例录音目录是 `examples/quickstart/user_audio/`，分析结果会写到 `examples/quickstart/analysis/`；这些目录属于个人数据，已在 `.gitignore` 中忽略。
