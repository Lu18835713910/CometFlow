![CometFlow · C/2021 A1 Leonard photographed on 2021-12-25 UTC](docs/leonard.jpg)

[简体中文](README.md)　/　**English**　 ·　[English workflow](skills/process-comet-photos/references/english.md)　 ·　[Guide](docs/guide.md)　 ·　[Evidence and limits](docs/validation.md)

# CometFlow · Comet astrophotography

**Two coloured edges or two real tail strands?** The CometFlow Agent Skill turns lessons from ten nights of Leonard photography into practical checks you can run on a finished photograph, a sequence of exposures or an existing stack.

> The cover is an original photograph from the Leonard project. It illustrates the source project and was processed separately from the CLI. [Image rights](NOTICE.md)

## Start with the Skill

[Download the source](https://github.com/Lu18835713910/CometFlow/archive/refs/heads/main.zip) and extract it. Copy the full [process-comet-photos](skills/process-comet-photos) folder into `~/.agents/skills/`. Update an existing copy in place. Check for `~/.agents/skills/process-comet-photos/SKILL.md` and reopen Codex. [Official guidance](https://learn.chatgpt.com/docs/build-skills)

The Skill defaults to Simplified Chinese. Say `English please` to continue in English or `切回中文` to switch back. The CLI is optional. Try one of these requests.

> $process-comet-photos English please. I only have a finished image. Describe the dark notch near the bright star and tell me what evidence would distinguish an overlarge mask from real structure.

> $process-comet-photos English please. Inspect the lights read-only. Compare early and late frames within one filter. Test geometric alignment separately from reducing chroma. Show where you would revert.

The [field decisions](skills/process-comet-photos/references/english.md) cover saturated centres, false matches along thin ridges, stellar contamination and native-scale checks. A correlation used to select a correction cannot serve as an independent test of it.

## Optional Python CLI

**One comet, two reference frames.** Stack a short sequence of monochrome FITS lights on the stars and the comet separately. Compare a head-aligned image with an optional local correction for colour fringes in a moving tail. Inspect the actual exposure support before trusting it.

**0.1.0a1 · experimental CPU release.** Tested with synthetic series and public intensity planes. The original Leonard archive was offline during porting. A ten-night raw-data regression and independent real-sequence validation are outstanding. Start with a crop. Keep your control.

### Try it in a minute

Download and extract the release source or clone the repository. From its root use Python 3.11+ in a clean environment. On Windows use `.venv\Scripts\activate` in cmd or `.\.venv\Scripts\Activate.ps1` in PowerShell. On macOS/Linux use `source .venv/bin/activate`.

```sh
python -m venv .venv
# Activate the environment as above, then
python -m pip install .
cometflow demo first-light
```

Open `first-light/result/before.png` and `photo.png` at the same zoom. The demo generates a clearly artificial two-ridge test signal and 24 synthetic FITS frames locally. Compare the lower and upper ridges. Grey edges or coloured fringes can remain where support is poor. Inspect `report.json` before judging the registration.

### Work on your sky

- **One image** · `cometflow render image.fits view` produces a 16-bit TIFF and PNG without modifying the FITS. For a cube specify a documented intensity plane with `--plane 0`.
- **One night** · collect only the lights in a folder. Prefer calibrated, star-registered frames. Measure the first and last head positions and a sky box. Replace the example numbers below.
- **One candidate** · add a tail box to the plan only after inspecting the control. Each command needs a new output path.

```sh
cometflow init lights plan.json --registered --track 210 530 312 572 --sky 20 20 60 60
# Review every head and filter in plan.json
cometflow stack plan.json control
# Optionally add "tail": [120, 60, 240, 340] to the top-level JSON object
cometflow stack plan.json candidate
```

Use at least four lights per filter. Choose L alone, RGB or LRGB. Colour needs a common star grid. Raw Bayer mosaics, field rotation and XISF conversion require upstream processing. The [guide](docs/guide.md) covers optional matched masters, coordinate conventions, safety flags, output layers and the Python API.

### What makes the comparison useful?

CometFlow tests whether compact peaks recur at fixed sky positions, masks them before comet integration, and reports missing support. Each filter has two interleaved stacks. One estimates local x/y shifts, the other screens them. The final blend can decline an apparent improvement. Check the displacement, coverage and actual before/after pixels together. Some real filter differences should remain. The algorithm estimates image offsets, not a physical velocity or lost information.

## Read a stack report locally

From the repository root run the following command with Python. The reader uses only the standard library. Omit `--lang en` for Chinese.

```sh
python -B skills/process-comet-photos/scripts/review.py first-light/result/report.json --lang en
```

Check flagged centres and mask coverage. Compare passing windows with the number of pixels actually adjusted. Review native crops before accepting the result. Single-image render reports lack these measurements.

## Public observation example

![Linear intensity and asinh display of C/2023 A3](docs/intensity.png)

C/2023 A3 on 2024-10-23. Left shows the published intensity plane on a linear 0–65535 display. Right uses CometFlow's asinh curve with the same scale. Diagonal stellar trails remain. This example demonstrates display compression only. Adapted from M. Arnaut, C. Wöhler, P. Halder, G. Ahuja, S. Ganesh and M. Bhatt, [Zenodo 18156295](https://doi.org/10.5281/zenodo.18156295), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Changes and credit](NOTICE.md).

## Development

```sh
python -m pip install ".[test]"
python -B -m pytest -q
python -B -m examples.benchmark
```

For bug reports share a synthetic reproducer, command, versions and aggregate measurements. Remove paths, headers and personal details. Never attach private lights without permission. [MIT](LICENSE) for code and original text. [Separate terms](NOTICE.md) for the cover and external material. [Changes](CHANGELOG.md).
