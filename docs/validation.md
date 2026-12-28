# Evidence for 0.1.0a1

## What changed

The original C/2021 A1 review records described separate stellar and moving reference frames, saturated-centre checks, local two-axis motion, guarded masking and exposure splits. This port uses those design decisions and code fragments available in the project history. The archival SSD was unavailable during development. No claim of original script parity, ten-night regression, performance on raw Leonard data or artistic equivalence to the approved masters is made.

[Siril](https://siril.org/tutorials/comet/) covers the two reference frames. [Astro-Stacker](https://github.com/Josefino/Astro-Stacker) covers broader acquisition formats and registration. [Sordini's worked example](https://www.bloomingstars.com/wp-content/uploads/2026/01/Comet-processing-worked-example-EN.pdf) describes per-frame star removal and separate stellar integration. CometFlow focuses on making the support and rejection of **local inter-band alignment** inspectable. It has no dependency on external star-removal models. [Research on Leonard](https://doi.org/10.3847/1538-4357/ad50cf) motivates caution about real plasma-tail evolution. No solar-wind speed is inferred.

## Decision rules

Within a band a compact source must recur near the same stellar position in at least 45% of frames, with a floor of two votes. We mask individual detections before the head stack. Weights use the inverse squared MAD-based horizontal-difference noise estimate, capped at four times the median weight. Pixel rejection uses four times the larger of the temporal robust scatter and input noise floor. Frame rejection for clouds, satellite bands and bad seeing remains the operator's decision.

Fit and validation alternate by time in each filter. Smooth normalized differences at 1.25 and 6 px isolate structure. A candidate requires two samples per half in the common support, ≥90% support in the search box, ≥65% matched overlap, a distinct non-boundary correlation peak, reverse mismatch ≤1.5 px, fit correlation >0.55, within-band repeatability and validation correlation >0.45, improvement >0.04 and shift >0.5 px. Hanning windows, disagreement, coverage and core distance attenuate the blend. Require at least 100 pixels with blend >0.25 and final correlation gain >0.015 there. Thresholds are heuristics. The holdout participates in selection, shares masks and is reused for the final stack. It is not a blind test. Adjacent windows overlap. These scores measure consistency, not resolution.

## Reproduce

Run `python -B -m examples.benchmark` after installing the test extra. Windows x64, Python 3.12.0, NumPy 2.5.5, OpenCV headless 5.1.0.95, Astropy 8.0.3, tifffile 2026.12.12, 2 OpenCV threads. Single runs, no GPU. Numbers vary by platform.

**Known translation.** Seed 58, 288 × 416 Gaussian-smoothed random field, true offset (+3.5, −2.25) px. SNR here means standard deviation of the texture divided by unit noise standard deviation. Each fit and test plane receives independent noise. At SNR 5 and 1, 126 tiles passed each, median Euclidean error 0.047 and 0.126 px, p95 0.105 and 0.279 px. At SNR 0.2 and for noise alone no tile passed. This is one seed, not a false-positive rate.

**Moving-ridge phantom.** Seed 17, 24 lights at 416 × 288, eight per RGB filter, two opposite injected motions and 46 simulated star positions. Error is per accepted tile compared with the displacement of the ridge on that side of the axis. The table excludes vetoed windows and measures candidate vectors before tapering. Noise is the additive Gaussian standard deviation in input units.

| Noise | R tiles | R median / p95 px | B tiles | B median / p95 px | Stack seconds |
|---:|---:|---:|---:|---:|---:|
|3|24|0.040 / 0.190|27|0.061 / 0.145|1.78|
|30|24|0.154 / 0.436|30|0.233 / 1.406|1.70|
|100|18|0.610 / 1.946|20|1.172 / 2.396|1.72|

Peak process working set across this benchmark was 112,115,712 bytes (about 107 MiB). The timers exclude phantom generation. At noise 3, blend was nonzero for 26,663 R and 27,519 B pixels out of 119,808. 15.29% lacked two unmasked contributors in at least one band, including 12.35% geometric border. Weak regions can retain visible colour separation. Do not extrapolate small-crop timings or coverage to full cameras.

**Negative results.** A shared zero-filled mask biased one early low-noise R fit to 3.49 px median error over seven passing tiles. Scoring only common translated support reduced that to 0.24 px over six. A moving peak still leaked into the stellar layer. Enforcing recurrence in sky coordinates gave the final row for noise 3. Selection changed each time. The same fixture informed development. Diffraction spikes, severe trailing, changing seeing, very slow motion and true colour gradients remain risks. The optional RL approximation cannot recover saturated samples.

**Independent public data.** Download [C2023A3_Observations.zip](https://zenodo.org/records/18156295) and run `python -B -m examples.public_intensity C2023A3_Observations.zip comparison`. The script checks the publisher's MD5 and reads plane zero for each of the 17 FITS files without a Binning suffix. All 17 preserved shape and produced identical decoded 16-bit TIFF and PNG samples in 3.35 s total excluding download and archive hashing. This tests display conversion of processed data only. It cannot test separation or motion from independent exposures. [Attribution](../NOTICE.md).

## Next validation

With permission and access, run native crops across all ten Leonard nights with frozen parameters and an untouched exposure subset. Compare uncorrected vs aligned and masked vs unmasked at matched brightness. Check centroid errors, wing residuals, blank-sky MAD, axial and transverse tail offsets, coverage and failure rates. Keep December 26 monochrome. Evaluate further raw sequences from different cameras before a stable release.
