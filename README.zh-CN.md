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

### [中英客户沟通翻译（Client Translation）](cn-en-client-translation/README.zh-CN.md)

[![Client Translation 浏览器工作台](cn-en-client-translation/docs/assets/workbench.png)](cn-en-client-translation/README.zh-CN.md)

**面向国外客户沟通的中英翻译技能**，附带本地优先的参考资料库：

- **Agent 工作流与质量底线**（`SKILL.md`）：翻意思和商务效果而非逐字替换、锁定事实与数字、保留承诺力度、客户可见内容与内部备注分离，以及发前质检清单；
- **离线参考资料**：分类商务/外贸术语表、14 套邮件与通知模板及即时消息短句、Incoterms® 2020 与付款单证说明、技术规格写法、展会与谈判表达、中式英语修正，以及一页速查卡；
- **可选的本地浏览器工作台**：仅监听本机的页面，支持方向、场景、语气、模型切换、流式输出、停止和复制；可在云端 OpenAI 兼容接口与本地 Ollama / LM Studio 之间切换。页面不包含第三方前端资源；
- **双语文档**和可选的 DeepSeek Harness 技能入口。参考资料与页面资源都在本地；生成译文需要可用的模型。

English documentation: [README.md](cn-en-client-translation/README.md)

### [线稿工作台（Line Art Studio）](lineart-studio/README.zh-CN.md)

[![线稿工作台浏览器界面](lineart-studio/docs/assets/workbench.png)](lineart-studio/README.zh-CN.md)

**把彩色插画转成说明书用黑白线稿的本地浏览器工作台**，基于 MIT 许可的 [`lineartization`](https://pypi.org/project/lineartization/) 1.7.0：

- **拖拽预览**：拖入 PNG/JPG/WebP/BMP 图片，原图与黑白线稿并排对比，可添加说明书式编号标注，调整预设后可重新生成；
- **面向说明书插画的预设**：彩色插画/说明书底图、带 Canny 边缘增强的彩色渲染/硬表面、清晰线稿/海报、黑白扫描/手写；小图自动放大、可选裁边和更多高级参数；
- **PNG / SVG / ICO 导出**：全分辨率 PNG（可选透明背景）、轮廓描摹 SVG 和多尺寸 Windows 图标（16–256 px），编号标注会一并合成导出；
- **全程本地**：图片只保留在内存缓存中，无需下载模型、不使用云端服务、不含第三方前端资源。另提供 CLI 和可选的 DeepSeek Harness 技能。

English documentation: [README.md](lineart-studio/README.md)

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

翻译工具可以把完整技能目录注册为 DSH 用户技能，然后在会话中说“启动翻译工作台”（或“启动 cn-en-client-translation”）按需启动或打开本地浏览器工作台；也可以在工具目录运行 `python server/translate_web_server.py --open`，或直接打开离线速查卡。详见[翻译工具中文 README](cn-en-client-translation/README.zh-CN.md)和 [DSH 接入说明](cn-en-client-translation/docs/DSH_INTEGRATION.md)。

线稿工作台需要先创建自己的虚拟环境并安装依赖，再启动工作台——步骤见[线稿工作台中文 README](lineart-studio/README.zh-CN.md)。它也可以注册为 DSH 技能，对 DSH 说“启动线稿工作台”即可按需打开；拿到图片路径时还可以用 `scripts/lineart_cli.py` 直接转换。

---

## 仓库结构

```text
DSHTools/
├─ README.md / README.zh-CN.md   # 本索引
├─ LICENSE / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
├─ .github/workflows/tests.yml    # 运行所有工具的测试
├─ voice-capture-studio/          # 本地配音工作流
│  ├─ README.md / README.zh-CN.md
│  ├─ server/                     # 录制服务 + 提词录音界面
│  ├─ scripts/                    # 分析、模型获取、时间线、音轨/字幕合成
│  ├─ docs/                       # DSH 接入说明与截图
│  ├─ examples/quickstart/
│  └─ tests/                      # 单元测试 + 真实项目 smoke test 记录
├─ cn-en-client-translation/      # 中英客户沟通翻译技能
│  ├─ SKILL.md / README.md / README.zh-CN.md
│  ├─ references/                  # 离线术语表、模板、贸易说明与速查卡
│  ├─ server/ + web/               # 可选的本地浏览器工作台
│  ├─ docs/DSH_INTEGRATION.md      # 可选的 DSH 注册说明
│  └─ tests/                       # 仅用标准库的技能包与网页服务检查
└─ lineart-studio/                # 彩色插画 → 说明书线稿工作台
   ├─ SKILL.md / README.md / README.zh-CN.md
   ├─ scripts/                     # lineartization 核心与 CLI（PNG/SVG/ICO）
   ├─ server/ + web/               # 本地浏览器工作台
   ├─ docs/DSH_INTEGRATION.md      # 可选的 DSH 注册说明
   └─ tests/                       # 核心、网页与技能包检查
```

每个工具都可单独使用：复制目录、按该工具 README 操作即可，不依赖 DSHTools 其他部分。大模型权重与个人数据不进入仓库。

## 可选：接入 DeepSeek Harness

工具可附带 `SKILL.md` 注册为 DSH 用户级技能。接入说明见 [Voice Capture Studio](voice-capture-studio/docs/DSH_INTEGRATION.md)、[Client Translation](cn-en-client-translation/docs/DSH_INTEGRATION.md) 和 [Line Art Studio](lineart-studio/docs/DSH_INTEGRATION.md)。三个工具都不要求必须使用 DSH：它们都能独立作为命令行或浏览器工具运行，技能文件只是可选的扩展入口。

## 测试

```bash
python -m pip install numpy
python -m unittest discover -v -s voice-capture-studio/tests
python -m unittest discover -v -s cn-en-client-translation/tests
python -m pip install -r lineart-studio/requirements.txt
python -m unittest discover -v -s lineart-studio/tests
```

Client Translation 的检查只需要 Python 标准库；Line Art Studio 需要安装 `requirements.txt`（lineartization、OpenCV、scikit-image、Pillow）。GitHub Actions 会在 Ubuntu / Windows、Python 3.10 / 3.12 上运行三套测试。

## 许可证

本仓库原创代码采用 **MIT License**，见 [LICENSE](LICENSE)。第三方组件、需另行下载的模型及系统依赖见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 贡献与安全

- [CONTRIBUTING.md](CONTRIBUTING.md) — 新增工具、本地检查、隐私要求；
- [SECURITY.md](SECURITY.md) — 本地运行安全边界与问题汇报；
- 请勿提交录音、转写文本、令牌、个人路径或下载的模型权重。
