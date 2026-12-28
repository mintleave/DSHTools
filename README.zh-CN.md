# DSHTools

**面向 DeepSeek Harness 与 Agent 协作流程的本地优先工具集。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Tests](https://img.shields.io/badge/tests-unittest-2ea44f.svg)](.github/workflows/tests.yml) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

[English](README.md) | 简体中文

DSHTools 收集从真实工作流中沉淀出的可复用工具。每个工具都尽量**本地运行、独立可用、文档完整**。

---

## 工具列表

### [Voice Capture Studio](voice-capture-studio/README.zh-CN.md)

[![Voice Capture Studio 录制界面](voice-capture-studio/docs/assets/recorder-quickstart.png)](voice-capture-studio/README.zh-CN.md)

面向**用户本人真实声音**的本地配音工作流：

- **逐段网页录制**：麦克风选择、实时输入电平、3-2-1 倒计时、静音拒收、单段重录、自动保存；
- **麦克风诊断**：识别 Windows「立体声混音」误选与麦克风阵列静音；
- **语音分析**：解码、去首尾静音、时长 / RMS / 峰值 / 削波统计、与原配时长对比；
- **转写核对**：本地 faster-whisper 双路转写，发现用户实际删改；
- **时间线规划**：按用户实际语速生成场景 / 分段起止时间；
- **旁白与字幕合成**：逐段响度归一、WAV、ASS/SRT（中文标点折行）、ffmpeg 合成模板。

English documentation: [voice-capture-studio/README.md](voice-capture-studio/README.md)

---

## 快速开始

```bash
git clone https://github.com/mintleave/DSHTools.git
cd DSHTools/voice-capture-studio

# 可选：完整分析环境（录制服务本身只需 Python 标准库）
python -m pip install -r requirements.txt
python scripts/download_model.py      # 可选，仅 --stt 需要；模型不入库

# 录制：--data-dir 指向包含 script.json 的任意项目目录
python server/record_voice_server.py --data-dir ./examples/quickstart --port 8787 --open
```

之后：

```bash
python scripts/analyze_voice.py --data-dir ./examples/quickstart --stt on
python scripts/plan_timeline.py --data-dir ./examples/quickstart
python scripts/build_narration.py --data-dir ./examples/quickstart
```

完整流程、数据格式、HTTP API、录制细节与排障见 [Voice Capture Studio 中文文档](voice-capture-studio/README.zh-CN.md)。

---

## 仓库结构

```text
DSHTools/
├─ README.md / README.zh-CN.md   # 本索引
├─ LICENSE / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
├─ .github/workflows/tests.yml    # 运行所有工具的测试
└─ voice-capture-studio/          # 首个工具；自带完整文档，可单独使用
   ├─ README.md / README.zh-CN.md
   ├─ server/                     # 录制服务 + 提词录音界面
   ├─ scripts/                    # 分析、模型获取、时间线、音轨/字幕合成
   ├─ docs/                       # DSH 接入说明与截图
   ├─ examples/quickstart/
   └─ tests/                      # 单元测试 + 真实项目 smoke test 记录
```

每个工具都可单独使用：复制目录、按该工具 README 操作即可，不依赖 DSHTools 其他部分。大模型权重与个人数据不进入仓库。

## 可选：接入 DeepSeek Harness

工具可附带 `SKILL.md` 注册为 DSH 用户级技能。Voice Capture Studio 的注册方法见 [docs/DSH_INTEGRATION.md](voice-capture-studio/docs/DSH_INTEGRATION.md)；不接入 DSH 也可正常作为命令行工具使用。

## 测试

```bash
python -m pip install numpy
python -m unittest discover -v -s voice-capture-studio/tests
```

GitHub Actions 会在 Ubuntu / Windows、Python 3.10 / 3.12 上运行同一套测试。

## 许可证

本仓库原创代码采用 **MIT License**，见 [LICENSE](LICENSE)。第三方组件、需另行下载的模型及系统依赖见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 贡献与安全

- [CONTRIBUTING.md](CONTRIBUTING.md) — 新增工具、本地检查、隐私要求；
- [SECURITY.md](SECURITY.md) — 本地运行安全边界与问题汇报；
- 请勿提交录音、转写文本、令牌、个人路径或下载的模型权重。
