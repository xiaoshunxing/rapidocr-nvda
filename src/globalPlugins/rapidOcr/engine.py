"""RapidOCR engine wrapper.

Design notes
------------
* Official API only: ``from rapidocr import RapidOCR`` and ``RapidOCR(params=...)``.
* Enum-typed parameters (``ocr_version`` / ``model_type`` / ``lang_type``) are
  converted to RapidOCR's own enums; everything else stays a plain value.
* Advanced overrides equal to ``-1`` (numeric) or ``""`` (boolean/enum) are
  **not written**, so RapidOCR's default applies and a calling plug-in may
  supply the key at call time.  A non-default value is *locked*: caller params
  cannot override it.
* Some tuning values can be applied per call without rebuilding the engine
  (RapidOCR's ``__call__`` accepts ``text_score`` / ``box_thresh`` /
  ``unclip_ratio`` / ``return_word_box``); the rest rebuild a cached engine.
* Everything is lazy: numpy/rapidocr are imported on first use only.
* One worker thread serialises inference; callers wait with a timeout.
"""

from __future__ import annotations

import queue
import sys
import threading
import time
from dataclasses import dataclass

from . import bootstrap

#: advanced setting name -> (RapidOCR param key, python type)
ADVANCED_TO_PARAMS: dict[str, tuple[str, type]] = {
    "textScore": ("Global.text_score", float),
    "maxSideLen": ("Global.max_side_len", int),
    "minSideLen": ("Global.min_side_len", int),
    "minHeight": ("Global.min_height", int),
    "widthHeightRatio": ("Global.width_height_ratio", float),
    "preprocess": ("Global.use_preprocess_img", bool),
    "verticalPadding": ("Global.use_vertical_padding", bool),
    "returnWordBox": ("Global.return_word_box", bool),
    "detThresh": ("Det.thresh", float),
    "detBoxThresh": ("Det.box_thresh", float),
    "detUnclipRatio": ("Det.unclip_ratio", float),
    "detLimitSideLen": ("Det.limit_side_len", int),
    "detMaxCandidates": ("Det.max_candidates", int),
    "detLimitType": ("Det.limit_type", str),
    "detScoreMode": ("Det.score_mode", str),
    "useDilation": ("Det.use_dilation", bool),
    "clsThresh": ("Cls.cls_thresh", float),
    "clsBatchNum": ("Cls.cls_batch_num", int),
    "recBatchNum": ("Rec.rec_batch_num", int),
    "intraOpNumThreads": ("EngineConfig.onnxruntime.intra_op_num_threads", int),
    "interOpNumThreads": ("EngineConfig.onnxruntime.inter_op_num_threads", int),
}

#: Engine params that RapidOCR also accepts as per-call keyword arguments.
CALL_KWARG_MAP = {
    "Global.text_score": "text_score",
    "Det.box_thresh": "box_thresh",
    "Det.unclip_ratio": "unclip_ratio",
    "Global.return_word_box": "return_word_box",
}

#: Param keys a calling plug-in is allowed to override when this add-on did
#: not lock them via a non-default advanced setting.
CALLER_ALLOWED_KEYS = frozenset(key for key, _ in ADVANCED_TO_PARAMS.values())

#: rapidocr param key -> python type (used to coerce per-call overrides).
ADVANCED_TO_PARAMS_KIND = {key: kind for key, kind in ADVANCED_TO_PARAMS.values()}

_ENUM_CACHE: dict | None = None


def plan_caller_overrides(engine_params: dict, caller_params: dict | None):
    """Decide how call-time overrides are applied.

    * a key locked by a non-default advanced setting stays ignored,
    * keys RapidOCR accepts per call become keyword arguments,
    * the remaining unlocked keys require an engine rebuild (returned extra).

    Returns ``(extra_engine_params, call_kwargs, ignored_keys)``.
    """
    extra_engine: dict = {}
    call_kwargs: dict = {}
    ignored: list[str] = []
    for key, value in (caller_params or {}).items():
        if key not in CALLER_ALLOWED_KEYS:
            ignored.append(key)
            continue
        if key in engine_params:  # locked by a non-default advanced setting
            ignored.append(key)
            continue
        if _is_unset(value):
            continue
        kwarg = CALL_KWARG_MAP.get(key)
        if kwarg:
            call_kwargs[kwarg] = _coerce(ADVANCED_TO_PARAMS_KIND.get(key, str), value)
        else:
            extra_engine[key] = value
    return extra_engine, call_kwargs, ignored


class EngineError(RuntimeError):
    """Raised for engine level failures; carries a stable code."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _rapidocr_enums() -> dict | None:
    """Return RapidOCR enum classes (cached), or ``None`` when unavailable."""
    global _ENUM_CACHE
    if _ENUM_CACHE is not None:
        return _ENUM_CACHE
    try:
        from rapidocr.utils.typings import (  # type: ignore[import-not-found]
            LangCls,
            LangDet,
            LangRec,
            ModelType,
            OCRVersion,
        )
    except Exception:
        return None
    _ENUM_CACHE = {
        "ocr_version": {member.value: member for member in OCRVersion},
        "model_type": {member.value: member for member in ModelType},
        "lang_det": {member.value: member for member in LangDet},
        "lang_cls": {member.value: member for member in LangCls},
        "lang_rec": {member.value: member for member in LangRec},
    }
    return _ENUM_CACHE


def _is_unset(value) -> bool:
    if value is None:
        return True
    if isinstance(value, bool):
        return False
    if isinstance(value, (int, float)):
        return float(value) == -1.0
    if isinstance(value, str):
        return value.strip() == ""
    return False


def _coerce(kind: type, value):
    if kind is bool:
        if isinstance(value, bool):
            return value
        return str(value).strip().lower() in ("1", "true", "yes", "on")
    if kind is int:
        return int(value)
    if kind is float:
        return float(value)
    return str(value)


def _enum_for(task: str, field: str, value: str | None):
    enums = _rapidocr_enums()
    if enums is None or not value:
        return value
    if field == "ocr_version":
        return enums["ocr_version"].get(value, value)
    if field == "model_type":
        return enums["model_type"].get(value, value)
    if field == "lang_type":
        key = {"det": "lang_det", "cls": "lang_cls", "rec": "lang_rec"}[task]
        return enums[key].get(value, value)
    return value


_DML_CACHE: dict | None = None
_DML_OPTIONS_PATCHED = False


def _windows_build() -> int:
    try:
        return int(sys.getwindowsversion().build)
    except Exception:
        return 0


def dml_status() -> dict:
    """Report DirectML runtime availability (cached for the process)."""
    global _DML_CACHE
    if _DML_CACHE is not None:
        return dict(_DML_CACHE)
    status = {"available": False, "providers": [], "version": None, "reason": ""}
    try:
        import onnxruntime as ort  # imported lazily

        status["version"] = getattr(ort, "__version__", None)
        providers = list(ort.get_available_providers())
        status["providers"] = providers
        if "DmlExecutionProvider" not in providers:
            status["reason"] = (
                "The current runtime does not include DirectML (onnxruntime-directml is required)."
            )
        elif _windows_build() < 18362:
            status["reason"] = (
                f"Windows Build {_windows_build()} is lower than 18362; DirectML is unavailable."
            )
        else:
            status["available"] = True
    except Exception as exc:  # pragma: no cover - environment dependent
        status["reason"] = f"Unable to check onnxruntime:{exc}"
    _DML_CACHE = dict(status)
    return dict(status)


def reset_dml_status_cache() -> None:
    """Used by tests / diagnostics after swapping runtimes."""
    global _DML_CACHE
    _DML_CACHE = None


def _patch_dml_provider_options() -> None:
    """Convert RapidOCR's OmegaConf ``dml_ep_cfg`` to a plain dict.

    onnxruntime's Python API only accepts ``(provider, dict)`` tuples; RapidOCR
    3.10 hands over an OmegaConf DictConfig, which makes ORT silently fall back
    to CPU.  The shim only converts the options object at the boundary; the
    inference path remains RapidOCR's official API.
    """
    global _DML_OPTIONS_PATCHED
    if _DML_OPTIONS_PATCHED:
        return
    try:
        from rapidocr.inference_engine.onnxruntime import provider_config as pc

        original = pc.ProviderConfig.dml_ep_cfg
        if getattr(original, "_rapidocr_dict_shim", False):
            _DML_OPTIONS_PATCHED = True
            return

        def dml_ep_cfg(self):
            value = original(self)
            if value is None:
                return None
            try:
                return dict(value)
            except Exception:
                return value

        dml_ep_cfg._rapidocr_dict_shim = True
        pc.ProviderConfig.dml_ep_cfg = dml_ep_cfg
        _DML_OPTIONS_PATCHED = True
    except Exception:  # pragma: no cover - leave RapidOCR untouched
        pass


def build_engine_params(
    selection: dict,
    advanced: dict,
    model_root,
    *,
    use_dml: bool = False,
    dml_device_id: int = -1,
) -> dict:
    """Build the official ``params`` dict for ``RapidOCR(params=...)``.

    ``selection`` maps ``det``/``rec``/``cls`` to ``ModelEntry`` (or ``None``).
    ``advanced`` is the merged advanced-overrides dict.
    ``use_dml`` requests DirectML as the primary execution provider; a negative
    ``dml_device_id`` means "automatic" (adapter 0).
    """
    params: dict = {"Global.model_root_dir": str(model_root)}
    det = selection.get("det")
    rec = selection.get("rec")
    cls = selection.get("cls")
    params["Global.use_det"] = det is not None
    params["Global.use_rec"] = rec is not None
    params["Global.use_cls"] = cls is not None

    for task, entry, prefix in (("det", det, "Det"), ("rec", rec, "Rec"), ("cls", cls, "Cls")):
        if entry is None:
            continue
        params[f"{prefix}.model_path"] = str(entry.path)
        if entry.ocr_version:
            params[f"{prefix}.ocr_version"] = _enum_for(task, "ocr_version", entry.ocr_version)
        if entry.model_type:
            params[f"{prefix}.model_type"] = _enum_for(task, "model_type", entry.model_type)
        if entry.lang and entry.lang != "multi":
            params[f"{prefix}.lang_type"] = _enum_for(task, "lang_type", entry.lang)
    if rec is not None and rec.dict_path is not None:
        params["Rec.rec_keys_path"] = str(rec.dict_path)

    for name, (key, kind) in ADVANCED_TO_PARAMS.items():
        value = advanced.get(name)
        if _is_unset(value):
            continue
        params[key] = _coerce(kind, value)

    if use_dml:
        try:
            device = int(dml_device_id)
        except (TypeError, ValueError):
            device = -1
        if device < 0:
            device = 0
        params["EngineConfig.onnxruntime.use_dml"] = True
        params["EngineConfig.onnxruntime.dml_ep_cfg"] = {"device_id": device}
    return params


def _params_signature(params: dict) -> tuple:
    return tuple(sorted((key, str(value)) for key, value in params.items()))


def _map_output(output, models: dict) -> dict:
    txts = list(getattr(output, "txts", None) or ())
    scores = [float(score) for score in (getattr(output, "scores", None) or ())]
    raw_boxes = getattr(output, "boxes", None)
    boxes = raw_boxes.tolist() if hasattr(raw_boxes, "tolist") else list(raw_boxes or [])
    lines = []
    for index, text in enumerate(txts):
        lines.append(
            {
                "text": str(text),
                "score": scores[index] if index < len(scores) else 0.0,
                "box": boxes[index] if index < len(boxes) else None,
            }
        )
    image = getattr(output, "img", None)
    image_size = (
        list(image.shape[:2][::-1]) if image is not None and hasattr(image, "shape") else None
    )
    return {
        "text": "\n".join(txts),
        "lines": lines,
        "texts": txts,
        "scores": scores,
        "elapsed": float(getattr(output, "elapse", 0.0) or 0.0),
        "imageSize": image_size,
        "wordResults": getattr(output, "word_results", None),
        "models": models,
    }


@dataclass
class _Job:
    image: object
    params: dict | None
    done: threading.Event
    result: dict | None = None
    error: BaseException | None = None
    cancelled: bool = False


class EngineManager:
    def __init__(self, library, settings_provider):
        self.library = library
        self._settings = settings_provider
        self._lock = threading.RLock()
        self._engines: dict[tuple, object] = {}
        self._engine_order: list[tuple] = []
        self._queue: queue.Queue[_Job] = queue.Queue()
        self._worker: threading.Thread | None = None
        self._loaded_at: float | None = None
        self._last_error: str | None = None
        self._last_ignored: list[str] = []
        self._dml_requested = False
        self._dml_fallback_reason: str | None = None
        self._stats = {"calls": 0, "failures": 0, "lastMs": None}

    # ------------------------------------------------------------- settings
    def _settings_snapshot(self) -> dict:
        try:
            return dict(self._settings() or {})
        except Exception:
            return {}

    def selection(self) -> dict:
        settings = self._settings_snapshot()
        det, rec, cls = self.library.resolve_selection(
            det_model=settings.get("detModel", ""),
            rec_model=settings.get("recModel", ""),
            cls_model=settings.get("clsModel", "off"),
        )
        return {"det": det, "rec": rec, "cls": cls}

    # ---------------------------------------------------------------- state
    def is_loaded(self) -> bool:
        return bool(self._engines)

    def status(self) -> dict:
        selection = self.selection()
        return {
            "loaded": self.is_loaded(),
            "loadedAt": self._loaded_at,
            "models": {
                task: ((entry.key or entry.path.name) if entry else None)
                for task, entry in selection.items()
            },
            "lastError": self._last_error,
            "ignoredCallerParams": list(self._last_ignored),
            "device": self.dml_status(),
            "stats": dict(self._stats),
        }

    def dml_status(self) -> dict:
        status = dml_status()
        settings = self._settings_snapshot()
        advanced = settings.get("advanced") or {}
        try:
            device_id = int(advanced.get("dmlDeviceId", -1))
        except (TypeError, ValueError):
            device_id = -1
        status.update(
            {
                "requested": bool(settings.get("useDml", False)),
                "deviceId": device_id if device_id >= 0 else 0,
                "fallbackReason": self._dml_fallback_reason,
            }
        )
        return status

    def invalidate(self) -> None:
        with self._lock:
            self._engines.clear()
            self._engine_order.clear()
            self._loaded_at = None
            self._dml_fallback_reason = None

    def preload(self) -> None:
        threading.Thread(target=self._safe_preload, name="rapidOcrPreload", daemon=True).start()

    def _safe_preload(self) -> None:
        try:
            self._get_engine({})
        except EngineError as exc:
            self._last_error = f"{exc.code}: {exc.message}"

    # -------------------------------------------------------------- prepare
    def _prepare(self, caller_params: dict | None):
        selection = self.selection()
        det, rec = selection.get("det"), selection.get("rec")
        if det is None or rec is None:
            missing = [
                label
                for label, entry in (("Detection model", det), ("Recognition model", rec))
                if entry is None
            ]
            raise EngineError(
                "NO_MODEL",
                "No model available: "
                + ", ".join(missing)
                + ". Import local models in Settings -> RapidOCR -> Model Management.",
            )

        settings = self._settings_snapshot()
        advanced = settings.get("advanced") or {}
        model_root = settings.get("modelRoot") or (bootstrap.data_dir() / "models")
        use_dml = bool(settings.get("useDml", False))

        base = build_engine_params(selection, advanced, model_root)
        extra_engine, call_kwargs, ignored = plan_caller_overrides(base, caller_params)
        self._last_ignored = ignored
        cpu_params = dict(base)
        cpu_params.update(extra_engine)

        self._dml_requested = use_dml
        self._dml_fallback_reason = None
        if not use_dml:
            return self._get_or_build(cpu_params), call_kwargs

        status = dml_status()
        if not status.get("available"):
            self._dml_fallback_reason = status.get("reason") or "DirectML is not available."
            return self._get_or_build(cpu_params), call_kwargs

        _patch_dml_provider_options()
        try:
            device_id = int(advanced.get("dmlDeviceId", -1))
        except (TypeError, ValueError):
            device_id = -1
        dml_base = build_engine_params(
            selection, advanced, model_root, use_dml=True, dml_device_id=device_id
        )
        dml_extra, dml_kwargs, _ = plan_caller_overrides(dml_base, caller_params)
        merged_dml = dict(dml_base)
        merged_dml.update(dml_extra)
        try:
            engine = self._get_or_build(merged_dml)
        except EngineError as exc:
            self._dml_fallback_reason = (
                f"DirectML initialization failed; falling back to CPU: {exc}"
            )
            engine = self._get_or_build(cpu_params)
        return engine, dml_kwargs or call_kwargs

    def _get_or_build(self, params: dict):
        signature = _params_signature(params)
        with self._lock:
            cached = self._engines.get(signature)
            if cached is not None:
                return cached
            try:
                from rapidocr import RapidOCR  # imported lazily on purpose
            except Exception as exc:  # pragma: no cover - environment failure
                raise EngineError("INTERNAL", f"Unable to import RapidOCR:{exc}") from exc
            try:
                engine = RapidOCR(params=params)
            except Exception as exc:
                self._stats["failures"] += 1
                self._last_error = f"Engine initialization failed:{exc}"
                raise EngineError("INTERNAL", f"Engine initialization failed:{exc}") from exc
            self._engines[signature] = engine
            self._engine_order.append(signature)
            while len(self._engine_order) > 2:
                oldest = self._engine_order.pop(0)
                self._engines.pop(oldest, None)
            self._loaded_at = time.time()
            self._last_error = None
            return engine

    def _get_engine(self, caller_params: dict | None):
        engine, _ = self._prepare(caller_params)
        return engine

    # ---------------------------------------------------------------- calls
    def recognize(self, image, params: dict | None = None, timeout: float = 30.0) -> dict:
        if not self._worker or not self._worker.is_alive():
            self._worker = threading.Thread(
                target=self._worker_loop, name="rapidOcrWorker", daemon=True
            )
            self._worker.start()
        job = _Job(image=image, params=params, done=threading.Event())
        self._queue.put(job)
        if not job.done.wait(timeout):
            job.cancelled = True
            raise EngineError("TIMEOUT", f"Recognition timeout ({timeout:.0f} s)")
        if job.error is not None:
            if isinstance(job.error, EngineError):
                raise job.error
            raise EngineError("INTERNAL", f"Identification failed:{job.error}")
        return job.result

    def _worker_loop(self) -> None:
        while True:
            job = self._queue.get()
            if job.cancelled:
                job.done.set()
                continue
            try:
                engine, call_kwargs = self._prepare(job.params)
                selection = self.selection()
                models = {
                    task: ((entry.key or entry.path.name) if entry else None)
                    for task, entry in selection.items()
                }
                started = time.time()
                output = engine(job.image, **call_kwargs)
                elapsed = time.time() - started
                job.result = _map_output(output, models)
                job.result["wallMs"] = int(elapsed * 1000)
                self._stats["calls"] += 1
                self._stats["lastMs"] = job.result["wallMs"]
            except BaseException as exc:  # noqa: BLE001 - delivered to caller
                job.error = exc
                self._stats["failures"] += 1
                self._last_error = str(exc)
            finally:
                job.done.set()
