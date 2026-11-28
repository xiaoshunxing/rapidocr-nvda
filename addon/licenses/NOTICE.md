# Third-party components and attribution (rapidOcr)

This add-on is licensed under **GPL-2.0-or-later**. The source code is made
available under the GNU General Public License, version 2 or (at your option)
any later version.

Because a distributed package bundles components under **Apache-2.0**
(RapidOCR, model weights, OpenCV) and **LGPL-3.0-or-later** (`python-bidi`),
the package as a whole is conveyed under GPL-3.0-or-later terms to the extent
required for license compatibility. The complete GPL-3.0 and LGPL-3.0 texts
are included in this directory.

No component in this package is licensed under GPL-2.0-only.

## Runtime components

| Component | Version | License | License file(s) in this directory |
|---|---|---|---|
| RapidOCR (`rapidocr`) | 3.10.0 | Apache-2.0 | `rapidocr-LICENSE.txt` |
| ONNX Runtime (DirectML build) | 1.24.4 | MIT | `onnxruntime-LICENSE.txt`, `onnxruntime-ThirdPartyNotices.txt` |
| Microsoft DirectML (`DirectML.dll`) | as shipped by ONNX Runtime | Microsoft DirectML license | `directml-LICENSE-Microsoft.txt` |
| NumPy | 2.5.4 | BSD-3-Clause | `numpy-LICENSE.txt` |
| OpenCV (headless) | 4.13.0.92 | Apache-2.0 | `opencv-LICENSE.txt`, `opencv-3RD-PARTY.txt` |
| Pillow | 13.0.0 | HPND | `pillow-LICENSE.txt` |
| Shapely | 2.2.0 | BSD-3-Clause | `shapely-LICENSE.txt` |
| GEOS (bundled with Shapely) | 3.x | LGPL-2.1 | `shapely-LICENSE_GEOS.txt` |
| pyclipper | 1.4.0 | MIT | `pyclipper-LICENSE.txt` |
| python-bidi (RTL recognition) | 0.6.12 | LGPL-3.0-or-later | `python-bidi-COPYING-LGPL3.txt`, `python-bidi-COPYING-GPL3.txt` |
| PyYAML | 6.0.3 | MIT | `PyYAML-LICENSE.txt` |
| OmegaConf | 2.4.0 | BSD-3-Clause | `omegaconf-LICENSE.txt`, `omegaconf-LICENSE-antlr4.txt` |
| tqdm | 4.70.1 | MPL-2.0 AND MIT | `tqdm-LICENCE.txt` |
| colorlog | 6.12.0 | MIT | `colorlog-LICENSE.txt` |
| six | 1.17.0 | MIT | `six-LICENSE.txt` |
| Requests | provided by NVDA (2.34.2) | Apache-2.0 | distributed with NVDA |

Each bundled wheel also keeps its own `*.dist-info` metadata and license
files inside `globalPlugins/rapidOcr/lib/`.

## Model weights

### Bundled minimal example models

The add-on ships three files under `models/bundled/`:

- `PP-OCRv6_det_tiny.onnx`
- `PP-OCRv6_rec_tiny.onnx`
- `ppocrv6_tiny_dict.txt`

These files are converted from official PaddleOCR models and distributed by
RapidOCR under the **Apache License, Version 2.0**. Upstream copyright in the
model weights is held by Baidu and the applicable PaddleOCR rights holders.
RapidOCR's conversion does not transfer ownership of the upstream weights.

The exact files, sizes, SHA-256 digests, source URLs, and conversion statement
are recorded in `bundled-models.md`. That document is the authoritative notice
for the tiny models that this add-on redistributes.

### Other models

The upstream document `rapidocr-MODEL_LICENSES.md` is preserved verbatim from
RapidOCR 3.10.0. It covers the small detection/recognition and legacy
classification artifacts listed in its Section 6. It does **not** list the tiny
artifacts above; those are covered by `bundled-models.md` instead.

The add-on's 42-model catalog (`catalog.json`) is metadata only. It does not
contain model weights and does not download anything at runtime.

### Apache-2.0 redistribution requirements

For every Apache-2.0 model artifact redistributed in this package:

1. A copy of the Apache License, Version 2.0 is included
   (`rapidocr-LICENSE.txt`).
2. Converted files carry a prominent modification notice
   (see `bundled-models.md`).
3. Upstream copyright, patent, trademark, and attribution notices are retained.
4. No endorsement by Baidu, PaddlePaddle, PaddleOCR, or RapidOCR is implied.

## python-bidi (LGPL-3.0-or-later)

`python-bidi` is bundled unmodified for right-to-left recognition. Its source
is available at <https://github.com/MeirKriheli/python-bidi>. The LGPL-3.0 and
GPL-3.0 texts are included. If you replace or relink this component, keep the
same license terms and make the replacement source available.

## Microsoft DirectML

`DirectML.dll` is a proprietary Microsoft redistributable shipped inside the
ONNX Runtime DirectML wheel. It is redistributed under the Microsoft DirectML
license terms in `directml-LICENSE-Microsoft.txt`. It is not covered by the
GPL; it remains a separately licensed Microsoft component.

## Models imported by the user

Models that a user imports into the local model library are not part of this
add-on's distribution. Their licensing and provenance are the user's
responsibility. The optional SHA-256 verification is an integrity check only;
it is not a statement about the model's origin or license.

## Trademarks

RapidOCR, PaddleOCR, PaddlePaddle, ONNX Runtime, DirectML, NVDA, and other names
are trademarks or project names of their respective owners. This add-on is
maintained by its contributors and is not affiliated with, endorsed by, or
sponsored by RapidAI, Baidu, PaddlePaddle, Microsoft, or NV Access.
