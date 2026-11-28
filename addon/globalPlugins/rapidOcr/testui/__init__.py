"""Test-only recognition UI for rapidOcr.

This package is shipped only in the ``test`` build profile and can be deleted
without touching the service/engine/model-library core (see
``docs/removing-testui.md``).

It also keeps a small in-memory diagnostic state (last action / last error /
last result / registered gestures) which the settings dialog can show without
relying on NVDA's log file (users may have logging disabled).
"""

from __future__ import annotations

import threading

import addonHandler
import config
from logHandler import log

addonHandler.initTranslation()

SECTION = "rapidOcrTestUi"

SPEC = {
    "hijackNvdaR": "boolean(default=False)",
    "autoSayAll": "boolean(default=True)",
    "autoRefresh": "boolean(default=False)",
    "autoRefreshInterval": "integer(500, 10000, default=1500)",
    "outputMode": "option('resultWindow', 'browseableMessage', 'clipboard', default='resultWindow')",
    "copyToClipboard": "boolean(default=False)",
    "beeps": "boolean(default=True)",
    "speakErrors": "boolean(default=True)",
}

_DEFAULTS = {
    "hijackNvdaR": False,
    "autoSayAll": True,
    "autoRefresh": False,
    "autoRefreshInterval": 1500,
    "outputMode": "resultWindow",
    "copyToClipboard": False,
    "beeps": True,
    "speakErrors": True,
}

_state: dict = {
    "loaded": False,
    "panelInstalled": False,
    "gestures": [],
    "gestureRegistered": False,
    "lastAction": None,
    "lastError": None,
    "lastResult": None,
    "lastTime": None,
}
_state_lock = threading.Lock()

_panel_installed = False
_selftest_thread: threading.Thread | None = None


# ------------------------------------------------------------------- state
def record(action: str, *, error: object | None = None, result: object | None = None) -> None:
    import time

    with _state_lock:
        _state["lastAction"] = action
        _state["lastTime"] = time.strftime("%Y-%m-%d %H:%M:%S")
        if error is None:
            _state["lastError"] = None
        else:
            _state["lastError"] = f"{error.__class__.__name__}: {error}"
        if result is not None:
            _state["lastResult"] = str(result)


def get_state() -> dict:
    with _state_lock:
        return dict(_state)


def register_plugin(plugin) -> None:
    """Called by the test-UI GlobalPlugin after ``super().__init__()``."""
    gestures = []
    try:
        gestures = sorted(str(gesture) for gesture in getattr(plugin, "_gestureMap", {}))
    except Exception:
        pass
    with _state_lock:
        _state["loaded"] = True
        _state["gestures"] = gestures
        _state["gestureRegistered"] = any("shift+r" in gesture.lower() for gesture in gestures)


# ---------------------------------------------------------------- settings
def register_spec() -> None:
    try:
        if SECTION not in config.conf.spec:
            config.conf.spec[SECTION] = dict(SPEC)
        try:
            section_obj = config.conf[SECTION]
        except Exception:
            config.conf[SECTION] = {}
            section_obj = config.conf[SECTION]
        for key, default in _DEFAULTS.items():
            if key not in section_obj:
                section_obj[key] = default
    except Exception:
        log.debugWarning("rapidOcr: cannot register test UI config spec", exc_info=True)


def get_settings() -> dict:
    values = dict(_DEFAULTS)
    try:
        section = config.conf[SECTION]
        for key in _DEFAULTS:
            if key in section:
                values[key] = section[key]
    except Exception:
        pass
    return values


def _get_core():
    try:
        from globalPlugins import rapidOcr as core

        return core
    except Exception:
        return None


def bundled_image_path() -> str:
    core = _get_core()
    if core is None:
        return ""
    try:
        return str(core.bootstrap.addon_root() / "testdata" / "selftest.png")
    except Exception:
        return ""


# --------------------------------------------------------------- lifecycle
def install() -> None:
    """Register the test UI settings panel and start an optional self-test."""
    global _panel_installed
    register_spec()
    try:
        from gui.settingsDialogs import NVDASettingsDialog

        from .panel import TestUiPanel

        if TestUiPanel not in NVDASettingsDialog.categoryClasses:
            NVDASettingsDialog.categoryClasses.append(TestUiPanel)
            _panel_installed = True
    except Exception:
        log.exception("rapidOcr: registering test UI panel failed")
    with _state_lock:
        _state["panelInstalled"] = _panel_installed
    maybe_start_selftest()


def uninstall() -> None:
    global _panel_installed
    revert_hijack()
    try:
        from gui.settingsDialogs import NVDASettingsDialog

        from .panel import TestUiPanel

        if TestUiPanel in NVDASettingsDialog.categoryClasses:
            NVDASettingsDialog.categoryClasses.remove(TestUiPanel)
    except Exception:
        pass
    _panel_installed = False
    with _state_lock:
        _state["loaded"] = False
        _state["panelInstalled"] = False


# --------------------------------------------------------------- self tests
def run_bundled_selftest(callback) -> None:
    """Recognize the bundled test image (no screen capture / gesture involved)."""

    def run() -> None:
        core = _get_core()
        plugin = core.get_plugin() if core is not None else None
        image = bundled_image_path()
        record("engine selftest (bundled image)")
        try:
            import os

            if plugin is None:
                raise RuntimeError(
                    _(
                        "The RapidOCR plugin has not been initialized (either due to the Secure Desktop mode or because of loading failures)."
                    )
                )
            if not image or not os.path.isfile(image):
                raise RuntimeError(
                    _("Missing built-in self-test image: {path}").format(path=image or "<unknown>")
                )
            result = plugin.ocr_service().recognize(image, timeout=60.0)
            summary = _(
                "Recognition succeeded: {lines} lines, {chars} chars, {ms} ms, models {models}"
            ).format(
                lines=len(result.lines),
                chars=len(result.text),
                ms=result.wall_ms,
                models=result.models,
            )
            record("engine selftest OK", result=summary)
            callback(True, summary)
        except Exception as exc:  # noqa: BLE001 - reported to the user
            log.error("rapidOcr selftest failed: %s", exc)
            record("engine selftest FAILED", error=exc)
            callback(False, str(exc))

    threading.Thread(target=run, name="rapidOcrSelfTest", daemon=True).start()


# --------------------------------------------------------------- NVDA+R hijack
_hijack_original = None


def install_hijack() -> bool:
    """Monkey-patch NVDA+R to use RapidOCR (opt-in, test build only)."""
    global _hijack_original
    if _hijack_original is not None:
        return True
    try:
        import globalCommands

        original = globalCommands.GlobalCommands.script_recognizeWithUwpOcr

        def patched(self, gesture):
            try:
                from contentRecog import recogUi

                from .recognizer import RapidOcrRecognizer

                recogUi.recognizeNavigatorObject(RapidOcrRecognizer())
            except Exception:
                log.exception("rapidOcr: NVDA+R hijack failed, falling back")
                return original(self, gesture)

        globalCommands.GlobalCommands.script_recognizeWithUwpOcr = patched
        _hijack_original = original
        log.info("rapidOcr: NVDA+R hijacked to use RapidOCR")
        return True
    except Exception:
        log.exception("rapidOcr: cannot hijack NVDA+R")
        return False


def revert_hijack() -> None:
    global _hijack_original
    if _hijack_original is None:
        return
    try:
        import globalCommands

        globalCommands.GlobalCommands.script_recognizeWithUwpOcr = _hijack_original
        log.info("rapidOcr: NVDA+R hijack reverted")
    except Exception:
        log.exception("rapidOcr: reverting NVDA+R hijack failed")
    _hijack_original = None


# ------------------------------------------------------------------- self test
def _selftest_image() -> str:
    """Return the self-test image path.

    NVDA's launcher may start the real process with a fresh environment, so the
    environment-variable route is not always inherited. A marker file in the
    isolated configuration directory is the reliable fallback.
    """
    import os

    if os.environ.get("RAPIDOCR_NVDA_SELFTEST") == "1":
        return os.environ.get("RAPIDOCR_NVDA_SELFTEST_IMAGE", "")
    core = _get_core()
    if core is None:
        return ""
    try:
        marker = core.bootstrap.config_dir() / "rapidocr-selftest.txt"
        if marker.is_file():
            return marker.read_text(encoding="utf-8-sig").strip()
    except Exception:
        pass
    return ""


def maybe_start_selftest() -> None:
    image = _selftest_image()
    if not image:
        return
    global _selftest_thread
    _selftest_thread = threading.Timer(3.0, _run_selftest)
    _selftest_thread.daemon = True
    _selftest_thread.start()


def _run_selftest() -> None:
    import os

    image = _selftest_image()
    core = _get_core()
    log.info("RAPIDOCR-SELFTEST start image=%s core=%s", image, bool(core))
    if core is None or not os.path.isfile(image):
        log.error(
            "RAPIDOCR-SELFTEST result=SKIP core=%s image_exists=%s",
            bool(core),
            os.path.isfile(image),
        )
        _quit_nvda()
        return
    plugin = core.get_plugin()
    if plugin is None:
        log.error("RAPIDOCR-SELFTEST result=SKIP plugin=None")
        _quit_nvda()
        return
    try:
        result = plugin.ocr_service().recognize(image, timeout=60.0)
    except Exception as exc:  # noqa: BLE001 - reported in the log
        log.error("RAPIDOCR-SELFTEST result=FAIL error=%s", exc)
    else:
        log.info(
            "RAPIDOCR-SELFTEST result=OK lines=%d textlen=%d elapsed_ms=%s models=%s panel=%s",
            len(result.lines),
            len(result.text),
            result.wall_ms,
            result.models,
            bool(getattr(plugin, "_panel_registered", False)),
        )
    _quit_nvda()


def _quit_nvda() -> None:
    try:
        import core
        import queueHandler

        queueHandler.queueFunction(queueHandler.eventQueue, core.quit)
    except Exception:
        log.info("RAPIDOCR-SELFTEST quit skipped")
