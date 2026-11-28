# FAQ

### Does the add-on need internet access?

No. Models are local files; the runtime has no downloader or telemetry. You
only need network access when you choose to download models for the library.

### Why does NVDA say the add-on is incompatible?

rapidocr-nvda requires NVDA 2026.3 or later (64-bit, Python 3.13). Earlier NVDA
versions ship 32-bit Python 3.11, for which ONNX Runtime wheels are not
available.

### Why is the package so large?

It bundles ONNX Runtime (including DirectML), NumPy, OpenCV, and a minimal
example model. This keeps installation offline and reproducible. Models are
not downloaded at runtime.

### Why does the bundled model not recognize Japanese?

The bundled PP-OCRv6 tiny recognition model does not include Japanese. Import a
larger PP-OCRv6 model (small/medium) for wider language coverage.

### Do I need to install Visual C++?

Yes, ONNX Runtime needs `MSVCP140_1.dll`. Install the Microsoft Visual C++
2015-2022 Redistributable (x64). Diagnostics reports it if missing.

### Can I use my own model?

Yes. Put the `.onnx` file in the model library (recognition models also need
their `.txt` dictionary) and rescan. You can disable verification for models
without an official SHA-256, or provide `<model>.onnx.sha256`.

### Why is the first recognition slow?

Models are loaded lazily. Enable preload on startup, or accept the one-time
loading cost.

### Can another add-on call it without a model?

No. The service needs a usable detection and recognition model. If none are
available it raises `NO_MODEL` with a message pointing to model management.

### Does it replace NVDA's built-in Windows OCR?

No. `NVDA+R` remains Windows OCR. rapidocr-nvda uses `NVDA+Shift+R` and exposes
a service API.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
