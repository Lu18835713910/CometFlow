"""Commands for composing a local plan and running it."""

import argparse
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

import cv2 as cv
from astropy.io import fits

from .pipeline import run


def init(folder, plan, registered=False, track=None, boxes=None):
    files = sorted(
        p for p in folder.iterdir() if p.suffix.lower() in {".fit", ".fts", ".fits"}
    )
    if not files:
        raise ValueError("no FITS lights found")
    import os

    rows = []
    for p in files:
        h = fits.getheader(p)
        rows.append(
            (
                datetime.fromisoformat(h["DATE-OBS"].rstrip("Z"))
                + timedelta(seconds=float(h["EXPTIME"]) / 2),
                {
                    "file": os.path.relpath(p, plan.parent),
                    "head": None,
                    "filter": h.get("FILTER", "L"),
                    "use": True,
                },
            )
        )
    rows.sort(key=lambda z: z[0])
    if track and (not registered or rows[-1][0] == rows[0][0]):
        raise ValueError(
            "two-point track needs --registered and distinct exposure midpoints"
        )
    for t, row in rows:
        if registered:
            row["star_shift"] = [0, 0]
        if track:
            f = (t - rows[0][0]) / (rows[-1][0] - rows[0][0])
            row["head"] = [
                round(a + (b - a) * f, 4) for a, b in zip(track[:2], track[2:])
            ]
    cfg = {"sky": boxes or [], "frames": [r for dt, r in rows]}
    with plan.open("x", encoding="utf8") as f:
        json.dump(cfg, f, indent=2)
    print(
        "Review sky boxes, heads and filter names. Colour needs one common star grid."
    )


def main():
    parser = argparse.ArgumentParser(
        description="CPU comet processing from a reviewed JSON plan"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("render", help="stretch one intensity plane")
    p.add_argument("input", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--plane", type=int)
    p.add_argument("--white", type=float)
    p.add_argument("--strength", type=float, default=12)
    for name in ["init", "stack", "demo"]:
        p = sub.add_parser(name)
        if name == "init":
            p.add_argument(
                "--registered",
                action="store_true",
                help="all frames already share a star grid",
            )
            p.add_argument(
                "--track", type=float, nargs=4, metavar=("X0", "Y0", "X1", "Y1")
            )
            p.add_argument(
                "--sky",
                type=int,
                action="append",
                nargs=4,
                metavar=("X", "Y", "W", "H"),
            )
        if name != "demo":
            p.add_argument(
                "input",
                type=Path,
                help="FITS lights folder" if name == "init" else "plan.json",
            )
        p.add_argument(
            "output",
            type=Path,
            help="new plan file" if name == "init" else "new directory",
        )
    cv.setNumThreads(2)
    args = parser.parse_args()
    try:
        if args.command == "render":
            from .pipeline import render

            print(
                render(args.input, args.output, args.plane, args.white, args.strength)
            )
            return
        if args.command == "init":
            return init(args.input, args.output, args.registered, args.track, args.sky)
        if args.command == "demo":
            from .simulation import generate

            plan = generate(args.output)
            out = args.output / "result"
        else:
            plan = args.input
            out = args.output
        r = run(plan, out)
        print(
            f"{out} | {r['seconds']:.2f}s | masked (<2 samples) {r['unsupported_fraction']:.1%}"
        )
        for c, logs in r["motion"].items():
            print(
                c,
                sum(t["accepted"] for t in logs),
                "of",
                len(logs),
                "candidate tiles passed",
                r["decisions"][c],
            )
    except (ValueError, TypeError, OSError, KeyError, IndexError, cv.error) as ex:
        parser.error(str(ex))


if __name__ == "__main__":
    sys.exit(main())
