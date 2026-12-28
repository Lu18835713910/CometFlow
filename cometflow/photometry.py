"""Calibration, robust sky fit, head diagnostic and stellar extraction."""

import cv2 as cv
import numpy as np

from .motion import blur


def mad(a):
    return float(1.4826 * np.median(abs(a - np.median(a))))


def calibrate(data, *, bias=0, dark=0, flat=1):
    """Dark must already be bias-subtracted and exposure matched. Flat must be calibrated."""
    for z in (bias, dark, flat):
        if np.ndim(z) and np.shape(z) != data.shape:
            raise ValueError("calibration size mismatch")
        if not np.isfinite(z).all():
            raise ValueError("nonfinite master")
    f = np.asarray(flat, dtype="f")
    if np.any(f <= 0):
        raise ValueError("invalid flat: correct bad pixels upstream")
    a = (data.astype("f") - bias - dark) * (np.median(f) / f)
    if not np.isfinite(a).all():
        raise ValueError("nonfinite light")
    return a


def sky(a, boxes):
    if not boxes:
        raise ValueError("choose clean sky boxes outside all comet positions")
    points = []
    for x, y, w, h in boxes:
        if min(x, y) < 0 or min(w, h) < 8 or x + w > a.shape[1] or y + h > a.shape[0]:
            raise ValueError("invalid sky box")
        points.append(
            [x + (w - 1) / 2, y + (h - 1) / 2, np.median(a[y : y + h, x : x + w])]
        )
    p = np.float64(points)
    if len(p) == 1:
        return a - p[0, 2].astype("f"), [0.0, 0.0, float(p[0, 2])]
    X = np.column_stack([p[:, :2], np.ones(len(p))])
    if len(p) < 4 or np.linalg.matrix_rank(X) < 3:
        raise ValueError("use one sky box or >=4 noncollinear boxes")
    # Three rounds of bounded-influence plane fitting on sky medians.
    w = np.ones(len(p))
    for _ in range(4):
        coef = np.linalg.lstsq(X * w[:, None], p[:, 2] * w, rcond=None)[0]
        err = X @ coef - p[:, 2]
        w = np.sqrt(
            np.minimum(1, 2 * max(0.001, mad(err)) / np.maximum(abs(err), 1e-8))
        )
    yy, xx = np.ogrid[: a.shape[0], : a.shape[1]]
    return (a - (coef[0] * xx + coef[1] * yy + coef[2])).astype("f"), coef.tolist()


def center(a, guess, radius=12):
    """Compare equal-area contour centroids instead of fitting clipped peaks."""
    x, y = map(round, guess)
    r = radius
    if not r <= x < a.shape[1] - r or not r <= y < a.shape[0] - r:
        raise ValueError("head outside usable frame")
    z = a[y - r : y + r + 1, x - r : x + r + 1]
    z = blur(z, 1.2)
    v, u = np.mgrid[-r : r + 1, -r : r + 1]
    pts = []
    for f in [0.10, 0.20, 0.32]:
        level = np.quantile(z, 1 - f)
        m = z >= level
        pts.append([u[m].mean(), v[m].mean()])
    off = np.median(pts, axis=0)
    ok = bool(
        np.linalg.norm(np.ptp(pts, axis=0)) < 1.6
        and np.linalg.norm(off) < r * 0.55
        and np.ptp(z) > 0
    )
    return (np.array([x, y]) + off if ok else np.array(guess, dtype=float)), ok


def translate(a, shift):
    x, y = shift
    return cv.warpAffine(
        a,
        np.float32([[1, 0, x], [0, 1, y]]),
        (a.shape[1], a.shape[0]),
        flags=cv.INTER_LINEAR,
    )


def register(a, ref):
    # Match compact sources in translation only. Reject low consensus.
    def peaks(q):
        z = blur(q, 1) - blur(q, 3.5)
        yy, xx = np.where(
            (z == cv.dilate(z, np.ones((9, 9), "uint8"))) & (z > max(1e-6, 6 * mad(z)))
        )
        ids = np.argsort(z[yy, xx])[-160:]
        return np.column_stack([xx[ids], yy[ids]])

    p = peaks(a)
    q = peaks(ref)
    if min(len(p), len(q)) < 5:
        raise ValueError("too few stars: supply star_shift or register upstream")
    t = (q[:, None] - p).reshape(-1, 2)
    bins, n = np.unique(t, axis=0, return_counts=True)
    s = bins[n.argmax()]
    good = t[np.linalg.norm(t - s, axis=1) <= 1.6]
    if len(good) < max(5, 0.35 * min(len(p), len(q))):
        raise ValueError("translation ambiguous: register upstream")
    return good.mean(0)


def peaks_for_mask(a, head, noise, scale):
    """Positive compact residual for the stellar layer. Mask footprint before comet stacking."""
    z = blur(a, 0.8) - blur(a, scale * 2)
    peak = (z > 6 * noise) & (z == cv.dilate(z, np.ones((5, 5), "uint8")))
    yy, xx = np.ogrid[: a.shape[0], : a.shape[1]]
    # Require contrast in every direction to avoid classifying long ridges as point sources.
    bright = blur(a, 0.85)
    for angle in np.arange(0, 2 * np.pi, np.pi / 4):
        offset = np.rint(3 * scale * np.array([np.sin(angle), np.cos(angle)])).astype(
            int
        )
        peak &= bright - np.roll(bright, offset, axis=(0, 1)) > np.maximum(
            0.28 * z, 3 * noise
        )
    peak &= (xx - head[0]) ** 2 + (yy - head[1]) ** 2 > (4 * scale) ** 2
    return peak


def extract(a, head, noise, scale, peak=None):
    if peak is None:
        peak = peaks_for_mask(a, head, noise, scale)
    r = int(np.ceil(scale * 3.5))
    kernel = cv.getStructuringElement(cv.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    mask = cv.dilate(peak.astype("uint8"), kernel) > 0
    low = blur(a * (~mask), scale * 2) / np.maximum(
        0.03, blur((~mask).astype("f"), scale * 2)
    )
    stars = np.maximum(a - low, 0) * mask
    return stars, mask


def integrate(stack, weights):
    """NaNs denote no support. Preserve signed samples. Report contributing counts."""
    import warnings

    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        m = np.nanmedian(stack, axis=0)
        scale = np.nanmedian(abs(stack - m), axis=0) * 1.4826
    wt = np.asarray(weights, dtype="f")[:, None, None]
    good = np.isfinite(stack) & (
        abs(stack - m) <= 4 * np.maximum(scale, 1 / np.sqrt(wt))
    )
    total = (wt * good).sum(0)
    return (np.where(good, stack, 0) * wt).sum(0) / np.maximum(total, 1e-25), good.sum(
        0
    ).astype("uint16")


def restore(stars, sigma, iterations):
    """Bounded stellar-only RL. Use measured Gaussian sigma, in pixels."""
    if not 0.5 <= sigma <= 6 or not 0 <= iterations <= 6:
        raise ValueError("check stellar PSF or iterations")
    if iterations == 0:
        return stars
    estimate = stars.copy()
    for _ in range(iterations):
        estimate *= blur(stars / np.maximum(blur(estimate, sigma), 1e-6), sigma)
    return np.clip(estimate, stars * 0.7, stars * 1.35)
