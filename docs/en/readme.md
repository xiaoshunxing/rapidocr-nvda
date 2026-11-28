# rapidOcr for NVDA

Local, offline OCR inside NVDA, powered by RapidOCR and ONNX Runtime.

## Requirements

- Windows 10/11, 64-bit.
- NVDA 2026.3 or later.
- Microsoft Visual C++ 2015-2022 Redistributable (x64).

## Install

1. Download `rapidOcr-1.0.0.nvda-addon`.
2. In NVDA: Tools → Add-on Store → Install from file…, select the file.
3. Restart NVDA.

A minimal PP-OCRv6 tiny detection/recognition model is bundled. It works out of
the box but has lower accuracy than larger models and does not support Japanese.

## Recognize

Move the navigator object to the content you want to read, then press
**NVDA+Shift+R**. The result window supports arrow keys, Enter to activate the
mouse position, and Escape to close.

The standard build does not replace NVDA's built-in Windows OCR. `NVDA+R`
remains Windows OCR.

## Settings

**NVDA Settings → RapidOCR** contains:

- **Service and integration**: enable the service, expose it to other add-ons,
  preload models at startup.
- **Model library**: model directory, summary, model management, rescan.
- **Model selection**: detection, recognition, and classification models.
- **Performance**: DirectML checkbox and device index.
- **Advanced parameters**: four tabs; `-1` means "official default / caller
  decides".
- **Diagnostics**: runtime, providers, device, model status, fallback reason.
  It never includes recognized text.

## Model management

Import `.onnx` files; recognition models also need their dictionary `.txt` in
the same directory. Official models are verified against the built-in SHA-256
catalog. Custom models can use a sidecar `<model>.onnx.sha256` file.

The default library is `%configPath%\rapidOcr\models`. It can point to any local
directory, including a shared drive for offline deployment.

## Other add-ons

The service is available as `builtins._rapidOcrService` and as the
`rapid_ocr_service` module. See [api.md](api.md).

## Privacy

No network access at runtime, no telemetry, and no recognized text in the NVDA
log. See [privacy.md](privacy.md).

## Troubleshooting

See [troubleshooting.md](troubleshooting.md). The diagnostics dialog is the
fastest way to check the runtime, model state, and DirectML fallback reason.

## License

GPL-2.0-or-later. Bundled third-party components and model weights are listed
in `addon/licenses/NOTICE.md` and `addon/licenses/bundled-models.md`.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
