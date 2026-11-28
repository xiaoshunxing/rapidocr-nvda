# What this add-on does

rapidocr-nvda runs RapidOCR (PaddleOCR models converted to ONNX) inside NVDA's
bundled Python and exposes a **local, offline OCR service** to other NVDA
add-ons.

This add-on is a **pure service**: it does not install a recognition command,
result window, or test panel. Other add-ons call the service API; this add-on's
settings panel manages the service, model library, model selection, performance,
advanced parameters, and diagnostics.

# Requirements

- Windows 10/11, 64-bit.
- NVDA 2026.3 or later.
- Microsoft Visual C++ 2015-2022 Redistributable (x64).

# Install

1. Download `rapidOcr-1.0.0.nvda-addon`.
2. Open the file in NVDA to install it, then restart NVDA.
3. Open NVDA menu → Options → Settings → **RapidOCR**.

# Settings

- **Service and integration**: enable the service, expose it to other add-ons,
  preload models at startup.
- **Model library**: model directory, summary, model management, rescan.
- **Model selection**: detection, recognition, and classification models.
- **Performance**: DirectML and device index.
- **Advanced parameters**: four tabs; `-1` means "official default / caller
  decides".
- **Diagnostics**: runtime, providers, device, model status, fallback reason.

The default model library is `%configPath%\rapidOcr\models`; it can point to any
local directory.

# Bundled test models and model sources

The package includes tiny test models: PP-OCRv6 detection, recognition, and the
matching dictionary, for testing.

More models can be obtained from the official sources:

- RapidOCR ONNX models (ModelScope): <https://www.modelscope.cn/models/RapidAI/RapidOCR>
- RapidOCR model list: <https://rapidai.github.io/RapidOCRDocs/main/model_list/>
- PaddleOCR model list: <https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/model_list.md>

# Import models

1. Settings → RapidOCR → **Model management…** → **Import model…**.
2. Select a local `.onnx` file; recognition models also need their dictionary
   `.txt` in the same directory.
3. Official models are verified against the SHA-256 values in `catalog.json`;
   custom models can use a sidecar `<model>.onnx.sha256`.
4. Select the detection / recognition / classification model in the main panel.
5. Apply and save.

# Use from another add-on

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # rapidOcr is not installed or not enabled.
    ...

# recognize() loads the engine on first use; NO_MODEL if no usable model.
result = service.recognize(image_bytes, timeout=30.0)
for line in result.lines:
    print(line.text, line.score, line.box)
```

`recognize()` must not be called on NVDA's main thread. Use
`recognizeAsync(image, callback)` or a worker thread. See
`docs/DevGuide-EN.md` for the full contract.

# Privacy

- No network access at runtime, no telemetry.
- Recognized text is not written to the NVDA log.
- Models and the model index live under NVDA's configuration directory.
- SHA-256 verification is an integrity check only.

# Troubleshooting

| Symptom | Fix |
|---|---|
| No usable model / `NO_MODEL` | Import detection and recognition models; recognition models need their dictionary |
| Model shows "verification failed" | The file does not match the official SHA-256; re-download it or use a sidecar hash |
| Add-on missing in settings | Check NVDA ≥ 2026.3, enable the add-on, restart NVDA |
| DirectML unavailable | The engine falls back to CPU; diagnostics shows the reason |
| `MSVCP140_1.dll` missing | Install Microsoft Visual C++ 2015-2022 Redistributable (x64) |

# Version and license

Current version: 1.0.0. License: GPL-2.0-or-later; see `COPYING.txt` and
`NOTICE.md` in the repository.

Model attribution, conversion statement, and licenses: `NOTICE.md` and
`COPYING.txt`.

[![powered by dsh](../dsh-badge.png)](https://github.com/deepseek-ai/deepseek-harness)
