# 线稿工作台（Line Art Studio）

**把彩色插画转成说明书用的黑白线稿，在本机浏览器中完成。**

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE) [![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB.svg)](https://www.python.org/)

[English](README.md) | 简体中文

![线稿工作台浏览器界面](docs/assets/workbench.png)

线稿工作台是一个本地优先的黑白线稿工具，基于 [`lineartization`](https://pypi.org/project/lineartization/) 1.7.0。把彩色插画拖进浏览器页面，立即看到黑白线稿预览；调整提取预设、加上说明书式编号标注后，再下载 **PNG**、**SVG** 或多尺寸 **ICO** 图标。全程在本机完成，不使用云端服务、不下载模型权重，上传的图片也不会写入服务器磁盘。

它主要面向**说明书式插画**：彩色插画、彩色线稿、说明书底图和黑墨扫描稿。它不是“照片一键变干净矢量图”的万能转换器，具体边界见[局限与预期](#局限与预期)。

---

## 功能特点

- **基于 `lineartization` 1.7.0**：纯 Python + OpenCV + scikit-image，MIT 许可，离线运行，无需下载深度学习模型。
- **四个调好的预设**：彩色插画 / 说明书底图、彩色渲染 / 硬表面、清晰线稿 / 海报、黑白扫描 / 手写。
- **提取前自动放大**：小图按长边约 1200 px 自动放大（最高 4×）。`lineartization` 在高分辨率下能更可靠地恢复细线和文字；也可以手动选择 1×–4×。
- **浏览器工作台**：拖拽或选择图片，原图与线稿并排预览，可反复调参重新生成；状态和警告提示清楚；不加载第三方前端库或 CDN 资源。
- **编号标注**：在线稿上添加“黑底白字编号圆点 + 粗体文字 + 细引线 + 目标点”，可拖动圆点或文字、单独拖动目标点，也可改字、删除、清空和调整整体字号。PNG、SVG、ICO 导出时自动合成。
- **三种导出**：全分辨率 PNG（可选透明背景）、SVG（把暗部轮廓描成矢量填充路径）和多尺寸 ICO 图标（16/24/32/48/64/128/256 px，自动方形居中）。带标注时，PNG/ICO 会合成为像素图，SVG 中的编号和标注文字保留为真正的文本对象。
- **安装后可离线使用**：处理过程不发起网络请求；上传图片和结果只保存在有上限的内存缓存中。
- **CLI 和 DSH 技能**：同一套核心引擎同时提供命令行工具和可选的 DeepSeek Harness 技能，可按请求启动工作台或直接处理图片路径。

## 四个提取预设

| 预设 | 方法 | 适合 | 默认设置 |
|---|---|---|---|
| **彩色插画 / 说明书底图**（`color_illustration`） | `minimum`，关闭真黑过滤 | 彩色插画、纯色填充的说明书底图、带可读标注的彩色线稿 | 自动放大、裁边、留白 24 px |
| **彩色渲染 / 硬表面**（`color_render`） | `minimum`，关闭真黑过滤，并启用 Canny 边缘增强 | 带柔和渐变、阴影和低对比接缝/侧键的产品渲染图 | 自动放大、**边缘增强开启**、裁边、留白 24 px |
| **清晰线稿 / 海报**（`clean_lineart`） | `skeleton` | 本身已有清晰分离线条的高分辨率图 | 线宽 2 px、彩色平滑开启、自动放大 |
| **黑白扫描 / 手写**（`black_scan`） | `minimum`，开启真黑过滤 | 黑墨线稿、扫描件、习题/手写稿、拍摄的线稿 | 强去噪、最小滤镜半径 2 px、自动放大 |

所有预设都可以在页面里继续调整：手动放大 1×–4×、最小滤镜半径 1–3、真黑过滤开关、去噪强度、skeleton 线宽 1–8、彩色区域平滑、**边缘增强**、裁掉空白边以及留白像素。

> 彩色说明书底图建议先用**彩色插画**预设；带柔和渐变的产品渲染图请用**彩色渲染**，让 Canny 边缘增强补上 `lineartization` 漏掉的低对比轮廓。干净线稿断线可试**清晰线稿**或提高放大倍数；黑白扫描/手写稿可试**黑白扫描**。

边缘增强会在放大后的亮度图上运行 Canny，只补充距离已有 lineartization 笔画几个像素之外的边段。本机用一张 300×400 的彩色鼠标渲染图实测：基础彩色预设漏掉了两个低对比侧键，**彩色渲染**预设把两个侧键的闭合轮廓补了出来。它也可能带来少量细双线或阴影边缘碎片，请放大检查预览，必要时手动关闭**边缘增强**。

## 环境要求

- Python 3.10+（本机在 Python 3.14 上验证：`lineartization` 1.7.0、OpenCV 5.1、scikit-image 0.26、Pillow 13）。
- 安装 [`requirements.txt`](requirements.txt) 中的依赖：`lineartization==1.7.0` 和 `pillow>=10.0`（会带入 NumPy、OpenCV、scikit-image）。首次安装约下载 150–200 MB 的 wheel。
- 运行时不需要浏览器扩展、模型文件、GPU 或网络连接。

## 快速开始（浏览器工作台）

在 `lineart-studio/` 目录下执行。

**Windows（PowerShell）：**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server\lineart_web_server.py --open
```

**macOS / Linux：**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python server/lineart_web_server.py --open
```

默认打开 **http://127.0.0.1:8790/**。可用 `--port` 或环境变量 `LINEART_PORT` 改端口。服务只监听回环地址，按 `Ctrl+C` 停止。

### 页面使用步骤

1. 把 PNG、JPG/JPEG、WebP 或 BMP 图片（≤ 25 MB）**拖到左侧原图区域**，或点击选择文件。页面会用当前预设自动生成一次线稿。
2. 需要时调整预设或参数，然后点击 **生成线稿**。如果已有结果后再改参数，下载按钮会先禁用，重新生成后恢复。
3. 需要编号说明时，在下方“编号标注”区域点击 **＋ 添加标注**：先点击右侧线稿上的目标位置，再点击编号圆点应放的位置，最后在对话框中输入文字。
4. 在下方列表里可改字、删除，或点 **清空标注**；拖动预览中的编号/文字可整体移动，拖动引线末端的小圆点可单独调整目标位置。**标注字号**滑杆会同步缩放已有标注。
5. 选择**导出背景**：白底或透明（透明预览显示为棋盘格）。
6. 点击 **下载 PNG** / **下载 SVG** / **下载 ICO**。

| 导出格式 | 说明 |
|---|---|
| **PNG** | 处理后的全分辨率纯黑线稿，白底或透明底；开启裁边时会裁到墨迹外接框加留白范围。编号标注直接合成为像素。 |
| **SVG** | 从线稿暗部轮廓描出的矢量填充路径（带孔洞，`fill-rule="evenodd"`），可选白底。可在排版软件中无损缩放；线稿本身是轮廓描摹，不是可编辑的中心线笔画，线稿里的原文字也不是文本对象。附加的编号和标注文字则是 `<text>` 对象。 |
| **ICO** | 自动方形居中，写入 16、24、32、48、64、128、256 px 多尺寸的 Windows 图标，可选白底或透明底。适合把线稿做成应用/功能图标；当前标注也会一并合成。 |

原图和结果只保存在服务器进程的内存缓存中（6 张原图 / 12 个结果，超出时淘汰最旧项）。服务不写盘、不记录请求内容。skeleton 模式的重任务由服务器锁串行执行；典型小图约需零点几秒到几秒。

### 编号标注的工作方式

- 每条标注由**目标点**、**编号圆点**、**文字**和一条引线组成，默认样式与常见说明书图一致：黑色编号圆点内是白色粗体数字，文字在圆点右侧，引线从文字/圆点外侧连到目标点。
- 点击 **＋ 添加标注** 后需先选目标点、再选编号圆点位置，最后输入文字。完成后，拖动编号圆点、编号或文字会整体移动；拖动目标小圆点只移动引线终点。按 `Esc` 可以取消正在进行的放置。
- 下方每个列表项显示编号、文字输入框和删除按钮；编号按顺序自动重排。标注文字最多 80 个字符，一次最多 60 条，字号 10–300 px。
- 标注保存在当前结果上，**不需要重新提取线稿**；修改标注也不会让下载按钮失效。修改提取预设/参数后重新生成会产生新的线稿画布，**原有标注会被清空**（界面会先提示）。只切换白底/透明背景不会清空标注。
- 标注文字在导出时使用本机系统字体：Windows 会优先找微软雅黑粗体等；Linux/macOS 会尝试 Noto Sans CJK、苹方、DejaVu 等。可用环境变量 `LINEART_ANNOTATION_FONT` 指向想用的字体文件。系统没有任何中文字体时，拉丁文字仍可渲染，但中文可能显示为缺字方框；SVG 在另一台机器打开时也可能因缺少字体而替换字体，导致文字宽度略有差异。

## 命令行

批量处理或 Agent 已拿到图片路径时，可以直接用 CLI：

```powershell
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.png --preset color_illustration
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.svg --preset clean_lineart
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png output.ico --preset color_illustration --transparent
.\.venv\Scripts\python.exe scripts\lineart_cli.py input.png result.png --preset black_scan --upscale 2 --json
```

常用参数：`--preset color_illustration|color_render|clean_lineart|black_scan`、`--upscale auto|1|2|3|4`、`--transparent`、`--trim` / `--no-trim`、`--padding 0-160`、`--line-width 1-8`、`--min-kernel 1-3`、`--true-black` / `--no-true-black`、`--denoise strong|normal|light|none`、`--color-smoothing` / `--no-color-smoothing`、`--edge-assist` / `--no-edge-assist`、`--simplify`（SVG 轮廓简化阈值）、`--json`。输出格式根据扩展名（`.png`、`.svg`、`.ico`）或 `--format` 决定。

编号标注需要在预览图上交互摆放，目前只在浏览器工作台里提供；CLI 仍只导出线稿本体。

## 可选：DeepSeek Harness 技能

这个目录同时是一个 DSH 技能。请注册**整个目录**（这样 `server/`、`web/`、`scripts/` 和 `.venv/` 都可用），之后可以直接说：

- “启动线稿工作台” / “启动 lineart-studio”
- “把这张彩图转成说明书黑白线稿，导出 PNG 和 SVG：`D:\path\to\image.png`”
- “用 lineart-studio 处理这张图，先看看彩色插画预设的效果”

技能会检查 `http://127.0.0.1:8790/api/config` 是否已有服务；没有则在后台启动并打开页面，有图片路径时也可以直接调用 CLI。注册方法见 [`docs/DSH_INTEGRATION.md`](docs/DSH_INTEGRATION.md)。Windows PowerShell 示例（在仓库根目录执行）：

```powershell
$skills = Join-Path $HOME '.dsh\skills'
New-Item -ItemType Directory -Force -Path $skills | Out-Null
New-Item -ItemType Junction -Path (Join-Path $skills 'lineart-studio') -Target (Resolve-Path '.\lineart-studio').Path
```

## 局限与预期

`lineartization` 是几何/形态学算法，不是语义重绘模型。在本机对说明书风格图片的实测中：

- **彩色线稿/说明书底图**：如果原图本来有干净的笔画和可读标注，输出可以非常接近人工清线稿，文字也较完整。
- **带柔和渐变的 3D 产品渲染图**：可能出现轮廓缺失、粗糙的双边缘或小字失真。提高分辨率/放大倍数能改善细线和标签清晰度，但无法恢复原图已经丢失的细节。正式说明书里通常还需要在 Word / Illustrator / Inkscape 中修描、重画或重新添加标注。
- **边缘增强也有局限**：`color_render` 能恢复侧键、接缝这类低对比边界，但可能产生细双线或阴影边缘碎片。请检查预览；如果主轮廓已经完整，就保持边缘增强关闭。
- **很小的文字或低分辨率原图**：纯几何算法可能无法恢复，请尽量使用高分辨率原图或后期重新标注。
- **SVG** 的线稿本体是对二值线稿的轮廓描摹：所有细节都会变成填充路径，不保留彩色，线稿中原有的文字也不能当作文本编辑。它适合在排版软件里缩放使用，不适合像手绘矢量稿一样逐笔编辑；只有后加的编号标注会作为 `<text>` 元素导出。
- **ICO** 是用当前线稿结果放入方形画布生成的。细节很多或很宽的说明书线稿做图标会比较杂乱，建议先裁剪或简化。
- **编号标注**是事后叠加的说明层，不会改变底图线条；它不能自动识别按键名称或自动寻找目标点，需要你自己指定位置和文字。标注的字号和引线长度是自动计算的，极长文字或靠近边缘的圆点可能超出画布，导出前请在预览中检查并拖动调整。
- 浏览器页面目前是简体中文；核心库、CLI 和英文 README 可独立使用。

导出前请务必放大检查预览。未公开或敏感的产品图片请使用本地工作台处理，不要附到公开 issue 中。

## 测试与验证

在 `lineart-studio/` 目录（安装依赖后）：

```bash
python -m unittest discover -v -s tests
```

在仓库根目录：

```bash
python -m pip install -r lineart-studio/requirements.txt
python -m unittest discover -v -s lineart-studio/tests
```

测试只使用代码生成的合成图片（不使用真实产品图），覆盖核心预设、放大/裁边、PNG/SVG/ICO 输出、编号标注校验与合成、带标注的导出接口、上传校验、完整的上传 → 处理 → 下载 HTTP 流程、错误 Origin/Host 拒绝以及页面安全响应头。GitHub Actions 会在 Ubuntu 和 Windows 上运行；Ubuntu 任务会额外安装 OpenCV 运行库。

## 贡献、安全与许可证

- [CONTRIBUTING.md](CONTRIBUTING.md) — 新增预设/测试与隐私规则。
- [SECURITY.md](SECURITY.md) — 本地边界、内存图片处理和问题汇报方式。
- [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) — 依赖许可（lineartization、OpenCV、scikit-image、Pillow 等）。

本工具原创代码采用 **MIT License**，见 [LICENSE](LICENSE)。
