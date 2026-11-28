"""Stable public service API for other NVDA add-ons.

Other add-ons obtain the service object through::

    import builtins
    factory = getattr(builtins, "_rapidOcrService", None)
    service = factory() if factory else None

or equivalently ``import rapid_ocr_service; rapid_ocr_service.getService()``.

Contract rules
--------------
* ``apiVersion`` is an integer that only ever grows; methods are only added.
* ``recognize()`` must not be called from NVDA's main thread.  Use
  ``recognizeAsync()`` (callback is dispatched on the main thread) or call the
  synchronous method from your own worker thread.
* All failures are raised as :class:`RapidOcrError` with a stable ``code``.
* The service never performs network access.
"""

from __future__ import annotations

import builtins
import sys
import threading
import types
from dataclasses import dataclass, field

from .engine import CALLER_ALLOWED_KEYS, EngineError, EngineManager

API_VERSION = 1
SERVICE_FACTORY_ATTR = "_rapidOcrService"
MODULE_NAME = "rapid_ocr_service"

CODE_NOT_READY = "NOT_READY"
CODE_NO_MODEL = "NO_MODEL"
CODE_MODEL_INVALID = "MODEL_INVALID"
CODE_VERIFY_FAILED = "VERIFY_FAILED"
CODE_BUSY = "BUSY"
CODE_TIMEOUT = "TIMEOUT"
CODE_CANCELLED = "CANCELLED"
CODE_INTERNAL = "INTERNAL"


class RapidOcrError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(f"{code}: {message}")
        self.code = code
        self.message = message


@dataclass
class OcrLine:
    text: str
    score: float
    box: list | None = None


@dataclass
class OcrResult:
    text: str
    lines: list[OcrLine]
    scores: list[float]
    models: dict[str, str | None] = field(default_factory=dict)
    elapsed: float = 0.0
    wall_ms: int = 0
    image_size: list[int] | None = None
    raw: dict | None = None


class _Token:
    """Cancellation token returned by :meth:`RapidOcrService.recognizeAsync`."""

    def __init__(self):
        self._cancelled = threading.Event()

    @property
    def cancelled(self) -> bool:
        return self._cancelled.is_set()

    def cancel(self) -> None:
        self._cancelled.set()


class RapidOcrService:
    apiVersion = API_VERSION

    def __init__(self, engine: EngineManager, library, settings_provider):
        self._engine = engine
        self._library = library
        self._settings = settings_provider
        self._subscribers: dict[str, dict[int, object]] = {}
        self._subscription_id = 0
        self._lock = threading.RLock()

    # ------------------------------------------------------------- metadata
    def _settings_dict(self) -> dict:
        try:
            return dict(self._settings() or {})
        except Exception:
            return {}

    def _enabled(self) -> bool:
        return bool(self._settings_dict().get("enabled", True))

    def isReady(self) -> bool:
        return self._enabled() and self._engine.is_loaded()

    def getStatus(self) -> dict:
        settings = self._settings_dict()
        return {
            "apiVersion": API_VERSION,
            "enabled": bool(settings.get("enabled", True)),
            "ready": self._engine.is_loaded(),
            "engine": self._engine.status(),
            "models": self.listModels(),
            "modelRoot": str(settings.get("modelRoot") or (self._library.root)),
            "callerOverrideKeys": sorted(CALLER_ALLOWED_KEYS),
        }

    def listModels(self) -> list[dict]:
        result = []
        for entry in self._library.entries():
            result.append(
                {
                    "id": entry.id,
                    "task": entry.task,
                    "key": entry.key,
                    "source": entry.source,
                    "path": str(entry.path),
                    "sizeBytes": entry.size_bytes,
                    "verified": entry.verified,
                    "usable": entry.usable,
                    "problems": list(entry.problems),
                    "problemCodes": list(entry.problem_codes),
                }
            )
        return result

    def rescanModels(self) -> list[dict]:
        self._library.scan(force_hash=False)
        models = self.listModels()
        self._emit("modelsChanged", {"count": len(models)})
        return models

    # ----------------------------------------------------------------- ocr
    def recognize(self, image, params: dict | None = None, timeout: float = 30.0) -> OcrResult:
        if not self._enabled():
            raise RapidOcrError(
                CODE_NOT_READY, "The RapidOCR service has been disabled in the settings."
            )
        if threading.current_thread() is threading.main_thread():
            raise RapidOcrError(
                CODE_INTERNAL,
                "The recognize() function cannot be called from the main thread of NVDA; please use a background thread or the recognizeAsync() method instead.",
            )
        try:
            result = self._engine.recognize(image, params=params, timeout=timeout)
        except EngineError as exc:
            raise RapidOcrError(exc.code, exc.message) from exc
        lines = [
            OcrLine(text=line["text"], score=line["score"], box=line.get("box"))
            for line in result.get("lines", [])
        ]
        return OcrResult(
            text=result.get("text", ""),
            lines=lines,
            scores=result.get("scores", []),
            models=result.get("models", {}),
            elapsed=result.get("elapsed", 0.0),
            wall_ms=result.get("wallMs", 0),
            image_size=result.get("imageSize"),
            raw=result,
        )

    def recognizeAsync(self, image, callback, params: dict | None = None, timeout: float = 30.0):
        token = _Token()

        def run() -> None:
            try:
                if token.cancelled:
                    raise RapidOcrError(CODE_CANCELLED, "Recognition canceled.")
                result = self.recognize(image, params=params, timeout=timeout)
            except BaseException as exc:  # noqa: BLE001 - delivered to callback
                self._dispatch(callback, exc)
            else:
                self._dispatch(callback, result)

        thread = threading.Thread(target=run, name="rapidOcrAsync", daemon=True)
        thread.start()
        return token

    def cancel(self, token) -> None:
        if token is not None:
            token.cancel()

    # -------------------------------------------------------------- events
    def subscribe(self, event: str, callback) -> int:
        with self._lock:
            self._subscription_id += 1
            subscription = self._subscription_id
            self._subscribers.setdefault(event, {})[subscription] = callback
            return subscription

    def unsubscribe(self, subscription_id: int) -> None:
        with self._lock:
            for callbacks in self._subscribers.values():
                callbacks.pop(subscription_id, None)

    def _emit(self, event: str, payload: dict) -> None:
        with self._lock:
            callbacks = list(self._subscribers.get(event, {}).values())
        for callback in callbacks:
            try:
                self._dispatch(callback, payload)
            except Exception:
                pass

    @staticmethod
    def _dispatch(callback, payload) -> None:
        try:
            import queueHandler  # NVDA main-thread queue

            queueHandler.queueFunction(queueHandler.eventQueue, callback, payload)
            return
        except Exception:
            pass
        try:
            import wx  # type: ignore[import-not-found]

            wx.CallAfter(callback, payload)
            return
        except Exception:
            pass
        callback(payload)


# --------------------------------------------------------------- registry
def register(service: RapidOcrService) -> None:
    builtins.__dict__[SERVICE_FACTORY_ATTR] = lambda: service
    module = types.ModuleType(MODULE_NAME)
    module.apiVersion = API_VERSION  # type: ignore[attr-defined]
    module.getService = lambda: service  # type: ignore[attr-defined]
    module.RapidOcrError = RapidOcrError  # type: ignore[attr-defined]
    sys.modules[MODULE_NAME] = module


def unregister() -> None:
    builtins.__dict__.pop(SERVICE_FACTORY_ATTR, None)
    sys.modules.pop(MODULE_NAME, None)


def get_registered_service():
    factory = getattr(builtins, SERVICE_FACTORY_ATTR, None)
    try:
        return factory() if factory else None
    except Exception:
        return None
