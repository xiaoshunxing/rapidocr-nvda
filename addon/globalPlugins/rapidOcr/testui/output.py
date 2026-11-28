"""Result presentation for the test UI (result window / clipboard / browseable)."""

from __future__ import annotations

import threading

import addonHandler
from logHandler import log

from . import _get_core, get_settings, record

addonHandler.initTranslation()


def _plugin():
    core = _get_core()
    return core.get_plugin() if core is not None else None


def _speak(text: str) -> None:
    if not text:
        return
    try:
        import ui

        ui.message(text)
    except Exception:
        log.info(text)


def _beep() -> None:
    if not get_settings().get("beeps", True):
        return
    try:
        import tones

        tones.beep(500, 60)
    except Exception:
        pass


def report_error(exc: BaseException) -> None:
    log.error("rapidOcr test UI error: %s", exc)
    if not get_settings().get("speakErrors", True):
        return
    _speak(_("RapidOCR recognition failed: {error}").format(error=exc))


def recognize_navigator() -> None:
    """Recognize the current navigator object according to the output mode."""
    settings = get_settings()
    mode = settings.get("outputMode", "resultWindow")
    record(f"NVDA+Shift+R invoked (outputMode={mode})")
    if mode in ("", "resultWindow"):
        _recognize_with_result_window()
        return
    try:
        _recognize_text_only(mode)
    except Exception as exc:  # noqa: BLE001 - user facing
        record("text-only path failed", error=exc)
        report_error(exc)
        # Robust fallback: the NVDA result-window path also handles capture,
        # screen curtain and word coordinates for us.
        try:
            _recognize_with_result_window()
            _speak(_("Reverted to the RapidOCR result window."))
        except Exception as fallback_exc:  # noqa: BLE001
            record("result-window fallback failed", error=fallback_exc)
            report_error(fallback_exc)


def _recognize_with_result_window() -> None:
    try:
        from contentRecog import recogUi

        from .recognizer import RapidOcrRecognizer

        _beep()
        record("result window capture started")
        recogUi.recognizeNavigatorObject(RapidOcrRecognizer())
    except Exception as exc:  # noqa: BLE001
        record("result window failed", error=exc)
        report_error(exc)


class _LightRecognizer:
    """Minimal helper so RecogImageInfo.createFromRecognizer can compute sizes."""

    def getResizeFactor(self, width, height):  # noqa: N802 - NVDA API
        return 1


def _capture_navigator():
    """Capture the navigator object image; returns ``(pixels, width, height)``."""
    import api

    obj = api.getNavigatorObject()
    location = getattr(obj, "location", None)
    if location is None or location.width <= 0 or location.height <= 0:
        raise RuntimeError(
            _("The current navigation object does not have any identifiable visible areas.")
        )
    try:
        # Prefer NVDA's own capture path (handles screen curtain / WGC / scaling).
        from contentRecog import RecogImageInfo, recogUi

        imageInfo = RecogImageInfo.createFromRecognizer(
            location.left, location.top, location.width, location.height, _LightRecognizer()
        )
        pixels = recogUi._captureImage(imageInfo)
        return pixels, int(imageInfo.recogWidth), int(imageInfo.recogHeight)
    except Exception as exc:  # noqa: BLE001 - fall back to plain GDI capture
        log.debugWarning("rapidOcr: recogUi capture failed, using screenBitmap", exc_info=True)
        record("recogUi capture failed, using screenBitmap", error=exc)
        import screenBitmap

        bitmap = screenBitmap.ScreenBitmap(location.width, location.height)
        pixels = bitmap.captureImage(location.left, location.top, location.width, location.height)
        return pixels, int(location.width), int(location.height)


def _recognize_text_only(mode: str) -> None:
    pixels, width, height = _capture_navigator()
    raw = _pixels_to_bytes(pixels, width, height)
    plugin = _plugin()
    if plugin is None:
        raise RuntimeError(_("The RapidOCR plugin has not been initialized."))

    def run() -> None:
        try:
            import numpy as np

            bgra = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4)
            bgr = bgra[:, :, :3].copy()
            record("text-only recognition started")
            result = plugin.ocr_service().recognize(bgr, timeout=30.0)
            record(
                "text-only recognition OK",
                result=f"lines={len(result.lines)} chars={len(result.text)} ms={result.wall_ms}",
            )
            _present_text(result.text, mode)
        except Exception as exc:  # noqa: BLE001
            record("text-only recognition failed", error=exc)
            report_error(exc)

    _beep()
    threading.Thread(target=run, name="rapidOcrTextOnly", daemon=True).start()


def _pixels_to_bytes(pixels, width: int, height: int) -> bytes:
    import ctypes

    # GDI RGBQUAD layout is BGRA (4 bytes per pixel); copy immediately because
    # the capture buffer may be reused once capture returns.
    return ctypes.string_at(ctypes.addressof(pixels), width * height * 4)


def _present_text(text: str, mode: str) -> None:
    try:
        import api
        import ui

        if get_settings().get("copyToClipboard") or mode == "clipboard":
            api.copyToClip(text)
            ui.message(_("The recognition results have been copied to the clipboard."))
            return
        if mode == "browseableMessage":
            ui.browseableMessage(text, title=_("RapidOCR recognition results"), copyButton=True)
            return
        ui.message(text)
    except Exception:
        log.exception("rapidOcr: presenting text result failed")
