"""Run on Zenodo 18156295, intensity only. Supply local zip and a NEW output directory."""

import hashlib
import sys
import tempfile
import time
import zipfile
from pathlib import Path

import numpy as np
import tifffile
from astropy.io import fits
from PIL import Image, ImageDraw

from cometflow.pipeline import render


def main(path, out):
    with path.open("rb") as f:
        if (
            hashlib.file_digest(f, "md5").hexdigest()
            != "d878189d6f929afc795e0b35b7a1b737"
        ):
            raise ValueError("Unexpected archive, verify Zenodo record and edition")
    out.mkdir()
    t = time.perf_counter()
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith(".fits") or "Binning" in name:
                continue
            with tempfile.TemporaryDirectory() as temp:
                f = Path(temp) / "in.fits"
                f.write_bytes(z.read(name))
                a = fits.getdata(f, memmap=False)[0]
                if not np.isfinite(a).all():
                    print(name, "nonfinite: skipped")
                    continue
                r = render(f, f.parent / "result", 0, 65535, 700)
                b = tifffile.imread(f.parent / "result/photo.tif")
                assert (
                    np.array_equal(
                        np.asarray(Image.open(f.parent / "result/photo.png")), b
                    )
                    and a.shape == b.shape
                )
                print(name, a.shape, r["white_fraction"])
                if "20241023" in name:
                    panel = Image.new("L", (a.shape[1] * 2, a.shape[0] + 34), 10)
                    for i, u in enumerate(
                        [np.uint8(np.clip(a / 257, 0, 255)), np.uint8(b / 257)]
                    ):
                        panel.paste(Image.fromarray(u), (a.shape[1] * i, 0))
                    ImageDraw.Draw(panel).text(
                        (14, a.shape[0] + 6),
                        "C/2023 A3    /    2024-10-23    /    intensity    +    asinh display     |     derived from Arnaut et al. 2026, Zenodo 18156295, CC BY 4.0",
                        fill=220,
                        font_size=17,
                    )
                    panel.save(out / "intensity.png")
    print("seconds", time.perf_counter() - t)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
