# Privacy

rapidocr-nvda is designed to work without a network connection.

- **No runtime network access.** The add-on does not import an HTTP client in
  its runtime code path. It does not download models, check for updates, or
  contact a telemetry endpoint.
- **No telemetry.** No analytics, crash reporting, or usage statistics.
- **Recognized text is not written to the log.** Log messages include model
  names, paths, timings, and error codes, but not OCR output. The diagnostics
  dialog follows the same rule.
- **Screenshots stay local.** Recognition reads the image from NVDA's navigator
  object or from a file you provide; the bytes are never sent anywhere.
- **Data locations.** Models and the model index live under NVDA's configuration
  directory (`%configPath%\rapidOcr`). The add-on does not write to the NVDA
  installation directory.
- **Model files are user data.** Imported models may come from any source; the
  optional SHA-256 check is an integrity check, not a provenance guarantee.

If you share an NVDA log in a bug report, review it first; NVDA itself may log
other application content. The rapidOcr-specific lines do not contain recognized
text.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
