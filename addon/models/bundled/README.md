# Bundled example models

This directory contains the minimal model set that ships with the add-on. It
makes a fresh installation usable without downloading anything and serves as a
reference for the local model library layout, file naming, and dictionary
pairing.

| File | Role | Size | Upstream |
|---|---|---|---|
| `PP-OCRv6_det_tiny.onnx` | text detection (tiny) | ≈1.8 MB | PaddleOCR `PP-OCRv6_tiny_det` → RapidOCR ONNX |
| `PP-OCRv6_rec_tiny.onnx` | text recognition (tiny, multilingual) | ≈4.5 MB | PaddleOCR `PP-OCRv6_tiny_rec` → RapidOCR ONNX |
| `ppocrv6_tiny_dict.txt` | recognition dictionary (required by the rec model) | ≈27 KB | same as above |

## Notes

- **The tiny model does not support Japanese**, and it is less accurate than
  small/medium models. It is a "works out of the box, small download" example;
  for production use, import `PP-OCRv6_small` (detection + recognition, about
  31 MB) or a larger model from the model manager.
- Direction classification (cls) is disabled by default. Import
  `ch_ppocr_mobile_v2.0_cls_mobile.onnx` (about 0.6 MB) if you need it.
- This directory is read-only: the add-on never modifies it, and the bundled
  models cannot be deleted from the model manager. The writable model library
  lives under `%configPath%\rapidOcr\models` and can be moved in the settings.
- Directory/naming rules, dictionary resolution, custom models, and sidecar
  SHA-256 files are documented in `docs/en/model-library.md`.
- License and attribution: see `licenses/NOTICE.md` and
  `licenses/bundled-models.md`.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
