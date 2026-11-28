# Developer Guide (English)

## 1. Layout

```text
src/manifest.ini
src/globalPlugins/rapidOcr/     # core
  bootstrap.py                  # sys.path, preflight, paths
  config_spec.py                # config.conf spec
  catalog.py / catalog.json     # 42 official model metadata entries
  model_library.py              # scan/import/verify/remove/select
  engine.py                     # RapidOCR wrapper, params, worker, CPU/DML
  service.py                    # public service API
  settings_panel.py             # settings
  model_dialog.py               # model manager
  advanced_dialog.py            # advanced parameters
  diagnostics.py                # diagnostics report
src/doc/{zh_CN,en}/readme.md    # user manuals
src/locale/zh_CN/               # nvda.po + manifest.ini
src/models/bundled/             # 3 bundled test models
src/licenses/                   # third-party licenses + test-model notice
scripts/                        # build/check/docs/fetch
tests/                          # unit/engine/package tests
docs/                           # dev guide, release process, release notes
```

## 2. Architecture

```text
UI        settings_panel / model_dialog / advanced_dialog / diagnostics
Service   RapidOcrService: apiVersion=1, sync/async, cancel, status, events
Engine    EngineManager: param mapping, engine cache, one worker, timeout
Models    ModelLibrary + Catalog: scan/import/verify/remove/select
Runtime   src/globalPlugins/rapidOcr/lib: rapidocr, onnxruntime-directml,
          numpy, opencv, shapely, pyclipper, python-bidi, ...
```

The add-on is a pure service; there is no recognition command or result window.

## 3. Service API

- Discovery: `builtins._rapidOcrService` or `import rapid_ocr_service`.
- `apiVersion = 1`; additive only.
- Methods: `isReady()`, `getStatus()`, `listModels()`, `rescanModels()`,
  `recognize(image, params=None, timeout=30)`,
  `recognizeAsync(image, callback, params=None, timeout=30)`, `cancel(token)`,
  `subscribe(event, cb)`, `unsubscribe(id)`.
- `recognize()` must not run on NVDA's main thread; `recognizeAsync()` dispatches
  the callback on the main thread.
- `params` only overrides keys left at `-1` / "follow official default".
- Error codes: `NOT_READY`, `NO_MODEL`, `MODEL_INVALID`, `VERIFY_FAILED`, `BUSY`,
  `TIMEOUT`, `CANCELLED`, `INTERNAL`.
- `listModels()` includes `problemCodes`: `HASH_MISMATCH`, `EMPTY_FILE`,
  `UNREADABLE`, `MISSING_DICT`, `MISSING_MODEL`.

`isReady()` means the engine has loaded (first recognition or preload); it is not
a model-availability check. Call `recognize()` and handle `NO_MODEL`, or inspect
`listModels()` / `getStatus()["models"]`.

## 4. Model library

- Default: `%configPath%\rapidOcr\models`; any local directory is allowed.
- Recursively scans `*.onnx`; official files are identified by the catalog.
- Recognition models need a dictionary: catalog name → `<model>.txt` →
  `dict.txt` → the only `.txt` in the same directory.
- Verification is optional; official models compare SHA-256 with `catalog.json`;
  custom models can use `<model>.onnx.sha256`; `requireVerified` controls whether
  unverified models are selectable.
- Bundled test models: tiny det/rec/dict under `src/models/bundled`; UI label is
  "Test model".
- Official model links are in the README and `src/doc/*/readme.md`.

## 5. Engine and parameters

- Official API: `from rapidocr import RapidOCR` with explicit `model_path`.
- `build_engine_params()` maps advanced settings; enums are converted.
- `-1` (numeric) / `""` (bool/enum) = not written; official default or caller
  decides.
- One worker thread with timeout; `invalidate()` rebuilds on the next call.
- CPU/DirectML: `onnxruntime-directml` provides both; fallback to CPU on failure;
  `dml_ep_cfg` is converted to a plain dict for ONNX Runtime.

## 6. Configuration

`config.conf["rapidOcr"]`: `enabled`, `exposeService`, `preloadOnStart`,
`modelRoot`, `verifyModels`, `requireVerified`, `allowBundledFallback`,
`detModel`, `recModel`, `clsModel`, `lang`, `advanced` (JSON).

## 7. Accessibility

- Native wx controls; preceding `StaticText` labels; `wx.StaticBoxSizer` groups.
- Standard dialog buttons, `SetEscapeId`/`SetAffirmativeId`, initial focus.
- No `wx.SpinCtrlDouble`, `wx.DirPickerCtrl`, or `.SetName()` as a label.
- `python scripts/check_a11y.py`.

## 8. Build

```powershell
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File scripts\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe
python scripts\build_addon.py
```

The build copies `src/` to staging, adds `COPYING.txt`/`NOTICE.md`, generates
`doc/*/readme.html` and `nvda.mo`, validates the test models and licenses, and
writes `dist/rapidOcr-<version>.nvda-addon`.

## 9. Tests

```powershell
python -m pytest tests\unit -q
python scripts\check_a11y.py
python scripts\check_i18n.py
python scripts\check_sanitize.py
python scripts\check_badges.py
python scripts\build_addon.py
python -m pytest tests\test_package.py -q
```

Optional engine matrix (about 930 MB):

```powershell
python scripts\fetch_models.py --jobs 4
python scripts\make_fixtures.py
python -m pytest tests\engine -q -s
```

## 10. Localization

- English is the source language; wrap UI strings in `_()` and call
  `addonHandler.initTranslation()` in each module that uses `_()`.
- `src/locale/zh_CN/LC_MESSAGES/nvda.po`; update `Project-Id-Version`.
- `python scripts/i18n.py compile`; `scripts/check_i18n.py` verifies coverage.

## 11. Release

See [发布流程](发布流程.md) and [AGENTS.md](../AGENTS.md).

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
