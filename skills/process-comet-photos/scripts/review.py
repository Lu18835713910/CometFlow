"""Read one CometFlow stack report locally. No dependencies or file discovery."""

import argparse
import json
import math
import sys
from pathlib import Path


def require(condition):
    if not condition:
        raise ValueError("invalid stack report")


def number(value):
    require(type(value) in (int, float) and math.isfinite(value))
    return value


def index(value):
    require(type(value) is int and value >= 0)
    return value


def flag(value):
    require(type(value) is bool)
    return value


def summarize(report, lang="zh"):
    def tr(zh, en):
        return en if lang == "en" else zh

    frames = report["frames"]
    ref = report["reference"]
    decisions, motion = report["decisions"], report["motion"]
    require(all(isinstance(v, dict) for v in (frames, decisions, motion)))
    require(set(frames) in (set("L"), set("RGB"), set("LRGB")))
    require(ref in frames and decisions.keys() == motion.keys())
    require(not decisions or set(decisions) == set(frames) - {ref})
    low = number(report["unsupported_fraction"])
    edge = number(report["outside_fraction"])
    require(0 <= edge <= low <= 1)
    lines = [
        f"{tr('参考通道', 'Reference')}  {ref}",
        f"COUNT < 2  {low:.2%}  ·  AVAILABLE < 2  {edge:.2%}  "
        + tr("（后者已包含在前者中）", "(second is included in first)"),
    ]
    seen = set()
    for band, rows in frames.items():
        require(isinstance(rows, list) and rows)
        unstable = []
        total = 0.0
        for row in rows:
            i = index(row["id"])
            require(i not in seen)
            seen.add(i)
            require(0 <= number(row["masked"]) <= 1 and number(row["seconds"]) > 0)
            total += row["seconds"]
            if not flag(row["stable"]):
                unstable.append(str(i))
        peak = max(rows, key=lambda row: row["masked"])
        lines.append(
            f"{band}  {len(rows)} {tr('帧', 'frames')}  {total:g} s  ·  "
            f"{tr('最大遮罩占比', 'Max mask')} {peak['masked']:.2%} (id {peak['id']})  ·  "
            f"{tr('中心不稳定 id', 'Unstable centre IDs')} {', '.join(unstable) or '—'}"
        )
        if band not in motion:
            continue
        tiles = motion[band]
        require(isinstance(tiles, list))
        passed = sum(flag(t["accepted"]) for t in tiles)
        used = index(decisions[band]["used_pixels"])
        gain = decisions[band]["gain"]
        delta = (
            tr("样本不足", "insufficient support")
            if gain is None
            else f"{number(gain):+.4f}"
        )
        status = (
            tr("回退", "fallback") if not used else tr("局部采用", "applied locally")
        )
        lines.append(
            f"  {tr('局部通过', 'Passed tiles')} {passed}/{len(tiles)}  ·  "
            f"Δr {delta}  ·  {status} ({used} px)"
        )
    if not motion:
        lines.append(tr("未记录跨通道补偿。", "No inter-band correction recorded."))
    lines.append(
        tr(
            "按计划中的零基 id 抽查原帧。仍需核对覆盖图与原像素局部。",
            "Inspect zero-based plan IDs, coverage maps and native crops before judging quality.",
        )
    )
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--lang", choices=("zh", "en"), default="zh")
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        print(
            summarize(
                json.loads(args.report.read_text(encoding="utf-8-sig")), args.lang
            )
        )
    except (OSError, KeyError, TypeError, ValueError, OverflowError, RecursionError):
        print(
            "需要可读、完整的 stack 报告，单图 render 报告不适用。"
            if args.lang == "zh"
            else "Expected a readable, complete stack report. Single-image render reports are unsupported."
        )
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
