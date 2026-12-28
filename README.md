![CometFlow · 伦纳德彗星实拍，2021 年 12 月 25 日 UTC](docs/leonard.jpg)

**简体中文**　/　[English](README.en.md)　 ·　[技能说明](skills/process-comet-photos/SKILL.md)　 ·　[实战诊断表](skills/process-comet-photos/references/field-notes.md)　 ·　[下载](https://github.com/Lu18835713910/CometFlow/releases)

# CometFlow · 彗星摄影后期

**一条彗尾分出了青紫两道边，是滤镜拍摄有时差，还是尾束真的分叉了？**

CometFlow 把伦纳德彗星十夜后期中的判断方法整理成一个能直接对话的 **Agent Skill**。从手头的照片、FITS 曝光或叠加报告出发，找出最值得检查的位置，做一次有对照的试验，再决定哪些处理值得保留。

> 封面取自本项目 2021 年 12 月 25 日的 C/2021 A1 (LEONARD) 实拍作品。仅用于展示摄影项目，未用下方 CLI 重制。[图片授权与来源](NOTICE.md)

## 先用 Skill，不必安装处理软件

1. [下载源码](https://github.com/Lu18835713910/CometFlow/archive/refs/heads/main.zip)并解压。把 [process-comet-photos](skills/process-comet-photos) 整个文件夹放到 `~/.agents/skills/` 下。若已装过同名 Skill，原位更新，避免重复安装。
2. 确认 `~/.agents/skills/process-comet-photos/SKILL.md` 存在。Windows 的 `~` 表示用户主目录。重新打开 Codex 会话。[官方安装说明](https://learn.chatgpt.com/docs/build-skills)
3. 打开观测目录，按已有资料选择一句开始。查看成片即可做初步审片，数值处理需要本机具备相应工具。

| 手头的资料 | 可以直接对 Codex 说 |
|---|---|
| 只有成片 | `$process-comet-photos 看看彗头左上方亮星旁的暗斑。先描述看得见的现象，再说还需哪些数据才能判断原因。` |
| 同一夜的 FITS | `$process-comet-photos 只读检查这个目录。先分滤镜核对时间和饱和，再选一段有分叉的尾束，用同一裁片比较只做配准和只降色度。保留原图。` |
| 已有叠加结果 | `$process-comet-photos 检查 trial 的报告和贡献数。哪些窗口匹配了，哪些真正用了补偿？告诉我先放大看哪里。` |

**语言切换**　默认使用简体中文。直接说 `切换英文` 或 `English please`，再说 `切回中文` 即可。当前会话沿用选择，文件名、参数和 FITS 字段保持原样。[英文工作流](skills/process-comet-photos/references/english.md)

## 什么时候该退回原版？

- **彗尾彩边**　先看同一滤镜的前后时段，再对照不同滤镜。细直尾丝缺少可辨认的亮结，沿尾位移即使相关性高也可能不可靠。
- **亮星暗洞**　查遮罩前后的曝光贡献数。如果暗洞处没有足够的有效像素，只能说明那里缺少证据。
- **背景干净了，尾束却变软**　用相同黑白点比较全时段与短时段、降噪前后的原像素裁片。可重复的弱信号消失时优先回退。

[十夜复盘与故障排查](skills/process-comet-photos/references/field-notes.md) 记录了为什么 21 日上边缘与 24 日扭结要作不同选择，以及为什么不能直接套用 25 日的中心修正。

## 可选的 Python 处理工具

把同一晚的 FITS 曝光分别按恒星、彗头对齐。先看标准积分，再决定是否采用局部二维彗尾补偿。输出包含曝光支持数、星层、两组交错积分、候选位移和实际混合比例，方便定位哪一段尾束值得保留。

**CLI 0.1.0a1 为实验性预发行版。** 本次开发依据 Leonard 项目此前的处理记录和代码片段。尚未完成 Leonard 十夜原片回归。现有证据来自合成序列和公开观测的强度平面。建议从裁片开始，保留无补偿对照。

### 跑一次示例

下载 Release 的源代码并解压，在项目根目录使用 Python 3.11 或更新版本。以下为 Windows PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\cometflow.exe demo first-light
```

打开 first-light/result 里的 before.png、photo.png 和 report.json。演示使用 24 帧人工测试信号，便于观察两股不同方向的尾束错位，不能当作实拍证据。后续示例假定环境已激活，也可以沿用上面的可执行文件路径。

### 处理自己的观测

单幅可先运行 `cometflow render image.fits view`。若是多平面数据，查阅仪器文档后用 `--plane` 指定强度层。建议先在 Siril 等工具内完成复杂配准、去马赛克与格式转换，导出线性单色 FITS。

同一晚每个滤镜至少 4 帧。支持 L、RGB 和 LRGB。颜色重建要求同一星场坐标。请把下方数字换成自己的测量值。

```sh
cometflow init lights plan.json --registered --track 210 530 312 572 --sky 20 20 60 60
cometflow stack plan.json control
```

1. lights 只放亮场。已对齐恒星才能使用 --registered。四个跟踪数字依次代表时间最早和最晚两张的彗头 x、y。程序按曝光中点线性插值。首行在上，坐标从零开始。逐帧检查 plan.json 中的彗头和滤镜，跳过曝光用 `"use": false`。
2. --sky 表示左上角 x、y 和宽、高。所有帧中都要避开彗发、微弱尾端和亮星。一个框扣常数，四个以上非共线框可拟合平面。已校准数据不重复扣除校准场。
3. 检查 control。需要跨滤镜配准时，按输出坐标在 JSON 顶层加入例如 `"tail": [120, 60, 240, 340]`，运行 `cometflow stack plan.json candidate`。所有输出位置必须是新目录。
4. 对照 candidate 中的 before.png 和 photo.png，检查 100% 原像素和 200% 最近邻局部。报告中的 accepted 为局部筛选结果，decisions 才记录最终使用范围。检查各通道 FITS 的 COUNT、AVAILABLE、FLOW 和两组 HALF。样本不足处的显示估计不适合测量。遇到真实波段差异、星翼暗洞、色边或形态变化时优先回退。

[完整参数表与 Python 调用](docs/guide.md) · [验证口径及失败案例](docs/validation.md)

### 只读审片摘要

在仓库根目录运行，报告路径可换成自己的 `stack` 输出。脚本只用 Python 标准库，不读取报告内的路径。默认中文，末尾加 `--lang en` 切换英文。

```sh
python -B skills/process-comet-photos/scripts/review.py first-light/result/report.json
```

它按通道列出曝光、中心不稳的帧、最大遮罩占比、局部匹配与最终采用范围。结合原像素裁片做判断。单图 `render` 没有逐帧数据，不能用于这项检查。

### 公开观测的显示示例

![C/2023 A3 真实强度平面对照](docs/intensity.png)

2024 年 10 月 23 日的 C/2023 A3。左侧为公开强度平面按 0–65535 线性显示，右侧使用相同尺度的 asinh 拉伸。星迹仍在，这张图只检验亮度显示。改编自 Arnaut、Wöhler、Halder、Ahuja、Ganesh 和 Bhatt 的 [Zenodo 数据](https://doi.org/10.5281/zenodo.18156295)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[来源与改动](NOTICE.md)

## 许可与反馈

[版本记录](CHANGELOG.md) · 代码及原创说明使用 [MIT](LICENSE)。封面摄影保留版权，公开观测示例另有[图示许可](NOTICE.md)。反馈问题时请使用合成复现或汇总结果，移除私人路径、头信息和未授权的原片。
