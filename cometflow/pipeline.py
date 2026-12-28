"""CPU stacker for a short, single-session series of monochrome FITS images."""

import hashlib
import json
import platform
import time
from datetime import datetime
from pathlib import Path

import cv2 as cv
import numpy as np
import tifffile
from astropy.io import fits

from .motion import apply_field, band, blur, corr, measure
from .photometry import (
    calibrate,
    center,
    extract,
    integrate,
    mad,
    register,
    restore,
    sky,
    translate,
)


def read(path, crop=None):
    with fits.open(path, memmap=False) as hdus:
        h = hdus[0]
        if h.header.get("NAXIS") != 2 or h.header.get("BAYERPAT"):
            raise ValueError("use monochrome 2-D primary FITS, debayer upstream")
        if crop is None:
            a = h.data
        else:
            x, y, w, hgt = crop
            if (
                min(x, y) < 0
                or min(w, hgt) < 48
                or x + w > h.header["NAXIS1"]
                or y + hgt > h.header["NAXIS2"]
            ):
                raise ValueError("bad crop")
            a = h.section[y : y + hgt, x : x + w]
        return a.astype("f"), h.header


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stack(frames, weights):
    # Limit the temporary MAD stack to a strip at a time.
    h, w = frames[0].shape
    mean = np.empty((h, w), "f")
    count = np.empty((h, w), "uint16")
    for i in range(0, h, 96):
        s = slice(i, i + 96)
        mean[s], count[s] = integrate(np.stack([z[s] for z in frames]), weights)
    return mean, count


def channel(records, anchor, options, cache):
    from .photometry import peaks_for_mask

    pending = []
    votes = np.zeros(options["shape"], "f")
    comet = []
    stars = []
    weights = []
    stats = []
    reference = None
    fallback = 0
    available = 0
    radius = options.get("radius", 12)
    sigma = options.get("star_sigma", 1.6)
    if not 4 <= radius <= 60 or not 0.5 <= sigma <= 6:
        raise ValueError("invalid head or star radius")
    if options.get("rl", 0) and "star_sigma" not in options:
        raise ValueError("RL requires measured star_sigma in pixels")
    for r in records:
        a, _ = read(r["path"], options.get("crop"))
        if a.shape != options["shape"]:
            raise ValueError("image dimensions differ")
        exposure = r["seconds"]
        if "dark" in cache and exposure != options.get("dark_seconds"):
            raise ValueError("dark exposure mismatch")
        rawmax = float(a.max())
        a = calibrate(a, **cache)
        a, coef = sky(a, options["sky"])
        a /= exposure
        noise = mad(np.diff(a, axis=1)) / np.sqrt(2)
        if not np.isfinite(a).all():
            raise ValueError("calibration overflow")
        if not np.isfinite(noise) or noise <= 1e-9:
            raise ValueError("zero or invalid noise")
        head = np.array(r["head"], float)
        if head.shape != (2,) or not np.isfinite(head).all():
            raise ValueError("check head coordinates")
        estimate, stable = center(a, head, radius)
        if options.get("refine", False):
            head = estimate
        if reference is None:
            reference = a
        if "star_shift" in r:
            shift = np.array(r["star_shift"], float)
        else:
            shift = np.zeros(2) if not pending else register(a, reference)
        if (
            shift.shape != (2,)
            or not np.isfinite(shift).all()
            or np.any(abs(shift) >= np.array(a.shape[::-1]) * 0.5)
        ):
            raise ValueError("check star shift")
        peaks = peaks_for_mask(a, head, noise, sigma)
        support = cv.dilate(
            peaks.astype("f"), cv.getStructuringElement(cv.MORPH_ELLIPSE, (3, 3))
        )
        votes += translate(support, shift)
        pending.append(
            (
                r,
                a,
                head,
                shift,
                np.nonzero(peaks),
                noise,
                rawmax,
                coef,
                exposure,
                estimate,
                stable,
            )
        )
    # Only mask compact peaks recurring at the same stellar position.
    for idx, (
        r,
        a,
        head,
        shift,
        locations,
        noise,
        rawmax,
        coef,
        exposure,
        estimate,
        stable,
    ) in enumerate(pending):
        pending[idx] = None

        accepted = translate(votes, -shift) >= max(2.0, len(records) * 0.45)
        peaks = np.zeros_like(accepted)
        peaks[locations] = True
        st, mask = extract(a, head, noise, sigma, peaks & accepted)
        delta = anchor - head
        valid = translate((~mask).astype("f"), delta) > 0.999
        q = translate(a, delta)
        inside = translate(np.ones_like(a), delta) > 0.999
        fallback = fallback + translate(a - st, delta) * inside
        available = available + inside.astype("uint16")
        q[~valid] = np.nan
        comet.append(q)
        z = translate(st, shift)
        z[translate(np.ones_like(st), shift) < 0.999] = np.nan
        stars.append(z)
        weights.append(1 / noise**2)
        stats.append(
            {
                "id": r["id"],
                "sha256": r["sha"],
                "seconds": exposure,
                "utc": r["dt"].isoformat(),
                "raw_max": rawmax,
                "noise": float(noise),
                "sky_plane": coef,
                "head": head.tolist(),
                "centroid": estimate.tolist(),
                "stable": stable,
                "shift": shift.tolist(),
                "masked": float(mask.mean()),
            }
        )
    weights = np.float32(weights)
    weights = np.minimum(weights, 4 * np.median(weights))
    for s, w in zip(stats, weights):
        s["weight"] = float(w)
    co, n = stack(comet, weights)
    # Mark holes explicitly. The preview alone uses the measured residual under a star.
    preview = np.where(n >= 2, co, fallback / np.maximum(1, available))
    # Reject stellar outliers around the temporal median before weighted averaging.
    star, support = stack(stars, weights)
    star[support < 2] = 0
    star = restore(star, sigma, options.get("rl", 0))
    split = [stack(comet[j::2], weights[j::2]) for j in range(2)]
    return {
        "comet": co,
        "preview": preview,
        "available": available,
        "stars": star,
        "count": n,
        "halves": split,
        "stats": stats,
    }


def stretch(a, scale, background=0.035, strength=12):
    return np.clip(
        background
        + 0.94 * np.arcsinh(np.asarray(a) / scale * strength) / np.arcsinh(strength),
        0,
        1,
    )


def display(by, options, corrected=True):
    def combine(k):
        if "R" not in by:
            return by["L"][k]
        a = np.stack([by[c][k] for c in "RGB"], axis=2)
        if "L" in by:
            b = a.mean(2)
            l = by["L"][k]
            match = np.percentile(b, 99.8) / max(np.percentile(l, 99.8), 1e-6)
            strength = options.get("l_mix", 0.5)
            a += strength * (l * match - b)[:, :, None]
        return a

    image = combine("aligned" if corrected else "preview")
    field = combine("stars")
    if options.get("denoise", 0):
        gain = options["denoise"]
        for s in [0.8, 1.6]:
            detail = image - blur(image, s)
            noise = mad(detail)
            image = image - gain * detail / (1 + (detail / max(2 * noise, 1e-7)) ** 2)
    scale = options.get("white") or max(np.percentile(image, 99.95), 1e-6)
    y = stretch(image, scale)
    q = stretch(
        field,
        options.get("star_white") or max(np.percentile(field, 99.99), scale * 0.3),
        0,
    )
    return np.rint((y + (1 - y) * q) * 65535).astype("uint16"), float(scale)


def write_image(out, image):
    tifffile.imwrite(out / "photo.tif", image, metadata=None)
    png(out / "photo.png", image)


def png(out, a):
    ok, b = cv.imencode(".png", a[:, :, ::-1] if a.ndim == 3 else a)
    if not ok:
        raise OSError("PNG encoding failed")
    b.tofile(out)


def render(path, out, plane=None, white=None, strength=12):
    """Render a single intensity plane. Preserve the original data and frame geometry."""
    path = Path(path)
    out = Path(out)
    if out.exists():
        raise FileExistsError("choose a new output directory")
    with fits.open(path, memmap=False) as hdus:
        a = hdus[0].data
        if plane is not None:
            if a.ndim != 3 or not 0 <= plane < len(a):
                raise ValueError("invalid zero-based plane")
            a = a[plane]
        if a.ndim != 2 or not np.isfinite(a).all():
            raise ValueError("select one finite intensity plane")
        a = a.astype("f")
    scale = np.percentile(a, 99.98) if white is None else white
    if not 0 < scale < float("inf"):
        raise ValueError("provide a positive white point")
    if not 0 < strength <= 1e5:
        raise ValueError("invalid stretch strength")
    image = np.uint16(np.rint(65535 * stretch(a, scale, strength=strength)))
    out.mkdir(parents=True)
    write_image(out, image)
    report = {
        "sha256": digest(path),
        "plane": plane,
        "white": float(scale),
        "strength": strength,
        "white_fraction": float(np.mean(image == 65535)),
    }
    (out / "report.json").write_text(json.dumps(report), encoding="utf8")
    return report


def run(plan, out):
    start = time.perf_counter()
    plan = Path(plan).resolve()
    root = plan.parent
    out = Path(out)
    if out.exists():
        raise FileExistsError("choose a new output directory")
    cfg = json.loads(plan.read_text("utf-8-sig"))
    opts = cfg.copy()
    frames = opts.pop("frames")
    allowed = {
        "crop",
        "radius",
        "star_sigma",
        "rl",
        "refine",
        "sky",
        "white",
        "star_white",
        "l_mix",
        "denoise",
        "bias",
        "flat",
        "dark",
        "dark_seconds",
        "tail",
        "limit",
        "tile",
        "anchor",
        "memory_mb",
    }
    if set(opts) - allowed:
        raise ValueError("unknown options " + str(set(opts) - allowed))
    if not frames or not opts.get("sky"):
        raise ValueError("frames and clean sky boxes required")
    for key in ["denoise", "l_mix"]:
        if not 0 <= opts.get(key, 0) <= 1:
            raise ValueError(key)
    for key in ["white", "star_white"]:
        if key in opts and not 0 < opts[key] < float("inf"):
            raise ValueError(key)
    groups = {}
    times = []
    seen = set()
    masters = {}
    master_ids = {}
    shapes = set()
    objects = set()

    def path(name):
        p = (root / name).resolve(strict=True)
        if p.suffix.lower() not in {".fit", ".fits", ".fts"}:
            raise ValueError("unsupported format")
        return p

    for i, f in enumerate(frames):
        if set(f) - {"file", "head", "filter", "star_shift", "use"}:
            raise ValueError("unknown frame option")
        if type(f.get("use", True)) is not bool:
            raise ValueError("use requires JSON boolean")
        if not f.get("use", True):
            continue
        p = path(f["file"])
        h = fits.getheader(p)
        if "IMAGETYP" in h and any(
            k in h["IMAGETYP"].upper() for k in ("BIAS", "DARK", "FLAT")
        ):
            raise ValueError("calibration frame in light list")
        if h.get("OBJECT"):
            objects.add(str(h["OBJECT"]).strip().casefold())
        ch = f.get("filter", h.get("FILTER", "L")).upper()
        if ch not in ("L", "R", "G", "B"):
            raise ValueError("map each filter explicitly")
        seconds = float(h.get("EXPTIME", 0))
        if not np.isfinite(seconds) or seconds <= 0:
            raise ValueError("positive EXPTIME required")
        dt = datetime.fromisoformat(h["DATE-OBS"].rstrip("Z"))
        if dt.tzinfo or h.get("TIMESYS", "UTC").upper() != "UTC":
            raise ValueError("use UTC timestamps")
        if "T" not in h["DATE-OBS"] or any(r["dt"] == dt for r in groups.get(ch, [])):
            raise ValueError("need distinct UTC timestamps within each filter")
        times.append(dt)
        shapes.add((h["NAXIS2"], h["NAXIS1"]))
        key = digest(p)
        if key in seen:
            raise ValueError("duplicate exposure")
        seen.add(key)
        groups.setdefault(ch, []).append(
            dict(**f, path=p, seconds=seconds, sha=key, id=i, dt=dt)
        )
    if (
        not times
        or len(shapes) != 1
        or len(objects) > 1
        or (max(times) - min(times)).total_seconds() > 12 * 3600
    ):
        raise ValueError("use one object, sensor geometry and <=12 hour session")
    if set(groups) not in [set("L"), set("RGB"), set("LRGB")]:
        raise ValueError("incomplete colour: explicitly select mono or provide RGB")
    if any(len(g) < 4 for g in groups.values()):
        raise ValueError("need >=4 independent exposures per filter")
    if len(groups) > 1 and any(
        "star_shift" not in r for g in groups.values() for r in g
    ):
        raise ValueError(
            "colour requires star_shift to one common grid (zero for star-registered input)"
        )
    for g in groups.values():
        g.sort(key=lambda r: r["dt"])
    anchor = np.asarray(
        opts.get("anchor", next(iter(groups.values()))[0]["head"]), float
    )
    opts["shape"] = read(next(iter(groups.values()))[0]["path"], opts.get("crop"))[
        0
    ].shape
    if (
        anchor.shape != (2,)
        or not np.isfinite(anchor).all()
        or np.any(anchor < 0)
        or np.any(anchor >= opts["shape"][::-1])
    ):
        raise ValueError("anchor outside crop")
    estimate = (
        np.prod(opts["shape"])
        * (2 * max(map(len, groups.values())) + 8 * len(groups) + 45)
        * 4
        / 1e6
    )
    if estimate > opts.get("memory_mb", 3072):
        raise ValueError(
            f"working estimate {estimate:.0f} MB: choose a crop or raise memory_mb"
        )
    by = {}
    for ch, g in groups.items():
        masters = {}
        for k in ("bias", "dark", "flat"):
            if k in opts:
                name = opts[k][ch] if isinstance(opts[k], dict) else opts[k]
                f = path(name)
                masters[k], header = read(f, opts.get("crop"))
                if (header["NAXIS2"], header["NAXIS1"]) not in shapes:
                    raise ValueError("master sensor size mismatch")
                if k == "dark" and header.get(
                    "EXPTIME", opts.get("dark_seconds")
                ) != opts.get("dark_seconds"):
                    raise ValueError("dark header mismatch")
                master_ids[ch + k] = digest(f)
        by[ch] = channel(g, anchor, opts, masters)
        by[ch]["aligned"] = by[ch]["preview"]
    ref = "L" if "L" in groups else "G"
    flow = {}
    decisions = {}
    if opts.get("tail"):
        for ch in groups:
            if ch == ref:
                continue
            (a, ma), (c, mc) = by[ref]["halves"]
            (b, mb), (d, md) = by[ch]["halves"]
            ok = np.minimum.reduce([ma, mb, mc, md]) >= 2
            field, logs = measure(
                a, b, c, d, opts["tail"], opts.get("limit", 8), opts.get("tile", 48), ok
            )
            # Exclude the coma and masked pixels from local adjustments.
            y, x = np.indices(ok.shape)
            field[:, :, 2] *= np.clip(
                (np.hypot(x - anchor[0], y - anchor[1]) - 2 * opts.get("radius", 12))
                / 12,
                0,
                1,
            )
            region = field[:, :, 2] > 0.25
            gain = None
            if region.sum() >= 100:
                before = band(d)
                target = band(c)[region]
                gain = corr(target, band(apply_field(d, field))[region]) - corr(
                    target, before[region]
                )
            if gain is None or gain <= 0.015:
                field.fill(0)
            decisions[ch] = {
                "gain": gain,
                "used_pixels": int((field[:, :, 2] > 0).sum()),
            }
            flow[ch] = logs
            by[ch]["flow"] = field
            by[ch]["aligned"] = apply_field(by[ch]["preview"], field)
    image, scale = display(by, opts)
    control, _ = display(by, dict(opts, white=scale), False)
    invalid = np.logical_or.reduce([g["count"] < 2 for g in by.values()])
    outside = np.logical_or.reduce([g["available"] < 2 for g in by.values()])
    for im in [image, control]:
        im[outside] = 0
    report = {
        "version": "0.1.0a1",
        "python": platform.python_version(),
        "numpy": np.__version__,
        "opencv": cv.__version__,
        "plan_sha256": digest(plan),
        "masters": master_ids,
        "reference": ref,
        "anchor": anchor.tolist(),
        "white": scale,
        "unsupported_fraction": float(invalid.mean()),
        "outside_fraction": float(outside.mean()),
        "frames": {k: v["stats"] for k, v in by.items()},
        "motion": flow,
        "decisions": decisions,
    }
    out.mkdir(parents=True, exist_ok=False)
    for ch, z in by.items():
        hd = fits.HDUList([fits.PrimaryHDU(z["comet"])])
        for key in ("count", "available", "stars", "aligned", "flow"):
            if key in z:
                hd.append(
                    fits.ImageHDU(
                        np.moveaxis(z[key], -1, 0) if key == "flow" else z[key],
                        name=key,
                    )
                )
        for j, (half, n) in enumerate(z["halves"]):
            hd.append(fits.ImageHDU(half, name=f"half{j}"))
            hd.append(fits.ImageHDU(n, name=f"n{j}"))
        hd.writeto(out / (ch + ".fits"), checksum=True)
    write_image(out, image)
    if flow:
        png(out / "before.png", control)
    report["seconds"] = time.perf_counter() - start
    (out / "report.json").write_text(
        json.dumps(report, indent=2, allow_nan=False), encoding="utf8"
    )
    return report
