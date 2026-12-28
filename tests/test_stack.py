import json

import cv2 as cv
import numpy as np
import pytest
import tifffile
from astropy.io import fits

from cometflow.cli import init
from cometflow.motion import apply_field, blur, measure
from cometflow.photometry import (
    calibrate,
    center,
    extract,
    integrate,
    register,
    restore,
    sky,
    translate,
)
from cometflow.pipeline import render, run
from cometflow.simulation import generate


def test_calibration():
    a = np.arange(100).reshape(10, 10).astype(float)
    f = np.linspace(0.8, 1.2, 100).reshape(a.shape)
    assert np.allclose(calibrate(a * f + 12, bias=10, dark=2, flat=f), a, atol=0.0001)
    for bad in [np.zeros_like(a), np.full_like(a, np.nan), np.ones((2, 2))]:
        with pytest.raises(ValueError):
            calibrate(a, flat=bad)


def test_sky_and_stack():
    y, x = np.indices((100, 100))
    a = 40 + 2 * x + y
    v, _ = sky(a, [[x, y, 10, 10] for x in [0, 80] for y in [0, 80]])
    assert abs(v).max() < 0.0001
    m, n = integrate(
        np.float32([[[1, -3]], [[1, -3]], [[1, np.nan]], [[101, -3]]]), [1] * 4
    )
    assert n.tolist() == [[3, 3]] and m.tolist() == [[1, -3]]


def test_clipped_head():
    y, x = np.indices((81, 81))
    a = np.float32(
        np.minimum(200, 300 * np.exp(-((x - 41.2) ** 2 + (y - 38.6) ** 2) / 40))
    )
    xy, stable = center(a, [40, 40])
    assert stable and np.linalg.norm(xy - [41.2, 38.6]) < 0.5
    with pytest.raises(ValueError):
        center(a, [0, 0])


def test_stars():
    a = np.zeros((150, 150), "f")
    for y, x in [
        (40, 38),
        (66, 75),
        (42, 95),
        (130, 50),
        (90, 115),
        (101, 72),
        (87, 40),
        (24, 14),
    ]:
        a[y, x] = 5000
    a = blur(a, 1.65)
    assert np.allclose(register(translate(a, [5, -2]), a), [-5, 2])
    s, m = extract(a, [38, 40], 1, 1.65)
    assert m[66, 75] and not m[40, 38] and not m[65, 15]
    b = restore(s, 1.65, 2)
    assert b[66, 75] > s[66, 75] and np.all(b <= s * 1.35)
    with pytest.raises(ValueError):
        register(a * 0, a)


def test_known_offset():
    rng = np.random.default_rng(34)
    a = blur(rng.normal(size=(192, 240)).astype("f"), 2)
    b = translate(a, [3.5, -2.25])
    f, ls = measure(
        a,
        b,
        a + 0.01 * rng.normal(size=a.shape),
        b + 0.01 * rng.normal(size=b.shape),
        [20, 20, 192, 144],
    )
    assert sum(t["accepted"] for t in ls) > 15
    assert np.max(abs(np.median(f[f[:, :, 2] > 0.6, :2], 0) - [3.5, -2.25])) < 0.25
    z = apply_field(b, f)
    assert np.mean(abs(z - a)) < np.mean(abs(b - a))
    assert np.array_equal(z[:20], b[:20])
    f, _ = measure(a, b, a, a, [20, 20, 192, 144])
    assert not f.any()


def test_noise_rejection():
    rng = np.random.default_rng(4)
    f, _ = measure(*rng.normal(size=(4, 180, 180)), [10, 10, 160, 160])
    assert not f.any()


def test_complete(tmp_path):
    plan = generate(tmp_path / "series")
    out = tmp_path / "out"
    r = run(plan, out)
    assert all(d["used_pixels"] > 100 for d in r["decisions"].values())
    a = tifffile.imread(out / "photo.tif")
    b = cv.imdecode(np.fromfile(out / "photo.png", np.uint8), -1)
    assert a.dtype == np.uint16 and np.array_equal(a, b[:, :, ::-1])
    assert (out / "before.png").exists()
    with fits.open(out / "G.fits", memmap=False) as hd:
        assert (
            hd["stars"].data[134, 144] < 0.1
        )  # moving knot previously leaked into star layer
    for ch, (dx, dy) in {"R": (4, -3), "B": (-3, 4)}.items():
        errors = [
            np.hypot(
                q["dx"] - dx * np.sign(q["y"] - 144),
                q["dy"] - dy * np.sign(q["y"] - 144),
            )
            for q in r["motion"][ch]
            if q["accepted"]
        ]
        assert len(errors) >= 8 and np.median(errors) < 0.5
    with fits.open(out / "R.fits") as f:
        assert all(h.verify_checksum() == 1 for h in f)
        assert np.all(f["COUNT"].data <= 8)
    with pytest.raises(FileExistsError):
        run(plan, out)
    init(plan.parent, tmp_path / "draft.json")
    assert len(json.loads((tmp_path / "draft.json").read_text())["frames"]) == 24


def test_invalid_and_mono(tmp_path):
    p = generate(tmp_path / "in")
    cfg = json.loads(p.read_text())
    frames = cfg["frames"]
    for rows in [frames[:3], frames[:8] * 2, frames[:16]]:
        p.write_text(json.dumps(dict(cfg, frames=rows)))
        with pytest.raises(ValueError):
            run(p, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()
    cfg["frames"] = [dict(f, filter="L") for f in frames[:8]]
    cfg.update(crop=[0, 0, 410, 282], denoise=0.2, star_sigma=1.6, rl=1, refine=True)
    cfg["sky"] = [[5, 5, 32, 28]]
    p.write_text(json.dumps(cfg))
    run(p, tmp_path / "mono")
    assert tifffile.imread(tmp_path / "mono/photo.tif").shape == (282, 410)


def test_plane(tmp_path):
    f = tmp_path / "in.fits"
    fits.writeto(f, np.ones((2, 128, 128), "f"))
    with pytest.raises(ValueError):
        render(f, tmp_path / "bad")
    render(f, tmp_path / "yes", 0, 1)
    assert tifffile.imread(tmp_path / "yes/photo.tif").shape == (128, 128)
