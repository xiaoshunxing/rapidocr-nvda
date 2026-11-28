# Service API (apiVersion 1)

The add-on exposes a service object to other NVDA add-ons. The contract is
additive: `apiVersion` only grows and existing methods keep their signatures.

## Discovery

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # Not installed / disabled / on the secure desktop.
    ...
```

Equivalent:

```python
import rapid_ocr_service

service = rapid_ocr_service.getService()
```

## Recognize

```python
result = service.recognize(image, params=None, timeout=30.0)
```

- `image`: `bytes`, a file path, or a `numpy.ndarray` (BGR for 3 channels,
  BGRA for 4 channels).
- Must **not** be called on NVDA's main thread. Use `recognizeAsync()` or a
  worker thread.
- Returns an `OcrResult`:

| Field | Meaning |
|---|---|
| `text` | All lines joined with `\n` |
| `lines` | `list[OcrLine]` with `text`, `score`, `box` |
| `scores` | Per-line scores |
| `models` | Selected model file names |
| `elapsed` | Inference time in seconds |
| `wall_ms` | End-to-end time in milliseconds |
| `image_size` | `[width, height]` when available |
| `raw` | The underlying engine result |

## Async and cancellation

```python
def on_done(payload):
    if isinstance(payload, Exception):
        ...
    else:
        print(payload.text)

token = service.recognizeAsync(image_path, on_done)
service.cancel(token)
```

The callback runs on NVDA's main thread. `CANCELLED` is delivered as a
`RapidOcrError` if cancellation wins the race.

## Caller parameter overrides

`params` only affects keys that the user left at `-1` / "follow official
default" in the advanced settings. Locked keys are ignored; diagnostics expose
`getStatus()["engine"]["ignoredCallerParams"]`.

```python
service.recognize(image, params={"Global.text_score": 0.7, "Det.limit_side_len": 1200})
```

## Status and models

```python
service.getStatus()      # enabled/ready/engine/models/modelRoot/...
service.listModels()     # per-model metadata
service.rescanModels()   # rescan the library and emit modelsChanged
```

`listModels()` entries include:

`id`, `task`, `key`, `source` (`bundled`/`library`), `path`, `sizeBytes`,
`verified` (`True`/`False`/`None`), `usable`, `problems`, `problemCodes`.

`problemCodes` values: `HASH_MISMATCH`, `EMPTY_FILE`, `UNREADABLE`,
`MISSING_DICT`, `MISSING_MODEL`. `problems` contains English messages for
logging and diagnostics.

## Events

```python
sid = service.subscribe("modelsChanged", callback)
service.unsubscribe(sid)
```

Events: `modelsChanged`, `serviceGone`.

## Error codes

`RapidOcrError.code` is one of:

| Code | Meaning |
|---|---|
| `NOT_READY` | Service disabled or not initialized |
| `NO_MODEL` | No usable detection/recognition model |
| `MODEL_INVALID` | Model could not be loaded |
| `VERIFY_FAILED` | SHA-256 verification failed |
| `BUSY` | Worker busy (rare; the service queues work) |
| `TIMEOUT` | Recognition exceeded the timeout |
| `CANCELLED` | Cancelled by `cancel()` |
| `INTERNAL` | Unexpected failure, including calling `recognize()` on the main thread |

## Compatibility

- `apiVersion` is 1 for the 1.x series.
- New fields are additive; do not rely on exact dict key ordering.
- The service is process-local; it is not an HTTP API and opens no ports.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
