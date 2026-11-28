# Contributing

Thanks for helping improve rapidocr-nvda.

## Before you start

- Read the [Code of Conduct](CODE_OF_CONDUCT.md).
- For security issues, follow [SECURITY.md](SECURITY.md) instead of opening a
  public issue.
- The add-on is Windows-only and runs inside NVDA's 64-bit Python 3.13.

## Development setup

Prerequisites: Python 3.13 (x64), Git, Windows PowerShell 5.1+.

```powershell
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File tools\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe
```

The vendored runtime in `addon\globalPlugins\rapidOcr\lib` is generated and is
not committed.

## Checks

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Unit
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -A11y
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -I18n
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Sanitize
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Badges
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Package
```

`-All` runs all local checks. The engine matrix needs about 930 MB of models and
is documented in [docs/en/testing.md](docs/en/testing.md).

## Rules

- **No runtime network access.** Do not add HTTP clients, downloaders, update
  checks, or telemetry to the add-on.
- **Do not log recognized text.** Diagnostics may include paths, model names,
  timings, and error codes, but not OCR output.
- **Accessibility first.** Use native wx controls, preceding `StaticText` labels,
  `wx.StaticBoxSizer` groups, standard dialog buttons, and Esc/Enter behavior.
  Run `tools/check_a11y.py`.
- **Translations.** English is the source language. Wrap user-visible strings in
  `_()`, call `addonHandler.initTranslation()` in every module that uses it, and
  update `addon/locale/zh_CN/LC_MESSAGES/nvda.po`. See
  [docs/en/translation.md](docs/en/translation.md).
- **Public pages.** Every public Markdown page ends with the official dsh badge.
  Run `tools/check_badges.py`.
- **Keep the diff focused.** One logical change per pull request; update tests
  and documentation with behavior changes.

## Pull requests

- Describe the user-visible change and the test evidence.
- For accessibility changes, include the exact NVDA announcement or a manual
  checklist result.
- By contributing, you agree that your contribution is licensed under
  GPL-2.0-or-later and that you have the right to submit it (Developer
  Certificate of Origin 1.1: sign off commits with `git commit -s`).

## Project layout

- `addon/` - package root (manifest, docs source, licenses, models, code).
- `addon/globalPlugins/rapidOcr/` - core add-on package.
- `tests/` - unit, engine matrix, and consumer add-on tests.
- `tools/` - build, test, i18n, docs, and release scripts.
- `docs/en/`, `docs/zh-CN/` - documentation sources.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
