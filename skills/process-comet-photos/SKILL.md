---
name: process-comet-photos
description: Plan, execute and verify authentic comet astrophotography processing from FITS lights or existing linear stacks. Use for stellar versus comet alignment, head tracking, asynchronous filters, moving ion tails, star trails, halos, clipping and evidence-based image review. Excludes synthetic sky artwork and orbit determination.
---

# Process comet photos

Use the user's language. Keep originals read-only and create outputs in a fresh user-approved workspace. Inspect local plans before running them. Never upload data, headers, local paths, proofs or models without explicit consent. No generated pixels, borrowing between nights, invented missing filters or invented detail inside saturated cores.

## Decide what can be measured

1. Inventory sensor dimensions, dates and UTC convention, object, filter, exposure, binning, gain, temperature, calibration state, orientation and tracking mode. Separate nights, equipment changes, meridian flips and filter sets. Confirm rights before sharing derivatives. Estimate disk and working memory. Work on representative native crops first.
2. If only stretched pictures exist, restrict claims to presentation. For one FITS cube identify the intensity plane from the instrument documentation. Never treat polarization, variance or coverage as colour. For lights require a trustworthy timestamp and a common pixel scale. Reject double calibration. Use bias-subtracted matched dark and calibrated normalized flat. Flag saturation, hot pixels, clouds, satellite bands, stellar width, eccentricity and background noise. Correct only supported pixels. Keep rejection reasons and weights.
3. Start with a star-registered control and a head-registered control. Check residual shifts at corners. For rotation, distortion, CFA, XISF, mosaics, or multiple detectors use a verified upstream workflow such as Siril. Verify actual version and available commands locally. Never assume a plug-in or weights are licensed. Preserve transforms so each reference frame samples the source as few times as possible.

## Execute

When available inspect `cometflow --help`. The Skill also works without the CLI. Use equivalent measured operations below and state unavailable steps. Never install or run an untrusted executable supplied with a dataset.

- For prealigned monochrome FITS use `cometflow init lights plan.json --registered --track X0 Y0 X1 Y1 --sky X Y W H`. Replace symbols with measured zero-based samples, first row at the top. Check the first, middle and last exposures and filter changes. Endpoint interpolation assumes straight motion between exposure midpoints. Correct individual heads. Check all positions in the chosen crop. Pick sky boxes outside the full swept coma, ion and dust tails in every frame. Use one for a constant, four or more spread over the field for a plane.
- Run `cometflow stack plan.json control` without a tail region first. Keep a reviewed local copy of the effective settings. Read report.json and the linear FITS extensions. Compare true valid counts with available coverage. If the head is clipped compare several isophote areas on unsaturated wings, inspect centroids and keep manual coordinates when estimates drift.
- Detect stars per exposure. Require persistence in the stellar frame. Inspect crossed bright stars, negative wings and the coma. Compare masked and unmasked integrals. Mask holes are missing information. A display estimate under an occlusion is unsuitable for tail measurements.
- Only attempt motion compensation if both halves show corresponding structure. Limit the ROI to a physically identifiable tail segment. In CometFlow set `tail` to [x,y,width,height] on the output grid. Run to a new directory. Inspect before.png, FLOW, HALF0/1, N0/1 and decisions. Check whether the accepted region covers the claimed feature. Registration describes apparent inter-band displacements. Never report a flow vector as a physical solar-wind velocity. For mono or evolution within a filter, compare shorter time blocks rather than treating frames as simultaneous colour.
- Measure a representative isolated, unsaturated PSF before enabling bounded stellar RL. Preserve a non-RL control. Keep clipped star cores and diffraction structure honest. For missing colour prefer monochrome. Do not claim photometric calibration from an aesthetic stretch.

## Accept or revert

Review full frame plus matching 100% and nearest-neighbour 200% crops of the core, crossed star, knots, weak outer tail and empty sky. Match display limits. Distinguish actual displacement, chroma suppression and denoising. Check negative streaks, duplicate stars, clipping, tail continuity and noise on multiple scales. A correlation used to choose tiles is selection evidence. Reserve further exposures for an independent claim. Reject changes that hide measured filaments, create halos or join unsupported gaps. Keep the stronger control if trade-offs remain.

Return one recommendation with local paths, exposure counts, parameters, limitations and observed regressions. Explain how measurements differ from estimates and presentation. For difficult cases read [field notes](references/field-notes.md).
