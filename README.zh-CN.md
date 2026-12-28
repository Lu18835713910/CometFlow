# CometFlow · 彗星摄影处理工具

[English](README.md) · [参数和输出](docs/guide.md) · [实测与局限](docs/validation.md) · [摄影 Skill](skills/process-comet-photos/SKILL.md)

把同一晚的 FITS 曝光分别按恒星、彗头对齐。先看标准积分，再决定是否采用局部二维彗尾补偿。输出包含曝光支持数、星层、两组交错积分、候选位移和实际混合比例，方便定位哪一段尾束值得保留。

**0.1.0a1 为实验性预发行版。** 本次开发依据 Leonard 项目此前的处理记录和代码片段。原盘离线，尚未完成 Leonard 十夜原片回归。现有证据来自合成序列和公开观测的强度平面。建议从裁片开始，保留无补偿对照。

![C/2023 A3 真实强度平面对照](docs/intensity.png)

2024 年 10 月 23 日的 C/2023 A3。左侧为公开强度平面按 0–65535 线性显示，右侧使用相同尺度的 asinh 拉伸。星迹仍在，这张图只检验亮度显示。改编自 Arnaut、Wöhler、Halder、Ahuja、Ganesh 和 Bhatt 的 [Zenodo 数据](https://doi.org/10.5281/zenodo.18156295)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。[来源与改动](NOTICE.md)

## 第一次运行

下载 Release 的源代码并解压，在项目根目录使用 Python 3.11 或更新版本。以下为 Windows PowerShell 命令。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\cometflow.exe demo first-light
```

打开 first-light/result 里的 before.png、photo.png 和 report.json。演示使用 24 帧人工测试信号，便于观察两股不同方向的尾束错位，不能当作实拍证据。后续示例假定环境已激活，也可以沿用上面的可执行文件路径。

## 处理自己的观测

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

## 使用摄影 Skill

将仓库中的 skills/process-comet-photos 整个文件夹复制到 `~/.codex/skills/` 下，重新开启会话。Skill 也可独立指导其他工具。

> $process-comet-photos 只读检查本夜曝光。先用小裁片比较彗头系积分和尾束补偿，分开说明星点污染、颜色差异和真实位移。不要上传数据。

代码及原创说明使用 [MIT](LICENSE)。图示有[独立许可](NOTICE.md)。请勿在公开问题中附上私人路径、原始头信息或未经许可的原片。
