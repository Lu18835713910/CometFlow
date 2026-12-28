"""Seeded phantom for tests only. Never imported by the photographic stacker."""

import json
from pathlib import Path

import numpy as np
from astropy.io import fits


def generate(folder, noise=3.0, seed=17):
    folder = Path(folder)
    folder.mkdir(exist_ok=False)
    rng = np.random.default_rng(seed)
    y, x = np.indices((288, 416), dtype="f")
    field = x * 0
    for i, j in rng.uniform([8, 8], [406, 278], (46, 2)):
        field += rng.uniform(160, 1250) * np.exp(-((x - i) ** 2 + (y - j) ** 2) / 4.8)
    rows = []
    for k in range(24):
        ch = "RGB"[k // 8]
        hx, hy = 53 + k * 0.65, 145 + k * 1.7
        dx, dy = {"G": (0, 0), "R": (4, -3), "B": (-3, 4)}[ch]
        head = np.hypot(x - hx, y - hy)
        a = 1100 * np.exp(-head / 9)
        for side in [-1, 1]:
            t = x - hx - 80 - dx * side
            v = y - hy - side * (30 + 0.118 * t) - dy * side
            tail = (118 + 53 * np.cos(t / 7) + 20 * np.sin(t / 3)) * np.exp(
                -(((v - 4 * np.sin(t / 16)) / 4) ** 2)
            )
            a += tail * np.clip((t + 61) / 55, 0, 1) * np.clip((315 - t) / 105, 0, 1)
        z = a + field + 600 + 0.04 * x + rng.normal(0, noise, x.shape)
        p = folder / f"synthetic_{k:02}.fits"
        h = fits.Header(
            {
                "OBJECT": "TEST PHANTOM",
                "FILTER": ch,
                "DATE-OBS": f"2000-01-01T00:{k:02}:00",
                "EXPTIME": 60.0,
            }
        )
        fits.writeto(p, np.float32(z), h)
        rows.append({"file": p.name, "head": [hx, hy], "star_shift": [0, 0]})
    cfg = {
        "frames": rows,
        "sky": [[5, 5, 40, 32], [350, 5, 46, 32], [5, 244, 32, 38], [354, 254, 48, 30]],
        "anchor": [64, 144],
        "tail": [100, 40, 288, 208],
        "limit": 8,
        "tile": 48,
    }
    p = folder / "plan.json"
    p.write_text(json.dumps(cfg, indent=2), encoding="utf8")
    return p
