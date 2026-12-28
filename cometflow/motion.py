"""Local apparent displacement from disjoint exposure splits, in detector pixels."""

import cv2 as cv
import numpy as np


def blur(a, s):
    return cv.GaussianBlur(a, (0, 0), s)


def band(a):
    return blur(a, 1.25) - blur(a, 6)


def corr(a, b):
    x = a.astype("f") - a.mean()
    y = b.astype("f") - b.mean()
    return float(
        np.sum(x * y)
        / max(1e-12, np.linalg.norm(x.ravel()) * np.linalg.norm(y.ravel()))
    )


def offset(z, i):
    if i == 0 or i == len(z) - 1:
        return 0.0
    a, b, c = map(float, z[i - 1 : i + 2])
    return float(np.clip(0.5 * (a - c) / min(-1e-9, a - 2 * b + c), -0.5, 0.5))


def warp(a, x, y):
    return cv.remap(
        a, x.astype("f"), y.astype("f"), cv.INTER_LINEAR, borderMode=cv.BORDER_CONSTANT
    )


def masked_ncc(search, template, moving_ok, fixed_ok):
    """Calculate each translation on its own overlap to avoid registering mask edges."""

    def dot(a, b):
        return cv.matchTemplate(a, b, cv.TM_CCORR)

    l = moving_ok.astype("f")
    r = fixed_ok.astype("f")
    n = np.maximum(1, dot(l, r))
    a = search * l
    b = template * r
    sx = dot(a, r)
    sy = dot(l, b)
    den = np.maximum(0, dot(a * a, r) - sx * sx / n) * np.maximum(
        0, dot(l, b * b) - sy * sy / n
    )
    return np.clip((dot(a, b) - sx * sy / n) / np.maximum(1e-8, np.sqrt(den)), -1, 1)


def measure(ref, moving, test_ref, test_moving, roi, limit=8, tile=48, valid=None):
    """Return sampling offsets dx,dy, blend and measurements. ROI x,y,width,height."""

    def features(z):
        a = np.ascontiguousarray(z, dtype="f")
        if valid is None:
            return band(a)
        w = valid.astype("f")

        def norm(s):
            return blur(a * w, s) / np.maximum(blur(w, s), 0.001)

        return (norm(1.25) - norm(6)) * w

    a, b, c, d = map(features, (ref, moving, test_ref, test_moving))
    h, w = a.shape
    x0, y0, rw, rh = roi
    if (
        any(z.shape != a.shape for z in (b, c, d))
        or min(x0, y0) < 0
        or min(rw, rh) <= 0
        or x0 + rw > w
        or y0 + rh > h
    ):
        raise ValueError("invalid motion window")
    if not 1 <= limit <= tile // 2 or tile < 20 or tile % 2:
        raise ValueError("invalid search radius or tile")
    mask = np.ones_like(a, bool) if valid is None else valid
    maskf = mask.astype("f")
    r = tile // 2
    field = np.zeros((h, w, 3), "f")
    logs = []
    y, x = np.mgrid[-r:r, -r:r].astype("f")
    window = np.outer(np.hanning(tile), np.hanning(tile)).astype("f")
    for j in range(y0 + r, y0 + rh - r + 1, r):
        for i in range(x0 + r, x0 + rw - r + 1, r):
            m = r + limit
            if min(j, i, h - j, w - i) < m:
                continue
            big = np.s_[j - m : j + m, i - m : i + m]
            s = np.s_[j - r : j + r, i - r : i + r]
            if mask[big].mean() < 0.9:
                continue
            score = masked_ncc(b[big], a[s], mask[big], mask[s])
            v, u = np.unravel_index(score.argmax(), score.shape)
            if min(v, u, 2 * limit - v, 2 * limit - u) < 1:
                continue
            dx = float(u - limit) + offset(score[v], u)
            dy = float(v - limit) + offset(score[:, u], v)
            # Reject the aperture problem and accidental matches by checking the reverse fit.
            rev = masked_ncc(a[big], b[s], mask[big], mask[s])
            vv, uu = np.unravel_index(rev.argmax(), rev.shape)
            cycle = float(np.hypot(uu - limit + dx, vv - limit + dy))
            # A nearly flat correlation maximum along a filament cannot locate it longitudinally.
            xx, yy = np.meshgrid(np.arange(score.shape[1]), np.arange(score.shape[0]))
            alternative = score[(xx - u) ** 2 + (yy - v) ** 2 >= 9]
            separation = (
                float(score[v, u] - alternative.max()) if alternative.size else 0.0
            )
            sx = x + i + dx
            sy = y + j + dy
            usable = mask[s] & (warp(maskf, sx, sy) > 0.999)
            if usable.mean() < 0.65:
                continue
            base = corr(c[s][usable], d[s][usable])
            after = corr(c[s][usable], warp(d, sx, sy)[usable])
            train = float(score[v, u])
            repeat = min(corr(a[s], c[s]), corr(b[s], d[s]))
            accept = bool(
                separation > 0.02
                and cycle <= 1.5
                and train > 0.55
                and repeat > 0.45
                and after > 0.45
                and after - base > 0.04
                and np.hypot(dx, dy) > 0.5
            )
            logs.append(
                {
                    "x": i,
                    "y": j,
                    "separation": separation,
                    "cycle": cycle,
                    "dx": dx,
                    "dy": dy,
                    "train": train,
                    "repeat": repeat,
                    "before": base,
                    "after": after,
                    "accepted": accept,
                }
            )
            if accept:
                field[s] += window[:, :, None] * np.float32([dx, dy, 1])
    weight = field[:, :, 2]
    field[:, :, :2] /= np.maximum(weight, 0.01)[:, :, None]
    # Do not extrapolate at gaps or blend inconsistent adjacent motions at full gain.
    dx, dy = field[:, :, 0], field[:, :, 1]
    spread = np.zeros_like(weight)
    for q in logs:
        if not q["accepted"]:
            continue
        i, j = q["x"], q["y"]
        s = np.s_[j - r : j + r, i - r : i + r]
        spread[s] += window * ((dx[s] - q["dx"]) ** 2 + (dy[s] - q["dy"]) ** 2)
    weight[:] = 0.85 * np.clip(weight, 0, 1) * np.exp(-spread / 6)
    if valid is not None:
        weight *= np.minimum(
            1, cv.distanceTransform(mask.astype("uint8"), cv.DIST_L2, 3) / 6
        )
        yy, xx = np.indices(mask.shape, dtype="f")
        weight[warp(maskf, xx + dx, yy + dy) < 0.999] = 0
    return field, logs


def apply_field(image, field):
    y, x = np.indices(image.shape, dtype="f")
    w = field[:, :, 2]
    return image + w * (warp(image, x + field[:, :, 0], y + field[:, :, 1]) - image)
