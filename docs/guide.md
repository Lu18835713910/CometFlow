# Working with one session

## Input contract

Use trusted local JSON and 2-D primary HDU FITS (.fit, .fts, .fits). Pick one target, one night, one geometry and one gain regime. Every light needs positive EXPTIME in seconds and a distinct ISO UTC DATE-OBS with time within each filter. Check clock synchronization, headers and orientation yourself. CometFlow rejects spans over 12 hours, inconsistent nonempty OBJECT values, duplicate files and declared Bayer mosaics. These checks cannot establish observational identity. Windows users should place the light folder and plan on the same volume.

For a common star grid, process rotation, distortion and meridian flips upstream. Use the [Siril workflow](https://siril.org/tutorials/comet/) to select a reference, calibrate and register. Export separate linear images. Keep colour response calibrated upstream. Check borders after resampling. Without a common grid the mono path can estimate small translations from peaks. It needs at least five identifiable stars and can be biased by repeated patterns or the comet. Inspect reported shifts and blink a corner field. A trailed exposure cannot become a round PSF by stacking.

## Plan fields

Run `cometflow init lights plan.json`. Relative file names resolve beside the plan. Keep it and the report together. Do not publish either without reviewing metadata. First row is y=0, first column x=0. Check if your FITS viewer flips y. Coordinate order is x,y. A rectangle is [x,y,width,height].

| Field | Meaning |
|---|---|
| frames | Light records in one session. Order for splitting is DATE-OBS within filter. |
| frames[].file, head | Required path, measured head [x,y] **before** registration in that input. Use measured outer contours for saturation. |
| frames[].filter, use | Override FILTER with L/R/G/B. Missing FILTER defaults to L. Set use to false to skip. A single filter can be explicitly labeled L for mono. Never pool unrelated filters silently. |
| frames[].star_shift | Translation to add to the star coordinates. Required for colour. Pass [0,0] for prealigned frames. |
| sky | One or at least four clean boxes, each side ≥8 pixels. Fit a constant or a robust plane through medians. Inspect the coefficients and residuals. Keep the swept object outside all boxes. |
| crop | Optional sensor rectangle, minimum 48 px per side. Head and sky coordinates become crop-local. A fixed crop must cover the moving object in every exposure. |
| anchor | Output head location, defaults to the first time-sorted head of the first listed band. |
| refine, radius | Optional centroid adjustment (default false), radius 12 px. Compare three isophote areas. Unstable estimates keep the supplied coordinate. Review crowded or asymmetric comae. |
| bias, dark, flat | Optional paths or per-band path maps to matching 2-D FITS masters. No automatic master building. Dark must be bias-subtracted. Set dark_seconds to matched EXPTIME. Use a calibrated positive flat. Do not recalibrate registered lights. |
| star_sigma, rl | Stellar Gaussian width in pixels, default 1.6 for detection. Supply a measured sigma to enable 1–6 bounded stellar RL iterations, default 0. Approximate sigma by isolated stellar FWHM / 2.355. Avoid on undersampled, clipped or anisotropic fields. |
| tail, limit, tile | Optional rectangle on output grid. Local search radius 8 px and even window 48 px by default. Radius ≤ half a tile, tile ≥20. Include margins around knots. No correction for mono. |
| l_mix, denoise | Approximate L brightness mix 0.5 for LRGB. Optional two-scale detail shrinkage 0 by default. Both accept 0–1. Keep a separate no-denoise control. |
| white, star_white | Positive asinh scale parameters in exposure-normalized units. Defaults use high image percentiles. Compare before.png with photo.png in the same run. |
| memory_mb | Approximate array budget in decimal MB, default 3072. Neither a hard cap nor a peak guarantee. Try a small crop first. |

A single row for an already star-registered light could be `{"file":"lights/r01.fit","filter":"R","head":[412.5,612.8],"star_shift":[0,0],"use":true}`. Supply at least four independent frames in each used band. Four can leave little usable coverage. `--track` interpolates between two measured head positions at the first and last exposure **midpoints** before exclusions. Review intermediate positions manually, especially at filter changes. Never apply a detector-specific constant offset by default.

## Inspect the result

- Per-band primary FITS is the linear head-aligned masked stack. COUNT records retained unmasked samples. Zero count means missing, regardless of stored zero. AVAILABLE counts geometric input support. STARS is the stellar estimate. ALIGNED includes display fallback where COUNT <2. It is unsuitable for photometry. HALF0/1 and N0/1 are the alternating frame stacks and counts.
- For moving bands FLOW has planes [dx,dy,weight]. Each output pixel samples the moving image at (x+dx,y+dy), then mixes with the unshifted value. Zero weight preserves the control. These are projected offsets relative to L or, for RGB, G. No RA/Dec or absolute WCS is assigned.
- photo.tif and photo.png are unsigned 16-bit photographic renderings. The asinh curve can clip. No ICC or photometric colour calibration is assumed. Mask or crop the black border where any band has fewer than two geometrically available samples. Inside, undersupported masked holes use the mean of observed residuals after stellar subtraction. Check COUNT even if the preview looks plausible.
- report.json records hashes, frame indices, noise, sky coefficients, shifts, split scores, final decisions and runtime. The unsupported fraction includes edge losses. Same-position masks, calibration and tuning are shared. For independent confirmation reserve additional data before fitting. No automatic local retouch.

## Independent calls

```python
from pathlib import Path
from cometflow.pipeline import run, render
from cometflow.motion import measure, apply_field
from cometflow.photometry import calibrate, center, integrate

report = run(Path("plan.json"), Path("trial"))
# Example for separate intensity data, with a documented first plane
render(Path("cube.fits"), Path("view"), plane=0, white=65535, strength=700)
```

For four same-sized arrays call `measure(ref_fit, moving_fit, ref_test, moving_test, roi, valid=mask)` with a common boolean support mask. This returns a candidate field and tile log. The standalone call omits the pipeline's head taper and final global veto. Inspect its support before `apply_field(image, field)`. `integrate(frames, weights)` expects a floating [frame,y,x] array with NaN holes and positive inverse-variance weights. Use `calibrate(data,bias=b,dark=d,flat=f)` before registration.
