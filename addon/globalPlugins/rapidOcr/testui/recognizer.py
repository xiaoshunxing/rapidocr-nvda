"""ContentRecognizer implementation backed by the rapidOcr service."""

from __future__ import annotations

import ctypes
import threading

import addonHandler
from logHandler import log

from . import _get_core

addonHandler.initTranslation()

try:  # NVDA only
    from contentRecog import ContentRecognizer, LinesWordsResult, SimpleTextResult
except Exception:  # pragma: no cover - helper import for tooling
    ContentRecognizer = object  # type: ignore[assignment]

    class LinesWordsResult:  # type: ignore[no-redef]
        def __init__(self, data, imageInfo):
            self.data = data
            self.imageInfo = imageInfo

    class SimpleTextResult:  # type: ignore[no-redef]
        def __init__(self, text):
            self.text = text


class RapidOcrRecognizer(ContentRecognizer):
    """Runs RapidOCR on the captured navigator object image."""

    def __init__(self):
        self._token = None
        self._cancelled = False

    # ----------------------------------------------------------- properties
    @property
    def allowAutoRefresh(self):  # noqa: N802 - NVDA API
        from . import get_settings

        return bool(get_settings().get("autoRefresh", False))

    @property
    def autoRefreshInterval(self):  # noqa: N802 - NVDA API
        from . import get_settings

        try:
            return max(500, int(get_settings().get("autoRefreshInterval", 1500)))
        except Exception:
            return 1500

    @property
    def autoSayAllOnResult(self):  # noqa: N802 - NVDA API
        from . import get_settings

        return bool(get_settings().get("autoSayAll", True))

    # --------------------------------------------------------------- NVDA API
    def getResizeFactor(self, width, height):  # noqa: N802
        # Small captures benefit from upscaling; OCR models like >= 32px text.
        if width * height < 200 * 200:
            return 2
        return 1

    def recognize(self, pixels, imageInfo, onResult):
        from .output import report_error

        core = _get_core()
        plugin = core.get_plugin() if core is not None else None
        if plugin is None:
            onResult(RuntimeError(_("The RapidOCR plugin has not been initialized.")))
            return
        width = int(imageInfo.recogWidth)
        height = int(imageInfo.recogHeight)
        raw = ctypes.string_at(ctypes.addressof(pixels), width * height * 4)

        def run() -> None:
            try:
                import numpy as np

                from . import record

                bgra = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4)
                bgr = bgra[:, :, :3].copy()
                if self._cancelled:
                    raise RuntimeError("cancelled")
                record("result-window recognition started")
                result = plugin.ocr_service().recognize(bgr, timeout=30.0)
                if self._cancelled:
                    return
                record(
                    "result-window recognition OK",
                    result=f"lines={len(result.lines)} chars={len(result.text)} ms={result.wall_ms}",
                )
                onResult(self._to_result(result, imageInfo))
            except Exception as exc:  # noqa: BLE001 - delivered to NVDA
                if self._cancelled:
                    return
                from . import record

                record("result-window recognition failed", error=exc)
                log.debugWarning("rapidOcr recognition failed", exc_info=True)
                report_error(exc)
                onResult(exc)

        threading.Thread(target=run, name="rapidOcrRecognizer", daemon=True).start()

    def cancel(self):
        self._cancelled = True

    # -------------------------------------------------------------- helpers
    @staticmethod
    def _to_result(result, imageInfo):
        word_results = (result.raw or {}).get("wordResults") or ()
        data = []
        for line in word_results:
            words = []
            for item in line:
                try:
                    text, _score, box = item[0], item[1], item[2]
                except Exception:
                    continue
                text = str(text).strip()
                if not text or not box:
                    continue
                xs = [float(point[0]) for point in box]
                ys = [float(point[1]) for point in box]
                width = int(max(xs) - min(xs))
                height = int(max(ys) - min(ys))
                if width <= 0 or height <= 0:
                    continue
                words.append(
                    {
                        "x": int(min(xs)),
                        "y": int(min(ys)),
                        "width": width,
                        "height": height,
                        "text": text,
                    }
                )
            if words:
                data.append(words)
        if data:
            return LinesWordsResult(data, imageInfo)
        return SimpleTextResult(result.text)
