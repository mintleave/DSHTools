# Voice Capture Studio

**本地配音采集 · 语音分析 · 转写核对 · 字幕 / 音轨合成**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/) [![Tests](https://img.shields.io/badge/tests-unittest-2ea44f.svg)](.github/workflows/tests.yml)

[English](README.md) | 简体中文

![Voice Capture Studio recorder](docs/assets/recorder-quickstart.png)

这套工具来自一次完整的真人配音实践：用户按段朗读 → 浏览器逐段采集 → 去静音 / 测音量 → 转写核对是否按稿 → 按用户实际语速重排时间线 → 生成旁白音轨与 ASS/SRT 字幕 → 最终合成视频。现在把可复用的部分整理为独立的开源工具包，不再依赖具体项目。

> 用户想要“自己的声音”时，本工具只采集与整理真实录音，不合成、不克隆、不替换。

---

## 1. 功能总览

| 模块 | 做什么 | 入口 |
|---|---|---|
| 逐段配音录制 | 本机网页提词器：麦克风选择、实时电平条、3-2-1 倒计时、静音保护、逐段保存/重录、进度保存、上传统计 | `server/record_voice_server.py` + `server/recorder.html` |
| 录音诊断 | 检查 Windows 输入设备静音/音量；识别「立体声混音」误选；必要时解除麦克风阵列静音 | `scripts/mic_diagnose.py` |
| 语音分析 | 批量解码/去首尾静音；统计每段时长、RMS、峰值、削波；对比原配时长；输出报告和 `analysis/manifest.json` | `scripts/analyze_voice.py` |
| 转写核对 | 用本地 faster-whisper 做两遍转写：① 原稿提示转写 ② 仅词汇提示转写；帮助发现用户实际删改 | `scripts/analyze_voice.py --stt on` |
| 时间线规划 | 根据实际录音时长，自动生成场景/分段开始结束时间与缓冲，写 `timings.json` | `scripts/plan_timeline.py` |
| 旁白 + 字幕合成 | 按实际录音拼接音轨，逐段响度归一，生成 ASS/SRT 字幕（中文标点折行，可跳过片头/片尾） | `scripts/build_narration.py` |
| 视频合成参考 | 用 ffmpeg 把录屏、旁白和 ASS 烧录为 MP4 的命令模板 | 见第 7 节 |

**设计原则**

- 用户想要“自己的声音”时，**不合成、不克隆、不替换**，只采集和整理真实录音。
- 采集、转写、模型全部在本机完成；录制服务只监听 `127.0.0.1`，录音不离开本机。
- 每段录音独立保存。读错只需重录该段，不影响其他段。
- 分析结果保留原始时长与 trim 后时长，后续可按实际语速重新规划画面。
- 文档与工具放在一起；新会话先读 `README.md` 和 `SKILL.md` 即可复用。

---

## 2. 目录结构

```text
voice-capture-studio/
├─ README.md / README.zh-CN.md   ← 英文 / 中文功能介绍与操作手册
├─ LICENSE / THIRD_PARTY_NOTICES.md
├─ CONTRIBUTING.md / SECURITY.md / CHANGELOG.md
├─ SKILL.md                     ← 可选 DSH 用户技能正文
├─ requirements.txt             ← 可选分析依赖（recorder 本身只用标准库）
├─ start-recorder.ps1           ← Windows 一键启动录制服务
├─ server\
│  ├─ record_voice_server.py    ← 标准库 HTTP 服务：静态页面/元数据/上传/状态
│  └─ recorder.html             ← 逐段提词录音界面
├─ scripts\
│  ├─ ffmpeg_utils.py           ← ffmpeg 查找与 WSL 回退
│  ├─ mic_diagnose.py           ← Windows 输入设备静音诊断
│  ├─ analyze_voice.py          ← 解码、trim、测量、转写对照、报告
│  ├─ plan_timeline.py          ← 由实际时长生成 timings.json
│  ├─ build_narration.py        ← 生成 narration.wav + ASS + SRT + narration.txt
│  └─ download_model.py         ← 获取可选的离线 Whisper small 模型
├─ models\README.md             ← 模型不随仓库提交；附下载方式
├─ docs\                       ← DSH 集成说明与截图
├─ tests\                      ← 可运行单元测试 + smoke test 记录
└─ examples\quickstart\        ← 4 段最小示例（script.json + manifest.json）
```

工具本身不保存某一项目的录音；每次使用时把项目数据放在调用方指定的目录（下称 `<project>`）。

一个使用中的项目目录约定：

```text
<project>\
├─ script.json           # 原始提词稿（scenes / segments）
├─ script_user.json      # 可选：按用户实际讲述修订后的文本（字幕以它为准）
├─ manifest.json         # 可选：页面标题、说明、STT 专有词汇等
├─ audio\durations.json  # 可选：参考配音时长（用于对比）
├─ user_audio\           # 录制页面自动写入的逐段录音
├─ analysis\             # analyze_voice.py 的输出
│  ├─ wav\               # 22050Hz mono 全段
│  ├─ trimmed\           # 去首尾静音后的片段
│  ├─ wav16k\            # 16000Hz mono（供 Whisper 使用，仅在启用 STT 时生成）
│  ├─ manifest.json      # 每段时长/trim/电平/参考差值
│  ├─ report.md
│  ├─ transcripts.json
│  └─ transcript_comparison.md
├─ timings.json          # plan_timeline.py 输出的计划时间线
├─ timeline.json         # 可选：真实录屏时间线（场景 start/end）
├─ narration.wav
├─ subtitles.ass
├─ captions.srt
└─ narration.txt
```

---

## 3. 环境要求

需要以下环境：

| 依赖 | 说明 |
|---|---|
| Python 3.10+ | 命令行输入 `python --version` 可确认；也可用 `$env:VOICE_PYTHON` 指定解释器 |
| Chrome / Edge | 录制页面依赖 `navigator.mediaDevices.getUserMedia` 与 `MediaRecorder`；`127.0.0.1` 属于安全上下文 |
| ffmpeg | `analyze_voice.py` 解码录音需要。Windows PATH 没有时，本工具自动使用 WSL 的 ffmpeg；也可用 `VOICE_FFMPEG_BIN` 指定 Windows ffmpeg.exe |
| faster-whisper | 可选，语音转写与对照；`pip install -r requirements.txt`；模型由 `scripts/download_model.py` 获取（不随仓库提交） |
| pycaw + comtypes | 可选（Windows），`mic_diagnose.py` 使用；随 requirements 安装 |

安装可选依赖：

```powershell
python -m pip install -r requirements.txt
```

`server/record_voice_server.py` **只使用 Python 标准库**，即使不安装分析依赖也能先完成录音。

---

## 4. 快速开始（五步）

以 `D:\voice-projects\my-demo` 为项目目录：

```powershell
$tool = (Get-Location).Path   # 在 voice-capture-studio 目录执行
$py   = 'python'                # 或你自己的 Python 3 可执行文件
$proj = 'D:\voice-projects\my-demo'
```

### 1）准备稿子

在 `$proj` 新建 `script.json`：

```json
{
  "scenes": [
    { "id": "intro", "title": "开场", "segments": ["大家好，下面演示我的项目。"] },
    { "id": "body",  "title": "正文", "segments": ["第一段内容。", "第二段内容。"] },
    { "id": "outro", "title": "结束", "segments": ["谢谢观看。"] }
  ]
}
```

- `id` 只用英文字母、数字、下划线或连字符（如 `intro`、`step01`）。
- `title` 可省略；页面显示用 `manifest.json` 的 `scene_titles` 也可。
- 每段建议 10～25 秒、最多两三行；太长会不方便重录和卡字幕。

可选的 `manifest.json`（不写则用默认界面文案）：

```json
{
  "brand_mark": "声",
  "brand": "Voice Studio · 配音录制工作台",
  "page_title": "配音录制工作台",
  "heading": "用你的声音，完成这段配音",
  "intro": "下面已经按顺序拆成 {total} 段配音。请按每段文字自然朗读。",
  "done_text": "全部 {total} 段录音已保存！请回到对话告诉助手“录好了”。",
  "stt_vocab": "Hyperledger Fabric、供应链、批次、链码、背书策略、dataHash"
}
```

`{total}` 会被录制页替换为实际段数；`stt_vocab` 会拼进 `analyze_voice.py` 的转写词汇提示。  
若有原版配音文件，可把各段时长写成 `audio\durations.json`（`{"intro_1": 12.3, ...}`）；没有也不影响使用，只是不做“原配时长 vs 实际时长”对比。

### 2）启动录制，让用户本人朗读

```powershell
powershell -ExecutionPolicy Bypass -File "$tool\start-recorder.ps1" -DataDir $proj -Port 8787 -Open
```

等价命令：

```powershell
& $py "$tool\server\record_voice_server.py" --data-dir $proj --port 8787 --open
```

录制页功能：

- 顶部列出录音输入设备，**默认优先选择具体的「麦克风阵列」**，不选「立体声混音」；
- 实时输入电平条：正常说话时应显示绿色「有声音，正在拾音 ✓」；
- 点击「开始录音」→ 约 3 秒倒计时 → 自动开录；
- 读完点「停止并保存」，录音以 `user_audio\<scene>_<index>.webm` 自动上传到本机；
- 每段独立；读错点「重新录」即可覆盖；刷新页面后已保存状态仍保留；
- **静音保护**：整段检测不到人声时不会保存，会提示检查麦克风；不会覆盖成功录音；
- 「刷新设备」可重新枚举输入设备；第一次使用时请在 Chrome 提示里允许麦克风。

### 3）听预览前先确认麦克风正常

若用户说“录了但没声音”，先看文件是否纯静音：

```powershell
& $py "$tool\scripts\mic_diagnose.py" --list
```

常见结果：

- 有 `立体声混音 (Realtek(R) Audio)` 或 `Stereo Mix`：它只录电脑播放声，不能录人声，**不要选它**；
- `麦克风阵列 (Realtek(R) Audio)` 的 `mute=True`：设备被静音，人会录成数字静音；
- 真麦克风未插入：检查 3.5mm / USB 接口。

若确认是「麦克风阵列」被静音，且用户同意解除，可执行：

```powershell
& $py "$tool\scripts\mic_diagnose.py" --unmute --match "麦克风阵列"
```

然后回录音页点「刷新设备」，确认选中的是具体麦克风设备并重新录。当前录制页已经带输入电平条和静音拒收，能防止再次出现“看似保存实则静音”的文件。

### 4）录音完成后分析

```powershell
& $py "$tool\scripts\analyze_voice.py" --data-dir $proj --stt on
```

输出：

- `analysis\report.md`：时长、参考差值、峰值、RMS、削波、trim 区间、缺失/静音警告；
- `analysis\manifest.json`：机读统计（后续 `plan_timeline.py` 会读取）；
- `analysis\wav\*.wav`、`analysis\trimmed\*.wav`：后续合成使用 `trimmed`；
- `analysis\transcripts.json`、`analysis\transcript_comparison.md`：两遍转写对照（另附）；`wav16k` 是 Whisper 的 16 kHz 输入。

**两遍转写怎么用**

- `script_prompted`：把原稿当作提示词；如果与原稿基本一致，说明这段大概率照读了；
- `vocab_prompted`：只给领域词汇，不把原稿喂给模型；更容易看出用户删了/改了哪句；
- Whisper small 对专有名词、英文缩写、数字有概率误识别；**低相似度不一定代表用户改了，必须对照原文和时长人工判断**；
- 确认用户实际说法后，另存 `script_user.json`（可只改有变化的段）；**字幕用 `script_user.json`，不要硬套原稿**。

示例：某次用户实际删掉了开场自我介绍和结尾感谢语，并把“Hyperledger Fabric 网络”说成“网络”。应把这些删改写进 `script_user.json`，字幕同步删改，而不是补回未说过的文字。

### 5）生成时间计划、旁白音轨和字幕

```powershell
& $py "$tool\scripts\plan_timeline.py" --data-dir $proj
```

生成 `timings.json`：每个场景/分段的 `start`、`end`、`duration`，以及场景间停顿 `gap` 和总时长。可用参数：

- `--gap 0.30`：段间停顿；
- `--tail 1.50`：普通场景尾缓冲（留给点击/转场动画）；
- `--intro-tail 1.40`、`--outro-tail 1.50`：片头/片尾缓冲。

然后生成音轨与字幕：

```powershell
& $py "$tool\scripts\build_narration.py" --data-dir $proj `
  --script $proj\script_user.json `
  --skip-scenes intro,outro
```

输出：`narration.wav`、`subtitles.ass`、`captions.srt`、`narration.txt`。

常用参数：

- `--timeline <json>`：使用真实录屏时间线（默认优先 `timeline.json`，否则 `timings.json`）；
- `--offset 0.82`：录屏实际内容相对 sessionStart 的提前量（或录屏里第一帧相对音频的偏移）；如果不涉及录屏，保持默认 0；
- `--skip-scenes intro,outro`：只在视频画面内已有完整文字时跳过这些场景的烧录字幕（SRT 仍包含全部）；
- `--gap 0.30`：音频段间停顿（一般与时间计划一致）；
- `--font`、`--font-size`、`--max-chars`：字幕字体与折行；默认微软雅黑 28 号、每行最多 48 字符；
- `--target-rms 0.07`：逐段响度归一目标（防止登录等段落明显偏小）；
- `--fade-in 0.18`、`--fade-out 0.60`。

`build_narration.py` 会按场景起点把 `analysis/trimmed/*.wav` 拼成整条音轨；逐段按 RMS 归一（同时限制峰值不超过 0.98），再做淡入淡出。字幕时间直接来自同样的开始时间 + trim 后音频时长，因此音字幕天然同步。

---

## 5. 时间线 / 录屏对齐说明

### 5.1 只做配音（无录屏）

只用 `plan_timeline.py` 的 `timings.json` + `build_narration.py` 即可，不需要 `timeline.json` 与 `--offset`。

### 5.2 需要重新录制屏幕，让口播与操作对齐

1. 用 `plan_timeline.py` 生成 `timings.json`；
2. 让录屏自动化脚本按 `scenes[id].duration` 停留（例如本项目实际使用的 Playwright 录屏脚本，每场景的等待时间取自 `timings.json`）；
3. 录制脚本同时记录每个场景的 `start`/`end`（相对 sessionStart），保存为 `timeline.json`，例如：

```json
{
  "sessionStartMs": 1798380000000,
  "endMs": 1798380333000,
  "scenes": [
    {"id": "intro", "start": 0.0, "end": 36.6},
    {"id": "login", "start": 36.6, "end": 70.4}
  ]
}
```

或者更简单、与平台无关的形式（没有毫秒时直接用秒）：

```json
{
  "gap": 0.30,
  "total": 329.13,
  "scenes": [
    {"id": "intro", "start": 0.0, "end": 36.6},
    {"id": "login", "start": 36.6, "end": 70.4}
  ]
}
```

4. 录屏文件与 `timeline.json` 的实际画面通常比 sessionStart 晚/早几百毫秒；用转场帧校准一个 `--offset`（例如本次 0.82s 表示视频内容比时间线早 0.82s），传给 `build_narration.py`；
5. 字幕的 `start` 使用 `max(0, timeline.start - offset)`，并保持与音轨一致。

> 如果不需要做“重录屏幕”，直接沿用录屏原有节奏时，把 `--offset` 设成实际对齐偏差即可；宁可 ±0.1s，也不要差一两秒。

---

## 6. 数据结构与 HTTP API

### `script.json`

```json
{
  "scenes": [
    { "id": "intro", "title": "开场", "segments": ["第一段", "第二段"] }
  ]
}
```

`scenes[].segments` 必须是字符串数组；顺序即录制和字幕顺序。也可直接给 scene 数组（无外层 `scenes`）。

### `manifest.json`（均是可选项）

`brand_mark`、`brand`、`page_title`、`heading`、`intro`、`done_text`、`footer_note`、`stt_vocab`、`scene_titles`。`intro`/`done_text` 支持 `{total}` 占位符。

### 录制服务 API

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 录制页面 |
| GET | `/api/meta` | `{project, scenes:[{id,title,segments:[{index,text,target}]}], total}` |
| GET | `/api/status` | `{saved:{scene_index:{size,mtime,url}}, total}` |
| GET | `/api/health` | 健康检查 |
| GET | `/user_audio/<file>` | 回放已上传录音 |
| POST | `/api/upload?scene=<id>&index=<1-based>` | 原始音频流作为请求体（`audio/webm;codecs=opus` 等），保存并覆盖同段 |
| POST | `/api/delete?scene=<id>&index=<1-based>` | 删除该段录音 |

每段音视频以 `<scene>_<index>.<webm|wav|m4a|ogg>` 存于 `<data-dir>\user_audio\`。上传超过 30MB 或小于 1KB 会被拒绝。

---

## 7. 视频合成参考

假设有 1600×900 录屏 `screen.webm`、`narration.wav`、`subtitles.ass`，总时长 328.333s，用 WSL ffmpeg：

```bash
BASE=/mnt/d/path/to/project
ffmpeg -y -i "$BASE/screen.webm" -i "$BASE/narration.wav" \
  -filter_complex "[0:v]ass=$BASE/subtitles.ass,fade=t=in:st=0:d=0.35,fade=t=out:st=327.55:d=0.75[v];[1:a]loudnorm=I=-16:TP=-1.5:LRA=9,afade=t=out:st=327.6:d=0.7[a]" \
  -map "[v]" -map "[a]" -t 328.333 -r 25 \
  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -profile:v high -level 4.1 \
  -c:a aac -b:a 192k -ar 48000 -ac 2 -movflags +faststart "$BASE/final.mp4"
```

要点：

- `-t` 要等于 `timeline.end - offset`；
- `ass=` 里字体名称需在 WSL 的 fontconfig 中可见（常见为 `Microsoft YaHei`；当前机器已安装 `~/.local/share/fonts/msyh.ttc`）；
- 中文 ASS 文件应为 UTF-8（本工具写 UTF-8 with BOM）；
- 响度建议：`loudnorm` 后再测 `ebur128`，接近 **-16 LUFS / true peak ≤ -2 dBFS**；如果偏轻，可 remux 音频 +2dB；
- 检查时长、音画起始、片头/片尾淡出、字幕是否在正确时间出现；
- 若原始录屏有额外尾部空白，`-t` 截断即可。

---

## 8. 常见问题排查

| 现象 | 原因 / 处理 |
|---|---|
| 两段录音预览没声音 | 看 `analysis\report.md` 或 `ffmpeg volumedetect`，纯静音常为 -91dB。先用 `mic_diagnose.py --list`：看是否选了「立体声混音」或麦克风阵列被静音。 |
| 录到“立体声混音” | 它录系统播放，不录人声。在录制页把输入设备改为具体 `麦克风阵列 (Realtek(R) Audio)`；`mic_diagnose.py --unmute --match 麦克风阵列` 解除其静音。 |
| 有保存但几乎没声 | 新录制页会实时显示输入电平；`peak < 0.004` 的录音会被拒绝保存。靠近麦克风、增大输入音量或换耳麦。 |
| 一段时长比原配长/短 1～2 秒 | 正常。用户语速不同就用 `analyze_voice.py` 的实际时长驱动 `plan_timeline.py` 和重录画面。 |
| 用户说“略有删改” | 看 `transcript_comparison.md` 的两遍结果；对照原稿人工修改成 `script_user.json`。不要仅凭 `vocab_prompted` 的低相似度断定删改。 |
| 用户未读完整段 | 在 `script_user.json` 删除未读文字；字幕不硬加未说过的话。是否补录由用户决定。 |
| Whisper 专有名词识别错 | `script_prompted` 通常能修正常见术语；重要专名用 `manifest.json.stt_vocab` 补充；最终仍由人核对。 |
| 模型下载失败 | 使用已带 `models\faster-whisper-small`；如缺失，设置 `HF_ENDPOINT=https://hf-mirror.com` 后让 faster-whisper 下载 `small` 到缓存。 |
| `ffmpeg` 找不到 | 在 Windows 安装 ffmpeg 并加 PATH，或设置 `VOICE_FFMPEG_BIN`；当前机器默认走 WSL 的 ffmpeg（需 `wsl` 可用）。 |
| 字幕折行不好看 | 调整 `--max-chars` / `--font-size`；工具优先在标点/空格断行，`，。；、` 尽量不在行首。 |
| 字幕遮挡画面 | 用 `--skip-scenes intro,outro`（片头片尾已有大字），或调整字体/边距。 |
| 浏览器无法访问麦克风 | 确认是 Chrome/Edge 打开 `http://127.0.0.1:<port>/`，首次弹权限点允许；点「刷新设备」。 |
| 找不到旧的录音 | `user_audio` 不会自动清空。重录会覆盖同名段，其他段保留。分析结果在 `analysis`；如手动删了目录请重录。 |

---

## 9. 隐私、安全与限制

- **本地**：HTTP 服务只绑定 `127.0.0.1`，没有登录/鉴权，默认仅当前电脑可访问；请勿把端口暴露到公网或改 `--host 0.0.0.0`。
- **数据位置**：录音和分析文件在调用者指定的 `<data-dir>`；工具包目录不存具体项目录音。
- **模型**：Whisper 完全本地推理，不调用云 API；`faster-whisper` 首次若需下载模型会访问 Hugging Face（本工具已附离线模型）。
- **麦克风**：页面只在点击录音后请求麦克风；若浏览器已授权，可能在后台保持权限记忆。停止录音会关闭音轨。
- **不要在没有用户许可时解除系统静音或删除录音**。`mic_diagnose.py --unmute` 是显式操作，建议先 `--list` 告知用户。
- **限制**：字幕折行按中文宽度设计（每行约 48 字符），不是多语言排版引擎；仅面向单个旁白者；Whisper small 的转写结果需要人工确认；时间线需要与录屏脚本配合（缺省为音频计划时间，不保证和任意录屏同步）。

---

## 10. 可选：接入 DeepSeek Harness

本项目本身是普通命令行工具，不依赖任何特定 Agent。若使用 DeepSeek Harness（DSH），仓库根目录的 `SKILL.md` 可作为用户级技能 `voice-capture-studio` 的正文；这样其他 DSH 会话可以通过技能目录自动发现它。注册方法与示例见 [docs/DSH_INTEGRATION.md](docs/DSH_INTEGRATION.md)。

---

---

## 11. 验证记录与版本

- **v1.0.0（2026-12-28）**：首次公开发布；已在真实的 18 段中文配音项目上验证：
  - 18 段真实用户录音（`webm/opus`）可解码、去静音、统计与分析；
  - 本地 `faster-whisper-small` 转写成功，脚本提示 / 词汇提示双路对照可用；
  - 按 18 段实际语速重排时间线（329.08s），生成 328.33s 旁白音轨与 ASS/SRT，成片 5:28；
  - 麦克风阵列静音、立体声混音误选、静音录音拒收等真实问题已沉淀为录制页逻辑与故障排查文档。
- 仅保留通用能力与最小 quickstart；个人项目录音、字幕与转写结果不在仓库中。
- 详细 smoke test 见 [`tests/SMOKE_TEST.md`](tests/SMOKE_TEST.md)。

---

---

## 12. 给后续 Agent 的短检查单

1. 先读 `README.md` 与当前项目的 `script.json`。
2. 用户要求“本人配音” → 启动 `record_voice_server.py`，让用户录；不要用 TTS。
3. 用户说没声音 → `mic_diagnose.py --list`；确认不是选到「立体声混音」、麦克风阵列没有静音；必要时请用户允许后 `--unmute`。
4. 用户说录完后 → `analyze_voice.py --stt on`；看报告、转写对照；不要默认原稿就是实际口播。
5. 有删改 → 更新 `script_user.json`；没有 → 用 `script.json`。
6. `plan_timeline.py` → 根据实际时长重排；`build_narration.py` → 音轨 + 字幕；`ffmpeg` 合成并验证。
7. 交付前检查：每段有声音、无漏段、时长/字幕同步、末尾无意外截断、响度接近 -16 LUFS。
---

## 13. 许可证

本项目源代码采用 **MIT License**，见 [`LICENSE`](LICENSE)。第三方组件与模型（faster-whisper / Whisper / CTranslate2 / pycaw / FFmpeg 等）的许可说明见 [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。可选模型权重不随仓库分发，由用户下载并遵循其模型卡条款。
