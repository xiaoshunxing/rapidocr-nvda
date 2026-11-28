# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[Semantic Versioning](https://semver.org/).

## [1.0.0] - 2026-11-28

### Added

- Stable service API for other NVDA add-ons (`apiVersion = 1`) with synchronous
  and asynchronous recognition, cancellation, status, model listing, and events.
- Local model library with 42 official model metadata entries, optional SHA-256
  verification, sidecar hashes for custom models, import/remove/scan, and disk
  usage reporting.
- Bundled PP-OCRv6 tiny detection/recognition model and dictionary.
- CPU and DirectML backends with automatic CPU fallback and device selection.
- Accessible settings panel, model manager, advanced parameters, and diagnostics.
- English source strings plus a Simplified Chinese (`zh_CN`) translation.
- English and Chinese documentation, a generated add-on help page, and a
  reproducible package build.
- CI checks for unit tests, accessibility, i18n, sanitization, badges, package
  contents, and release artifacts.

### Changed

- The public build is a single standard package (recognition UI + service API).
  The `service` profile remains available for integrators but is not published.
- Diagnostics and model problems use stable codes in addition to messages.
- The default build version is now `1.0.0`; `minimumNVDAVersion` is `2026.3.0`
  and `lastTestedNVDAVersion` is `2026.3.1`.

### Fixed

- Added the missing `addonHandler.initTranslation()` calls to the settings,
  model, advanced, diagnostics, and test-UI modules. Without them, module-level
  `_()` constants raised `NameError` during import and the settings panel was
  silently not registered.
- Removed hard-coded local build paths from the PowerShell scripts.
- Corrected the tqdm license metadata and added a notice for the bundled tiny
  model artifacts.

## [0.6.1]

- Streamlined the model library summary; moved the full list to the model
  manager.
- Shorter labels with explanatory tooltips while keeping accessible names.

## [0.6.0]

- DirectML inference with automatic CPU fallback and a device index option.
- Diagnostics show runtime version, providers, selected device, and fallback
  reason.

## [0.5.0]

- Named `wx.StaticBoxSizer` groups so NVDA announces section names.
- Accessibility static checks and a manual verification checklist.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
