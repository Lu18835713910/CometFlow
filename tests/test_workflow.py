import json

import numpy as np
import pytest
from astropy.io import fits

from cometflow.cli import init
from cometflow.pipeline import run
from cometflow.simulation import generate


def test_endpoint_and_time_guard(tmp_path):
    p = generate(tmp_path / "in")
    plan = tmp_path / "draft.json"
    init(p.parent, plan, True, [53, 145, 67.95, 184.1], [[1, 1, 32, 32]])
    draft = json.loads(plan.read_text())
    assert np.allclose(draft["frames"][8]["head"], [58.2, 158.6])
    with fits.open(p.parent / "synthetic_01.fits", mode="update") as h:
        h[0].header["DATE-OBS"] = "2000-01-03T00:01:00"
    with pytest.raises(ValueError, match="session"):
        run(plan, tmp_path / "bad")
    assert not (tmp_path / "bad").exists()


def test_auto_registration(tmp_path):
    p = generate(tmp_path / "in")
    cfg = json.loads(p.read_text())
    cfg["frames"] = cfg["frames"][:5]
    for f in cfg["frames"]:
        del f["star_shift"]
        f["filter"] = "L"
    with fits.open(p.parent / "synthetic_01.fits", mode="update", memmap=False) as h:
        h[0].data = np.roll(h[0].data, 4, axis=1)
    cfg["frames"][1]["head"][0] += 4
    p.write_text(json.dumps(cfg))
    r = run(p, tmp_path / "stack")
    assert np.allclose(r["frames"]["L"][1]["shift"], [-4, 0], atol=0.5)


def test_lrgb_calibrated(tmp_path):
    p = generate(tmp_path / "in")
    cfg = json.loads(p.read_text())
    for f in cfg["frames"][:4]:
        f["filter"] = "L"
    a = np.ones((288, 416), "f")
    for key in ["dark", "flat", "bias"]:
        cfg[key] = key + ".fits"
        fits.writeto(p.parent / cfg[key], a)
    cfg["dark_seconds"] = 50
    p.write_text(json.dumps(cfg))
    with pytest.raises(ValueError, match="dark exposure"):
        run(p, tmp_path / "bad")
    cfg["dark_seconds"] = 60
    p.write_text(json.dumps(cfg))
    r = run(p, tmp_path / "good")
    assert r["reference"] == "L" and len(r["masters"]) == 12
