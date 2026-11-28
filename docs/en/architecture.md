# Architecture

## Layers

```text
UI        settings_panel / model_dialog / advanced_dialog / diagnostics
          testui (standard build): gesture, ContentRecognizer, result output
Service   RapidOcrService: apiVersion 1, sync/async recognize, events
Engine    EngineManager: parameter mapping, engine cache, one worker thread, timeout
Models    ModelLibrary + Catalog: scan, import, verify, delete, resolve selection
Runtime   addon/globalPlugins/rapidOcr/lib: rapidocr, onnxruntime-directml,
          numpy, opencv, shapely, pyclipper, python-bidi, ...
```

The core (models, engine, service, settings) does not import the recognition
UI. The standard build ships both; the `service` profile ships the core only.

## Lifecycle

1. `addon/globalPlugins/rapidOcr/__init__.py` calls `bootstrap.prepare()` before
   importing the runtime modules. `bootstrap` appends `lib/` to `sys.path`,
   sets OpenBLAS/OMP thread limits, and runs preflight checks.
2. `GlobalPlugin.__init__` registers the settings panel and the service, then
   optionally preloads the engine.
3. `terminate()` unregisters the panel/service and emits `serviceGone`.

The add-on is disabled on the secure desktop.

## Threading

- The engine owns one worker thread. `recognize()` submits a job and waits with
  a timeout (default 30 s); it must not be called on NVDA's main thread.
- `recognizeAsync()` runs recognition on a background thread and dispatches the
  callback on NVDA's main thread.
- UI settings changes call `engine.invalidate()`; the next recognition rebuilds
  the engine.
- The engine cache key includes the selected model paths and the effective
  parameters. A rebuild is needed when either changes.

## Model library

- Default root: `%configPath%\rapidOcr\models`; configurable to any local path.
- `catalog.json` describes 42 official models: task, OCR version, language,
  model type, file name, size, SHA-256, dictionary file, and source URL.
- `ModelLibrary.scan()` recursively finds `*.onnx`, identifies official models
  by file name, guesses unknown models, resolves the recognition dictionary,
  and computes/validates SHA-256.
- `requireVerified` controls whether unverified models may be selected.
- `import_files()` copies into `det/`, `rec/`, or `cls/`, verifies, deduplicates,
  and commits with a staging directory.

## CPU and DirectML

- The runtime is `onnxruntime-directml`, which provides both `DmlExecutionProvider`
  and `CPUExecutionProvider`.
- CPU is the default. The settings checkbox requests DirectML; the advanced
  parameter selects the DXGI adapter index.
- If DirectML is unavailable or engine construction fails, the engine rebuilds
  with CPU parameters and records the fallback reason in diagnostics.
- A compatibility shim converts RapidOCR's OmegaConf `dml_ep_cfg` object to a
  plain dict before passing it to ONNX Runtime.

## Service contract

- Registered as `builtins._rapidOcrService` and as the
  `rapid_ocr_service` module.
- `apiVersion` only grows; existing methods keep their signatures.
- Errors use `RapidOcrError.code` with stable codes.
- Events: `modelsChanged`, `serviceGone`.

See [api.md](api.md) for the full contract.

## Coexistence with other add-ons

- No ports, no HTTP server.
- The standard build uses `NVDA+Shift+R`; it does not hijack `NVDA+R`.
- The service key is unique.
- The vendored runtime is appended to `sys.path`; diagnostics show the actual
  `numpy`/`onnxruntime` paths if another add-on already loaded a different
  version.

## Failure modes

- Native crash in ONNX Runtime/OpenCV can take NVDA down; this is a documented
  V1 risk. The service API is designed so a future optional subprocess backend
  can replace the in-process engine without changing callers.
- Missing MSVCP140_1.dll is reported by preflight and diagnostics.
- Missing models raise `NO_MODEL`; invalid models are excluded or reported as
  unusable.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
