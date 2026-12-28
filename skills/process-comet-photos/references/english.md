# Process comet photos

Switch on explicit request, e.g. `English please`. Continue in English until asked to switch back. For `切回中文`, follow [the Chinese instructions](../SKILL.md). Leave file names, CLI arguments, FITS keywords and JSON keys intact. Keep originals read-only and create outputs in a fresh user-approved workspace. Inspect local plans before running them. Never upload data, headers, local paths, proofs or models without explicit consent. No generated pixels, borrowing between nights, invented missing filters or invented detail inside saturated cores.

## Decide what can be measured

1. Inventory sensor dimensions, dates and UTC convention, object, filter, exposure, binning, gain, temperature, calibration state, orientation and tracking mode. Separate nights, equipment changes, meridian flips and filter sets. Confirm rights before sharing derivatives. Estimate disk and working memory. Work on representative native crops first.
2. If only stretched pictures exist, restrict claims to presentation. For one FITS cube identify the intensity plane from the instrument documentation. Never treat polarization, variance or coverage as colour. For lights require a trustworthy timestamp and a common pixel scale. Reject double calibration. Use bias-subtracted matched dark and calibrated normalized flat. Flag saturation, hot pixels, clouds, satellite bands, stellar width, eccentricity and background noise. Correct only supported pixels. Keep rejection reasons and weights.
3. Start with a star-registered control and a head-registered control. Check residual shifts at corners. For rotation, distortion, CFA, XISF, mosaics, or multiple detectors use a verified upstream workflow such as Siril. Verify actual version and available commands locally. Never assume a plug-in or weights are licensed. Preserve transforms so each reference frame samples the source as few times as possible.

If only a report exists, start with the report review below. Reuse compatible results after checking input identities, versions and parameters. Avoid re-stacking accepted images.

## Execute

When available inspect `cometflow --help`. The Skill also works without the CLI. Use equivalent measured operations below and state unavailable steps. Never install or run an untrusted executable supplied with a dataset.

- For CLI 0.1.0a1 use same-night 2D monochrome FITS with EXPTIME, DATE-OBS and FILTER. Supply at least four exposures per filter in L, RGB or LRGB. Colour requires a common stellar grid or measured star_shift values. For prealigned monochrome FITS use `cometflow init lights plan.json --registered --track X0 Y0 X1 Y1 --sky X Y W H`. Replace symbols with measured zero-based samples, first row at the top. Check the first, middle and last exposures and filter changes. Endpoint interpolation assumes straight motion between exposure midpoints. Correct individual heads. Check all positions in the chosen crop. Pick sky boxes outside the full swept coma, ion and dust tails in every frame. Use one for a constant, four or more spread over the field for a plane. Choose non-collinear sky boxes at least 8 pixels on each side. Give head and sky in crop coordinates.
- Run `cometflow stack plan.json control` without a tail region first. Keep a reviewed local copy of the effective settings. Read report.json and the linear FITS extensions. Compare true valid counts with available coverage. If the head is clipped compare several isophote areas on unsaturated wings, inspect centroids and keep manual coordinates when estimates drift.
- Detect stars per exposure. Require persistence in the stellar frame. Inspect crossed bright stars, negative wings and the coma. Compare masked and unmasked integrals. Mask holes are missing information. A display estimate under an occlusion is unsuitable for tail measurements.
- Only attempt motion compensation if both halves show corresponding structure. Limit the ROI to a physically identifiable tail segment. In CometFlow set `tail` to [x,y,width,height] on the output grid. Run to a new directory. Inspect before.png, FLOW, HALF0/1, N0/1 and decisions. Check whether the accepted region covers the claimed feature. Registration describes apparent inter-band displacements. Never report a flow vector as a physical solar-wind velocity. For mono or evolution within a filter, compare shorter time blocks rather than treating frames as simultaneous colour.
- Measure a representative isolated, unsaturated PSF before enabling bounded stellar RL. Preserve a non-RL control. Keep clipped star cores and diffraction structure honest. For missing colour prefer monochrome. Do not claim photometric calibration from an aesthetic stretch.

## Review a run

From the Skill folder run `python -B scripts/review.py trial/report.json --lang en` with the actual stack report path. The script reads only this file. A report cannot establish visual quality.

- Check unstable centres and the largest mask against the original frames by zero-based plan ID. COUNT < 2 means fewer than two retained samples in at least one band. AVAILABLE < 2 refers to geometric coverage and is included in that fraction. Never add them. Missing coverage can appear black.
- Compare HALF0/1 and their N0/1 maps. They share calibration and star detection. Separate screening from an independent evaluation.
- Check locally accepted windows against decisions.used_pixels. Zero means fallback. A missing gain indicates too little support. Gain is a correlation difference. Verify the claimed pixels in FLOW (sampling offsets dx and dy, blend weight). Compare before.png with photo.png under the same stretch.

## Accept or revert

Review full frame plus matching 100% and nearest-neighbour 200% crops of the core, crossed star, knots, weak outer tail and empty sky. Match display limits. Distinguish actual displacement, chroma suppression and denoising. Check negative streaks, duplicate stars, clipping, tail continuity and noise on multiple scales. A correlation used to choose tiles is selection evidence. Reserve further exposures for an independent claim. Reject changes that hide measured filaments, create halos or join unsupported gaps. Keep the stronger control if trade-offs remain.

Return one recommendation with local paths, exposure counts, parameters, limitations and observed regressions. Explain how measurements differ from estimates and presentation.

## Field decisions

These lessons come from C/2021 A1 project review records and engineering tests. They are hypotheses to test on a new night.

| Symptom | Discriminating test | Conservative action |
|---|---|---|
| Green or magenta parallel filaments | In head coordinates compare same-band early/late halves, then compare filters. Inspect transverse and longitudinal residuals separately. | Use locally repeatable offsets only. If there is no shared tracer keep the colour difference, label the time interval or provide mono. |
| A thin filament slides along itself | Examine competing correlation peaks and reverse registration. | Require distinctive knots and an improvement on held-out data. No motion solution for a featureless ridge. |
| Dark spot beside a bright star | Inspect the unwarped frame, mask occupancy and star-only residual at the same location. | Revisit mask width and temporal support. A local brightness estimate cannot reveal hidden detail. |
| Coloured dots in a trail | Blink the star-only layer in sky coordinates. A moving knot can pass a single-frame compactness test. | Require repeated stellar positions. Check the result on both sides of the aperture. |
| Bright core with a displaced peak | Measure unsaturated areas at several levels and compare channel timing. | Keep the measured centre or use stable wing centroids. Never transfer Leonard's historical nine-pixel correction. |
| Apparent improvement limited to a smaller image | Compare native-pixel band differences on disjoint frames under matched transfer curves. | Report the supported scale and any residual blur. |
| Broad horizon gradient or mottling | Move sky samples beyond the entire swept object and inspect the model. | Prefer a constant if the plane removes real dust. Keep diagnostics for flat errors and unmatched dark current. |

Leonard reviews flagged a weak top edge on Dec 21, a repeatable kink on Dec 24, insufficient colour on Dec 26 and a star-mask overlap on Dec 29. Dec 25 used a separate locally timed V7 workflow. These are historical observations, not regression results for this package. The CLI aligns channel stacks. It does not implement the original per-exposure V7 optical model.

Compare unmodified, geometry-only and chroma-only controls. A reduction in saturation alone cannot prove alignment. Test the stellar PSF and colour centroids before blaming the final blend. With a common star mask report both variation between sky boxes and 1.4826 × MAD within them. Reject a smoother background if faint repeatable structure disappears.

In the historical reviews, interleaved correlations at the 4–13 pixel difference scale fell from 0.703 to 0.487 near the Dec 21 upper boundary and rose from 0.641 to 0.727 near the Dec 24 kink. The former favoured reverting, the latter warranted closer inspection. No universal quality threshold follows from either case.
