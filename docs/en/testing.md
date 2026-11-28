# Testing

## Unit tests

```powershell
python -m pytest tests/unit -q
```

The unit suite does not require the vendored runtime. It covers the model
library, parameter mapping, configuration, error mapping, and service behavior.

## Static checks

```powershell
python tools/check_a11y.py
python tools/check_i18n.py
python tools/check_sanitize.py
python tools/check_badges.py
ruff check addon tools tests
ruff format --check addon tools tests
```

- `check_a11y.py`: forbidden composite controls, missing dialog buttons, missing
  labels/group headings.
- `check_i18n.py`: every module using `_()` calls `addonHandler.initTranslation()`;
  no CJK in packaged Python; catalogs cover all msgids.
- `check_sanitize.py`: no local absolute paths, internal role names, placeholder
  URLs, or moved planning documents.
- `check_badges.py`: every public Markdown page ends with the official dsh badge.

## Package tests

```powershell
python tools/build_addon.py
python -m pytest tests/test_package.py -q
```

These verify the manifest fields, documentation and locale files, license
files, bundled model hashes, profile contents, and package size.

## Engine matrix

```powershell
python tools/fetch_models.py --jobs 6
python tools/make_fixtures.py
python -m pytest tests/engine -q -s
```

This downloads about 930 MB of official models into `dev/models` and runs every
det/rec/cls model, the bundled pipeline, BGR ndarray input, blank images, and
CPU/DirectML parity. It is a manual/CI-dispatch job, not part of every PR.

## Real NVDA self-test

Close NVDA, then:

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_nvda_selftest.ps1
```

The script installs the built add-on into an isolated configuration directory,
optionally installs `tests/consumer_addon`, runs a recognition, and checks the
log for `RAPIDOCR-SELFTEST result=OK`, `panel=1`, `RAPIDOCR-CONSUMER OK`, and
unexpected errors. It never touches `%APPDATA%\nvda`.

## Manual checklist

- Settings panel appears and all four groups are announced.
- Model management: import (onnx + dict), delete, re-verify, open directory,
  rescan.
- Advanced parameters: four tabs, `-1` semantics, Esc/Enter, Tab order.
- Diagnostics: runtime, providers, selected device, fallback reason; no OCR text.
- Recognition: NVDA+Shift+R, result window, clipboard, browseable message,
  auto-refresh/say-all.
- CPU/DirectML switch and fallback; device index.
- Service API and consumer add-on.
- Secure desktop: add-on disabled.
- Coexistence with Windows OCR and other OCR add-ons; NVDA+R is not hijacked.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
