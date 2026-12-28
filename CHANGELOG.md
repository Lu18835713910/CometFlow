# Changes

## Skill 0.2.0 · 中文优先 / Chinese by default

- Switch between Chinese and English within one Skill. Add symptom-based checks and examples from Leonard reviews.
- Add a read-only, bilingual stack-report reader with no third-party dependencies. Distinguish window matches from pixels actually used.
- Feature an original Leonard photograph on both homepages. See [image credits](NOTICE.md).
- CLI and image processing remain at 0.1.0a1.

## 0.1.0a1 · experimental prerelease

- Add a CPU FITS workflow with plan creation, optional matched master calibration, two reference frames, separate stellar estimates, count maps and 16-bit output.
- Add gated local inter-filter registration with signed offsets, an uncorrected control and recorded fallbacks.
- Add a single-plane renderer, synthetic demo, native-scale tests and a public intensity-plane example.
- Add English and Chinese setup guides and the process-comet-photos Agent Skill.

Known limits include translation-only registration, approximate stellar profiles, sparse support in slow motion, and possible residual colour fringes. Full Leonard regression remains pending. See [measured results](docs/validation.md).
