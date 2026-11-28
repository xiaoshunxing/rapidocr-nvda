# Bundled model artifacts: provenance and license

This add-on ships a minimal example model set so that a fresh installation can
run an OCR pipeline without downloading anything.

| File | Role | Size | Upstream model | SHA-256 | Source |
|---|---|---|---|---|---|
| `PP-OCRv6_det_tiny.onnx` | text detection (tiny) | 1,829,618 B | `PP-OCRv6_tiny_det` | `f42c0fbd294d95eac1a550e131b277dac97462c8025fa4b6c3cec1b7894bd3d5` | <https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/det/PP-OCRv6_det_tiny.onnx> |
| `PP-OCRv6_rec_tiny.onnx` | text recognition (tiny, multilingual) | 4,489,813 B | `PP-OCRv6_tiny_rec` | `e16e242de5937ad92609223f19bc2aff3727ee40b095f996907c24749bad251b` | <https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/onnx/PP-OCRv6/rec/PP-OCRv6_rec_tiny.onnx> |
| `ppocrv6_tiny_dict.txt` | recognition dictionary (required by the rec model) | 27,156 B | `ppocrv6_tiny_dict` | `c5cbe34ef40c29c4df07ed012bf96569cb69a2d2a01a07027e9f13cb832bd9cd` | <https://www.modelscope.cn/models/RapidAI/RapidOCR/resolve/v3.10.0/paddle/PP-OCRv6/rec/PP-OCRv6_rec_tiny/ppocrv6_tiny_dict.txt> |

## License

The model weights are released by, or derived from models released by, the
PaddleOCR project under the **Apache License, Version 2.0**. The ONNX
conversions are distributed by RapidOCR under the same license. Copyright in
the upstream weights is held by Baidu and/or the applicable PaddleOCR rights
holders; RapidOCR's conversion does not transfer ownership.

A copy of the Apache License, Version 2.0 is included as
`rapidocr-LICENSE.txt`. The upstream RapidOCR model notice is preserved
verbatim as `rapidocr-MODEL_LICENSES.md`.

## Conversion statement

> These model files were converted from official PaddleOCR models to ONNX and
> packaged for use with RapidOCR. The upstream model weights are copyright
> Baidu and/or the applicable PaddleOCR rights holders and are licensed under
> the Apache License, Version 2.0.

## No endorsement

Nothing in this notice implies endorsement, sponsorship, or official
affiliation by Baidu, PaddlePaddle, PaddleOCR, RapidOCR, or their contributors.

## Verification

The SHA-256 values above are also present in
`globalPlugins/rapidOcr/catalog.json` (`bundled: true` entries). The add-on can
verify the files against those values at runtime when model verification is
enabled.
