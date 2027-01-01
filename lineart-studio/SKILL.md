---
name: lineart-studio
description: 把彩色图片转换成说明书用黑白线稿的本地工具（基于 lineartization + OpenCV/Pillow）。提供可拖拽图片、实时预览、添加编号圆点/引线/文字标注并导出 PNG、SVG 和多尺寸 ICO 的浏览器工作台，也提供命令行；也可按请求启动、打开或停止本地线稿工作台。Use when the user asks to turn a color image or illustration into black-and-white line art for a manual, add numbered callout annotations, extract line art, export line-art PNG/SVG/ICO, or start/open the Line Art Studio workbench.
whenToUse: 用户说“启动线稿工作台”“把彩图转成说明书线稿”“提取黑白线稿”“给说明书线稿加编号标注”“线稿工作台”“启动 lineart-studio”“导出手册线稿 PNG/SVG/ICO”等时使用。
---

# 线稿工作台（Line Art Studio）

把彩色插画、说明书底图或扫描稿转换为黑白线稿。核心是 MIT 开源的 `lineartization 1.7.0`（纯 Python + OpenCV + scikit-image，不需要模型、不需要联网）；本工具增加了浏览器工作台、预设、自动放大、裁边、编号标注、SVG 轮廓矢量和 ICO 图标导出。

**先选路径**：
- 用户想**拖图片、看预览、试预设、自己下载** → 启动浏览器工作台（默认 `http://127.0.0.1:8790/`）。
- 用户给了**本地图片路径并希望直接产出文件** → 用 CLI，生成后查看输出并用 `present` 交付。
- 用户只是问“能不能做/怎么做” → 先简短说明能力与边界，不要无故启动服务。

## 启动 / 打开浏览器工作台

1. **先检查是否已经运行**：请求 `http://127.0.0.1:8790/api/config`。如果返回包含 `version`、`presets`、`default_preset` 的 JSON，说明已在运行：直接打开 `http://127.0.0.1:8790/`（Windows 可用 `Start-Process 'http://127.0.0.1:8790/'`，macOS 用 `open`，Linux 用 `xdg-open`），不要重复启动。
2. **未运行**：在**本技能目录**（含 `server/`、`scripts/`、`web/`、`.venv/`）用后台任务启动，避免阻塞对话：

```powershell
# Windows；在技能目录内运行
$py = Join-Path (Get-Location) '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $py)) { $py = 'python' }
& $py 'server\lineart_web_server.py' --port 8790 --open
```

macOS / Linux 使用 `.venv/bin/python server/lineart_web_server.py --port 8790 --open`。
3. 轮询 `http://127.0.0.1:8790/api/config`，就绪后简短告诉用户：页面地址、如何使用（把图片拖到左侧，查看预览，需要时添加编号标注，再下载 PNG/SVG/ICO）。如果端口被其他程序占用，不要杀对方；换一个空闲端口（例如 8791）并告诉用户新地址。
4. 如果 `.venv` 不存在，先安装依赖（首次约 150–200 MB）：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

5. 只有在用户明确要求停止时，才停止监听该端口的 `lineart_web_server.py` 进程；不要停止其他 Python 或 DSH 进程。

## 用 CLI 直接转换

在技能目录内执行（Windows 用 `.venv\Scripts\python.exe`，macOS/Linux 用 `.venv/bin/python`）：

```powershell
.\.venv\Scripts\python.exe scripts\lineart_cli.py <输入图片> <输出文件> --preset color_illustration
```

- 输出扩展名决定格式：`.png`、`.svg`、`.ico`；
- 透明背景：`--transparent`（PNG/SVG/ICO 都支持）；
- 常用自定义：`--upscale auto|1|2|3|4`、`--trim` / `--no-trim`、`--padding 0-160`、`--line-width 1-8`、`--min-kernel 1-3`、`--true-black` / `--no-true-black`、`--denoise strong|normal|light|none`、`--color-smoothing` / `--no-color-smoothing`、`--edge-assist` / `--no-edge-assist`、`--simplify`；
- 需要机器可读结果时加 `--json`（返回输出路径、尺寸、放大倍数、耗时、警告等）。

**不要覆盖用户的原始图片**；除非用户明确指定输出路径，否则输出到输入文件旁边并加上清晰后缀。生成后应实际打开预览/检查文件存在与尺寸，再向用户报告结果；如有 warning 要转述并建议换预设。

## 预设怎么选

| 预设 | 适合 | 关键特征 |
|---|---|---|
| `color_illustration`（彩色插画 / 说明书底图） | 彩色插画、带色块和文字标注的说明书底图 | `minimum`，关闭真黑过滤，默认自动放大、裁边 |
| `color_render`（彩色渲染 / 硬表面） | 带柔和渐变、阴影和低对比接缝/侧键的产品渲染图 | `minimum`，关闭真黑过滤，**默认开启 Canny 边缘增强** |
| `clean_lineart`（清晰线稿 / 海报） | 本身已有清晰线条的高分辨率图 | `skeleton`，线宽 2，彩色平滑 |
| `black_scan`（黑白扫描 / 手写） | 黑墨线稿、扫描/手写稿 | `minimum`，开启真黑过滤，强去噪 |

建议先用 `color_illustration` 或按原图类型选预设；若线条断裂/缺失可换预设或提高 `--upscale`。对带柔和渐变/阴影的彩色产品渲染图（例如低对比侧键或接缝容易漏线），优先用 `color_render`：它在 lineartization 结果上补充 Canny 弱边缘，同时只添加远离已有笔画的边段。若用户反馈“侧键/接缝/某处轮廓缺失”，可切换 `color_render` 或手动勾选/传入 `edge_assist`；它也可能添加细双线或阴影碎片，要检查预览。纯几何算法仍可能使小字失真；提高分辨率能改善但不能凭空恢复细节。正式说明书可能需要人工修描/重新添加标注。

## 编号标注（浏览器工作台）

当用户要做说明书里的“编号圆点 + 引线 + 目标点 + 文字”标注时，使用工作台的 **编号标注** 区域，而不是把标注写进原图：

- 先生成线稿，再点 **＋ 添加标注**；在右侧预览上先点目标位置，再点编号圆点应放的位置，最后在弹出的对话框中输入文字并确认。
- 样式是黑底白字编号圆点、圆点右侧的黑色粗体文字、细引线和目标点；拖动编号或文字可整体移动，拖动目标小圆点只移动引线终点。列表里可改字、删除，**清空标注**会移除全部；**标注字号**滑杆会同步缩放全部已有标注。
- 每条标注属于当前线稿结果；改提取参数后重新生成会清空标注，只切换白底/透明不会清空。**样式和位置仍需用户自己判断**，工具不会自动识别按键或文字。
- 限制：最多 60 条标注、每条文字最多 80 个字符、字号 10–300 px。标注使用本机系统字体（Windows 优先微软雅黑粗体）；没有中文字体的机器可用环境变量 `LINEART_ANNOTATION_FONT` 指向字体文件。
- 下载 PNG/SVG/ICO 时会自动合成标注：PNG/ICO 为像素合成，SVG 中编号和标注文字是可编辑的 `<text>`，线稿本身仍是轮廓路径。请求由 `POST /api/export` 完成（旧的结果 GET 接口只用于预览/兼容）。
- 编号标注需要在预览上交互摆放，目前只在浏览器工作台提供；`lineart_cli.py` 只导出线稿本体。

## 导出要点

- **PNG**：全分辨率纯黑线稿（白底或透明底），适合直接放入 Word；当前编号标注会直接合成为像素。
- **SVG**：线稿本体是从暗部轮廓描摹出的填充矢量路径（带孔洞，`evenodd`），适合缩放排版；不是可编辑的中心线笔画，线稿中的原文字也不是文本对象。**后加的编号和标注文字是 `<text>` 对象**。
- **ICO**：自动方形居中，包含 16/24/32/48/64/128/256 px；细节过多的线稿直接做图标可能杂乱，必要时先裁剪或换图；当前标注也会一并合成。
- 裁边（trim）会去掉墨迹周围空白再按 `padding` 留白；透明背景只影响导出编码，不改变线稿本身。

## 边界与安全

- 本工具只在本地运行：工作台服务只监听 `127.0.0.1`，图片与结果只在内存中，不写盘、不打日志、不发起外部请求。不要把它绑定到公网。
- 处理未公开产品图时，避免把图片上传到第三方服务或附到公开 issue；浏览器页只适合在可信的本机环境打开。
- 不要宣称自动结果与手绘说明书线稿完全一致。先看实际预览；对极小文字、照片级渐变、低分辨率输入要如实说明局限。
- 本技能目录必须包含 `server/`、`scripts/`、`web/` 和可用的依赖环境；如果只有 `SKILL.md`，不要假装能够启动或处理，提示用户参考 `docs/DSH_INTEGRATION.md` 完成安装。
