# Rights and credits

CometFlow source code, original documentation and the Agent Skill use the [MIT license](LICENSE). This license does not apply to third-party observations. Users retain rights to their own photographs.

## Leonard cover

[docs/leonard.jpg](docs/leonard.jpg) uses the project's own C/2021 A1 (Leonard) photograph from 2021-12-25 UTC. The cover uses rotation, uniform resizing, cropping, a shaded text area and typography. No astronomical detail was generated. The photograph and cover are excluded from the MIT license. All rights reserved by the photographer. Obtain permission for separate reuse. No full-resolution master or raw observation is included.

## Public observation

The display comparison, [docs/intensity.png](docs/intensity.png), is an adaptation of plane 0 of C2023A3_20241023_Tail_result.fits. Source: M. Arnaut, C. Wöhler, P. Halder, G. Ahuja, S. Ganesh and M. Bhatt (2026), *Wide-field Polarization Imaging and Numerical Modeling of the Coma and Tail of Comet C/2023 A3 (Tsuchinshan-ATLAS)*, [supplementary dataset v1.0](https://doi.org/10.5281/zenodo.18156295), [article](https://doi.org/10.1051/0004-6361/202555905). The dataset and adapted image are licensed under [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/). The intensity plane was extracted, rendered with linear and asinh tone curves, reduced to 8-bit grayscale, juxtaposed and captioned. No endorsement is implied. No archived FITS files are redistributed.

## External software

Dependencies are obtained separately through Python packaging. Refer to the exact installed distributions for their license files and bundled notices.

- [NumPy](https://numpy.org/doc/stable/license.html) and [Astropy](https://github.com/astropy/astropy/blob/main/LICENSE.rst) use BSD-style licensing, with additional component notices.
- [OpenCV Python headless](https://pypi.org/project/opencv-python-headless/) includes Apache-2.0 OpenCV and separately licensed packaging and third-party components. Consult its wheel notices, including for FFmpeg, before redistribution.
- [tifffile](https://github.com/cgohlke/tifffile) uses BSD-3-Clause and [Pillow](https://pillow.readthedocs.io/en/stable/about.html#license) uses MIT-CMU.
- Hatchling builds the package. pytest, psutil and Ruff are development tools. No external software binaries, commercial tools, models, weights or Leonard source frames are bundled.

The processing methods are independent implementations informed by the project record and [the referenced workflows](docs/validation.md).
