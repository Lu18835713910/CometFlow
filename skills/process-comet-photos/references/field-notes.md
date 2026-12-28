# Field decisions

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
