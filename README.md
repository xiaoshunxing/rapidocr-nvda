# rapidocr-nvda

[![CI](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/ci.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue)](LICENSE)
[![NVDA 2026.3+](https://img.shields.io/badge/NVDA-2026.3%2B-4D6BFE)](https://www.nvaccess.org/)

Local, offline OCR for NVDA, powered by [RapidOCR](https://github.com/RapidAI/RapidOCR)
and ONNX Runtime. Models are read from a local model library only; the add-on
performs **no network access at runtime** and has no telemetry.

## Why this add-on

- **Private by design.** Screenshots, recognized text, and model usage never
  leave the machine.
- **Offline and auditable.** No downloader, no mirror, no HTTP client in the
  runtime code path.
- **A service, not just a dialog.** Other add-ons can call a versioned API
  (`apiVersion = 1`) to recognize images.
- **Local model library.** 42 official models are described in the catalog;
  optional SHA-256 verification; bring your own models.
- **CPU or DirectML.** One runtime, automatic CPU fallback if GPU inference is
  unavailable.
- **Accessible UI.** Native wx controls, labelled inputs, named groups, standard
  dialog buttons, and a static accessibility check in CI.

## Requirements

- Windows 10 or 11, 64-bit.
- NVDA **2026.3** or later (64-bit CPython 3.13).
- Microsoft Visual C++ 2015-2022 Redistributable (x64) for ONNX Runtime.

## Install

1. Download `rapidOcr-1.0.0.nvda-addon` from the
   [latest release](https://github.com/xiaoshunxing/rapidocr-nvda/releases).
2. In NVDA: **Tools → Add-on Store → Install from file…**, select the file.
3. Restart NVDA.

A minimal PP-OCRv6 tiny detection/recognition model is bundled (~6 MB), so OCR
works immediately. Replace it with a larger model for better accuracy.

## Use

- Press **NVDA+Shift+R** to recognize the current navigator object.
- The result window supports arrow-key navigation, Enter to activate the mouse
  position, and Escape to close.
- Configure the service, model library, model selection, performance, and
  advanced parameters in **NVDA Settings → RapidOCR**.
- Open **Settings → RapidOCR → Model Management…** to import or remove models.
  Recognition models need their dictionary `.txt` file in the same directory.
- **Settings → RapidOCR → Diagnostics…** shows runtime, provider, selected
  device, model status, and fallback reasons. It never includes recognized text.

## Use from another add-on

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # rapidOcr is not installed or not enabled.
    ...

# recognize() loads the engine on first use.
# Handle RapidOcrError(NO_MODEL) if no detection/recognition model is selected.
result = service.recognize(image_bytes, timeout=30.0)
for line in result.lines:
    print(line.text, line.score, line.box)
```

`recognize()` must not be called on NVDA's main thread. Use
`recognizeAsync(image, callback)` or call the synchronous method from your own
worker thread. See [docs/en/api.md](docs/en/api.md) for the full contract.

## Models

- Default library: `%configPath%\rapidOcr\models` (usually `%APPDATA%\nvda`).
- Change it under **Settings → RapidOCR → Model library**; any local directory
  works, including a shared network drive used for offline deployment.
- The catalog contains 42 official models with task, language, size, and
  SHA-256 metadata. It is identification/verification data only; the add-on
  never downloads models.
- The bundled tiny model does **not** support Japanese and has lower accuracy
  than small/medium models. Import `PP-OCRv6_small` (detection + recognition,
  about 31 MB) or larger models for production use.
- Verification is optional. With `requireVerified` enabled, only verified
  models are selectable; custom models can provide a sidecar
  `<model>.onnx.sha256` file.

## Privacy

- No network access at runtime, no telemetry, no analytics.
- Recognized text is not written to the NVDA log.
- Models and the model index live under NVDA's configuration directory.
- The optional SHA-256 check is an integrity check, not a statement about a
  model's origin or license.

## Build and test

Prerequisites: Python 3.13 (x64), Git, Windows PowerShell 5.1+.

```powershell
# 1) Create a virtual environment and install dev dependencies
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt

# 2) Fetch the pinned runtime wheels into addon\globalPlugins\rapidOcr\lib
powershell -ExecutionPolicy Bypass -File tools\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe

# 3) Unit tests, static checks, package tests
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Unit
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -A11y
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -I18n
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Sanitize
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Badges
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Package

# 4) Build the standard add-on package
python tools\build_addon.py
```

For the full model matrix (about 930 MB of models), run
`python tools\fetch_models.py` and then `tools\run_tests.ps1 -Engine`.
Real-NVDA self-test: close NVDA first, then run
`powershell -ExecutionPolicy Bypass -File tools\run_nvda_selftest.ps1`.

## Documentation

- [Usage](docs/en/usage.md)
- [Model library](docs/en/model-library.md)
- [Service API](docs/en/api.md)
- [Architecture](docs/en/architecture.md)
- [Accessibility](docs/en/accessibility.md)
- [Design intent](docs/en/design-intent.md)
- [Troubleshooting](docs/en/troubleshooting.md)
- [Testing](docs/en/testing.md)
- [Release process](docs/en/release.md)
- [Privacy](docs/en/privacy.md)
- [中文文档](docs/zh-CN/usage.md)

## License

This add-on is licensed under **GPL-2.0-or-later**. See [LICENSE](LICENSE).

The distributed package bundles third-party components under Apache-2.0,
MIT/BSD, and LGPL-3.0-or-later; the package as a whole is therefore conveyed
under GPL-3.0-or-later terms to the extent required for compatibility. See
[addon/licenses/NOTICE.md](addon/licenses/NOTICE.md) and
[addon/licenses/bundled-models.md](addon/licenses/bundled-models.md).

RapidOCR is a separate project by its authors. This add-on is maintained by its
contributors and is not affiliated with, endorsed by, or sponsored by RapidAI,
Baidu, PaddlePaddle, PaddleOCR, Microsoft, or NV Access.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
