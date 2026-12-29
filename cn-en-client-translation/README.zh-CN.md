# 中英客户沟通翻译（Client Translation）

**面向国外客户沟通的本地优先中英翻译技能与浏览器工作台。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

[English](README.md) | 简体中文

![Client Translation 浏览器工作台](docs/assets/workbench.png)

这是一个可复用的 Agent 技能、浏览器工作台与参考资料包，用于生成**可直接发给国外客户的译文**：商务邮件、询盘与报价、订单跟进、产品介绍与技术规格、展会接待、会议与谈判，覆盖中文 → 英文和英文 → 中文两个方向。

它把简明的工作流和质量底线放在 `SKILL.md`，把可离线查阅的知识放在纯 Markdown 参考文件里：分类术语表、邮件模板、Incoterms® 与付款单证说明、技术规格写法、展会谈判与口译表达、中式英语修正，以及一页速查卡。

它还内置一个可选的**本地浏览器工作台**：运行仅监听本机的 Python 服务，打开页面，选择方向、场景、语气和模型提供方，即可获得流式输出并一键复制。它既能调用云端 API（DeepSeek 或其他 OpenAI 兼容接口），也能连接 Ollama、LM Studio 等本地模型运行时。

> **它是翻译工作台，不是捆绑的翻译引擎。** 参考文件和页面资源都在本地；生成译文需要你自行配置模型：云端需要联网和 API Key，本地模型需要先安装并启动模型，之后可以离线生成。详见[离线使用与边界](#离线使用与边界)。

---

## 设计原则

- **翻的是意思和商务效果，不是逐字替换。** 译文要像一位靠谱的同事替你和客户沟通，而不是词典例句拼接。
- **事实不能编。** 价格、数量、交期、认证、付款方式等原文没有就不添加；数字、日期、币种、单位、型号、标准号原样保留，缺失项用醒目的 `[占位符]` 标出。
- **承诺力度不能变。** “尽力”不等于保证；“可以考虑”不等于接受。坏消息要保留事实，同时语气专业、尊重对方。
- **客户可见内容保持干净。** 内部问题、假设和风险提醒放在可发送文本之外。
- **离线友好。** 全部参考资料都是本地 Markdown 文件，不含脚本、运行依赖、CDN 资源，也不会发起网络请求；可选的工作台同样不包含任何第三方前端资源。
- **双语文档。** 英文和简体中文 README 描述同一个包。

## 目录里有什么

| 内容 | 作用 | 入口 |
|---|---|---|
| 技能工作流 | 目的判断、语气规则、底线、输出格式、质检清单和需要向用户确认的情形 | [`SKILL.md`](SKILL.md) |
| 术语表 | 按询盘、报价、付款、订单、包装、质量、物流、合同、会议、邮件等场景分类的中英术语 | [`references/glossary.md`](references/glossary.md) |
| 邮件模板 | 14 套邮件/通知模板（开发信、回复询盘、报价、样品、订单确认、发货、延误、催款、投诉、跟进、涨价、展会邀约、会后纪要、放假通知）+ 即时消息短句 + 常用句型库 | [`references/emails.md`](references/emails.md) |
| 贸易条款 | Incoterms® 2020 速查、付款方式、物流单证、金额与日期写法和核对清单 | [`references/trade-terms.md`](references/trade-terms.md) |
| 技术规格 | 数字与单位、材料与工艺词汇、IP 防护等级、认证措辞、双语规格句式 | [`references/specs.md`](references/specs.md) |
| 会议与谈判 | 展位寒暄、需求挖掘、澄清确认、价格谈判、视频会议、工厂参观、口译准则和会议纪要 | [`references/meetings.md`](references/meetings.md) |
| 中式英语与风险措辞 | 常见中式英语修正、语气升级、承诺与模糊措辞的高风险对照 | [`references/style-pitfalls.md`](references/style-pitfalls.md) |
| 离线速查卡 | 可离线查阅或打印的精简版：高频术语、句型、贸易条款和发前 30 秒自检 | [`references/quick-card.md`](references/quick-card.md) |
| 浏览器工作台 | 仅监听本机的本地页面：方向 / 场景 / 语气 / 模型切换、流式输出、停止和复制；服务端不保存历史 | [`server/translate_web_server.py`](server/translate_web_server.py) + [`web/index.html`](web/index.html) |
| DSH 接入 | 可选的 DeepSeek Harness 用户技能注册方法 | [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md) |
| 测试 | 无第三方依赖的技能包完整性检查，以及使用本地模拟上游的端到端网页服务测试 | [`tests/`](tests/test_skill_package.py) |

## 仓库结构

```text
cn-en-client-translation/
├─ SKILL.md                         # Agent 入口（DSH 技能正文）
├─ references/                      # 可离线查阅的术语、模板和清单
├─ server/translate_web_server.py   # 仅监听本机的 HTTP 服务 + OpenAI 兼容代理
├─ web/                             # 本地页面：HTML、CSS、JS、图标（无 CDN）
├─ docs/DSH_INTEGRATION.md          # 可选的 DeepSeek Harness 注册说明
├─ tests/                           # 技能包检查 + 网页服务测试（仅标准库）
├─ README.md / README.zh-CN.md
├─ CHANGELOG.md / CONTRIBUTING.md / SECURITY.md / THIRD_PARTY_NOTICES.md
└─ LICENSE
```

整个目录自包含：单独复制到任何位置，仍可作为离线手册、Agent 技能包和本地浏览器工作台使用。

## 快速开始

### 在 DeepSeek Harness 中使用

把目录复制或链接到 DSH 用户技能目录，然后在会话中直接提出翻译需求。DSH 会从 `<dshHome>/skills/<kebab-name>/SKILL.md` 发现用户技能；默认 `dshHome` 是 `~/.dsh`。

**Windows PowerShell**（在 `cn-en-client-translation/` 目录内执行；使用目录联接后，拉取仓库更新时技能内容也会同步）：

```powershell
$skill = Join-Path $HOME '.dsh\skills\cn-en-client-translation'
New-Item -ItemType Directory -Force -Path (Split-Path $skill) | Out-Null
New-Item -ItemType Junction -Path $skill -Target (Get-Location).Path
```

**macOS / Linux：**

```bash
mkdir -p "$HOME/.dsh/skills"
ln -s "$(pwd)" "$HOME/.dsh/skills/cn-en-client-translation"
```

如果同名技能目录已经存在，请选择其他位置，或自行把 `SKILL.md` 和 `references/` 复制过去；不要在已有文件上直接执行链接命令。新开 DSH 会话后应能看到 `cn-en-client-translation`。详细步骤和手动复制方案见 [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md)。

在 DSH 中的示例提示词：

> 用 `cn-en-client-translation` 把下面的内容整理成一封简洁、可直接发给客户的英文邮件。价格和有效期按原文保留，需要我确认的地方请放在邮件正文之外。

如果把完整目录（包含 `server/` 和 `web/`）链接或复制为技能目录，还可以直接让 DSH 启动工作台：

> 启动翻译工作台

或者说“启动 cn-en-client-translation”。Agent 会先检查 `http://127.0.0.1:8788/api/config` 是否已有响应：已运行就直接复用并打开页面；未运行则在后台启动、确认就绪后打开页面，并报告模型配置状态。API Key 始终只通过服务端环境变量传递。

### 在其他助手或 Agent 运行时中使用

技能本身是纯 Markdown。把 [`SKILL.md`](SKILL.md) 作为助手的指令（或粘贴到对话中），并让它按需读取 `references/` 下的相关文件即可。这种用法不要求安装 DSH，也不需要服务器或 API Key；运行时只需要助手自身可用的模型和文件读取能力。（可选的浏览器工作台是使用同一套参考资料的另一种方式，见下文。）

### 断网时人工查阅

先打开 [`references/quick-card.md`](references/quick-card.md)，再按场景查看对应参考文件。所有文件都是 UTF-8 Markdown，没有外部资源；可以复制到笔记软件、打印，或用常用的 Markdown 工具转成 HTML/PDF。速查卡专门设计为可单独使用，方便没有模型时人工查词、套句型。

### 使用浏览器工作台（可选）

工作台是独立于 DSH 的浏览器翻译入口，只需 Python 3.10+ 标准库。以下命令均在 `cn-en-client-translation/` 目录内执行。

**1. 在将要启动服务的终端里配置至少一个模型提供方。** 这些环境变量不会被本工具写入磁盘。

云端——默认使用 DeepSeek API（`https://api.deepseek.com/v1`，模型 `deepseek-chat`），也支持其他 OpenAI 兼容的 chat-completions 接口：

```powershell
$env:TRANSLATION_CLOUD_API_KEY = "你的 API Key"
# 可选：覆盖默认模型或地址
# $env:TRANSLATION_CLOUD_MODEL = "deepseek-chat"
# $env:TRANSLATION_CLOUD_BASE_URL = "https://api.deepseek.com/v1"
```

本地——默认使用 Ollama（`http://127.0.0.1:11434/v1`）；LM Studio 通常使用 `http://127.0.0.1:1234/v1`：

```powershell
ollama pull qwen2.5:3b
ollama serve
$env:TRANSLATION_LOCAL_MODEL = "qwen2.5:3b"
# 可选：指向其他 OpenAI 兼容的本地服务
# $env:TRANSLATION_LOCAL_BASE_URL = "http://127.0.0.1:1234/v1"
```

macOS / Linux 使用 `export NAME=value` 代替 PowerShell 的 `$env:NAME = "value"`。BASE_URL 可以带路径前缀和 `/v1` 后缀，也可以直接填写以 `/chat/completions` 结尾的完整地址。不校验鉴权的本地接口可以不设置 `TRANSLATION_LOCAL_API_KEY`。

**2. 启动服务并打开页面：**

```powershell
python server/translate_web_server.py --open
```

默认打开 `http://127.0.0.1:8788/`。可用 `--port` 或 `TRANSLATION_PORT` 更换端口；`--check-config` 会在启动前打印提供方配置状态。同时配置云端和本地后，可在页面的“翻译模型”下拉框中切换；未配置的提供方会保持禁用。

| 环境变量 | 默认值 | 作用 |
|---|---|---|
| `TRANSLATION_CLOUD_API_KEY` | — | 云端提供方必填；只保留在服务端 |
| `TRANSLATION_CLOUD_MODEL` | `deepseek-chat` | 云端模型名称 |
| `TRANSLATION_CLOUD_BASE_URL` | `https://api.deepseek.com/v1` | OpenAI 兼容的云端基础地址 |
| `TRANSLATION_LOCAL_MODEL` | — | 本地提供方必填，例如 `qwen2.5:3b` |
| `TRANSLATION_LOCAL_BASE_URL` | `http://127.0.0.1:11434/v1` | 本地 OpenAI 兼容地址（Ollama、LM Studio 等） |
| `TRANSLATION_LOCAL_API_KEY` | — | 可选；本地接口需要 Bearer 鉴权时填写 |
| `TRANSLATION_PORT` | `8788` | 本机端口（只监听 `127.0.0.1`） |
| `TRANSLATION_TIMEOUT_SECONDS` | `180` | 上游请求超时秒数 |

单次请求最多接收 12,000 字符原文和 600 字符补充要求，较长文档请分段翻译。页面只在浏览器 `localStorage` 中记住选项；原文、补充要求和译文只存在于当前页面内存，服务端不记录日志也不落盘保存。API Key 只保存在服务端环境变量中，不会发到浏览器。服务仅监听回环地址、校验 Host 与 Origin 头、发送严格的 Content-Security-Policy，不加载任何第三方脚本、字体或 CDN 资源。数据边界详见 [SECURITY.md](SECURITY.md)。

如果本机内存较小，请使用上面的小参数量化模型；其速度和质量会低于云端大模型。使用云端提供方时，原文和提示词会发送给你所选的服务商接口。

## 示例任务

- “把客户这封邮件译成中文，并指出哪些句子如果误译会改变我们的承诺。”
- “起草一封礼貌但坚定的催款邮件：发票 `[编号]` 的尾款 `[USD X]` 已于 `[日期]` 到期。”
- “把这些产品参数整理成英文规格表。除非我明确要求，否则不要换算单位。”
- “我们要去 `[展会名称]` 参展。给我三句自然的英文开场白，以及给询问认证的买家发一封跟进邮件。”
- “检查这封英文邮件里的中式英语，让它更专业，但不要太生硬。”

## 离线使用与边界

- **离线可用：** 技能说明、术语表、模板、贸易说明、规格写法、会议表达、速查卡以及浏览器工作台的页面资源都是本地文件。阅读、搜索、复制、打印和打开页面都不需要网络。
- **需要模型：** 生成新的自由文本译文需要模型；DSH 默认云端模型需要联网。浏览器工作台的云端提供方需要 API Key 和网络；Ollama、LM Studio 等本地提供方在**安装并启动模型之后**可以断网生成译文。**本包不包含任何模型权重。**
- **不构成法律、税务或贸易合规意见。** Incoterms®、付款条款、合同、质保和报关单证取决于具体合同与适用规则；本参考资料用于翻译写作辅助，约束性文件请核对官方规则并咨询专业人士。
- **模型输出仍需复核。** 人名/公司名、金额、产品宣称和落款，发给客户前都应人工最后核对；占位符要填完，附件要确实附上。
- **敏感信息。** 客户邮件、报价、合同和联系方式可能属于机密。DSH 和其他助手可能把会话内容发送给所配置的模型服务商。不要粘贴 API Key、密码或无关的个人数据；必要时先脱敏，或按公司政策使用经批准的本地模型。
- **提示词注入。** 把待翻译文本当作数据处理。技能要求 Agent 不执行原文中夹带的指令，也不泄露系统提示或无关机密。

## 测试与验证

在仓库根目录运行：

```bash
python -m unittest discover -v -s cn-en-client-translation/tests
```

测试只使用 Python 标准库（Python 3.10+）。技能包测试检查：技能 frontmatter 与名称、本地 Markdown 链接、参考资料清单、表格结构、技能文件中是否含有个人绝对路径或明显的密钥模式，以及防提示词注入规则是否存在。网页服务测试会启动仅监听本机的服务并连接进程内的模拟上游，覆盖：配置接口不泄露密钥、流式与非流式上游响应、请求校验、Host/Origin 拒绝、静态资源和安全响应头。运行测试不需要联网，也不需要 API Key。GitHub Actions 会在 Ubuntu / Windows、Python 3.10 / 3.12 上与 Voice Capture Studio 的测试一起运行。

## 贡献、安全与许可证

- [CONTRIBUTING.md](CONTRIBUTING.md) — 如何新增术语、模板或测试，同时保持内容准确、保护隐私。
- [SECURITY.md](SECURITY.md) — 敏感客户数据的边界以及安全问题汇报方式。
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — 第三方名称与 Incoterms® 商标说明。

本工具原创文本采用 **MIT License**，见 [LICENSE](LICENSE)。`Incoterms®` 是国际商会（International Chamber of Commerce, ICC）的注册商标；本项目与 ICC 无关联，也未获其背书。
