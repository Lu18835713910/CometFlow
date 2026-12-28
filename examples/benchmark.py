"""Recompute the published phantom metrics in a fresh process."""

import tempfile
from pathlib import Path

import cv2 as cv
import numpy as np
import psutil

from cometflow.motion import blur, measure
from cometflow.photometry import translate
from cometflow.pipeline import run
from cometflow.simulation import generate


def main():
    cv.setNumThreads(2)
    rng = np.random.default_rng(58)
    a = blur(rng.normal(size=(288, 416)).astype("f"), 2)
    a /= a.std()
    for snr in [5, 1, 0.2, 0]:
        imgs = [
            snr * z + rng.normal(size=a.shape)
            for z in (a, translate(a, [3.5, -2.25])) * 2
        ]
        _, ls = measure(*imgs, [24, 24, 360, 240])
        err = [np.hypot(t["dx"] - 3.5, t["dy"] + 2.25) for t in ls if t["accepted"]]
        print("texture", snr, len(err), np.percentile(err, [50, 95]) if err else None)
    for noise in (3, 30, 100):
        with tempfile.TemporaryDirectory() as d:
            p = generate(Path(d) / "sim", noise)
            report = run(p, p.parent / "result")
            print(
                "noise",
                noise,
                "seconds",
                report["seconds"],
                "unsupported",
                report["unsupported_fraction"],
                "edge",
                report["outside_fraction"],
            )
            for ch, ls in report["motion"].items():
                dx, dy = (4, -3) if ch == "R" else (-3, 4)
                err = [
                    np.hypot(
                        t["dx"] - dx * np.sign(t["y"] - 144),
                        t["dy"] - dy * np.sign(t["y"] - 144),
                    )
                    for t in ls
                    if t["accepted"]
                ]
                print(
                    ch,
                    len(err),
                    np.percentile(err, [50, 95]) if err else None,
                    report["decisions"][ch],
                )
    print(
        "peak working set bytes",
        getattr(psutil.Process().memory_info(), "peak_wset", "NOT_MEASURED"),
    )


if __name__ == "__main__":
    main()
