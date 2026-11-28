"""rapidOcr: RapidOCR local OCR service for NVDA.

The add-on runs RapidOCR (PaddleOCR models converted to ONNX) inside NVDA's
bundled CPython and exposes it to other add-ons through a stable service API.
Models are read from a local model library only; the runtime never performs
network access.

The user facing recognition UI used for acceptance testing lives in a
separate module (``rapidOcrTestUi``) that is only shipped in the ``test``
build profile.
"""

from __future__ import annotations

import addonHandler
import globalPluginHandler
import globalVars
from logHandler import log

addonHandler.initTranslation()

from . import bootstrap

_preflight_problems = bootstrap.prepare()

from . import config_spec, service  # noqa: E402
from .catalog import Catalog  # noqa: E402
from .engine import EngineManager  # noqa: E402
from .model_library import ModelLibrary  # noqa: E402

try:  # NVDA is not importable in unit tests
    from gui.settingsDialogs import NVDASettingsDialog  # type: ignore[import-not-found]

    from .settings_panel import RapidOcrSettingsPanel  # noqa: E402
except Exception:  # pragma: no cover - test environment
    NVDASettingsDialog = None
    RapidOcrSettingsPanel = None

_plugin: GlobalPlugin | None = None


def get_plugin() -> GlobalPlugin | None:
    """Return the running plug-in instance (used by the test UI module)."""
    return _plugin


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = _("RapidOCR")

    def __init__(self):
        global _plugin
        super().__init__()
        _plugin = self
        self._disabled = bool(getattr(globalVars.appArgs, "secure", False))
        self._catalog = None
        self._library = None
        self._engine = None
        self._service = None
        self._panel_registered = False
        if _preflight_problems:
            for problem in _preflight_problems:
                log.warning("rapidOcr preflight: %s", problem)
        if self._disabled:
            log.info("rapidOcr disabled on secure desktop")
            return
        config_spec.register()
        self._ensure_components()
        self._register_panel()
        self._register_service()
        if self.settings().get("preloadOnStart"):
            self._engine.preload()
        log.info(
            "rapidOcr started: preflight=%s, models=%s",
            _preflight_problems or "ok",
            [entry.id for entry in self._library.entries()] if self._library else [],
        )

    # ------------------------------------------------------------- settings
    def settings(self) -> dict:
        values = config_spec.as_dict()
        values["advanced"] = config_spec.load_advanced()
        return values

    def _enabled(self) -> bool:
        return bool(self.settings().get("enabled", True))

    # ----------------------------------------------------------- components
    def _ensure_components(self) -> None:
        if self._library is None:
            settings = self.settings()
            self._catalog = Catalog()
            self._library = ModelLibrary(
                root=settings.get("modelRoot") or None,
                catalog=self._catalog,
                verify=bool(settings.get("verifyModels", True)),
                require_verified=bool(settings.get("requireVerified", True)),
                allow_bundled_fallback=bool(settings.get("allowBundledFallback", True)),
            )
            self._library.scan()
        if self._engine is None:
            self._engine = EngineManager(self._library, self.settings)
        if self._service is None:
            self._service = service.RapidOcrService(self._engine, self._library, self.settings)

    def library(self) -> ModelLibrary:
        self._ensure_components()
        return self._library

    def engine(self) -> EngineManager:
        self._ensure_components()
        return self._engine

    def catalog(self) -> Catalog:
        self._ensure_components()
        return self._catalog

    def ocr_service(self) -> service.RapidOcrService:
        self._ensure_components()
        return self._service

    # ------------------------------------------------------------- lifecycle
    def on_settings_saved(self) -> None:
        """Called by the settings panel after ``onSave``."""
        settings = self.settings()
        library = self.library()
        library.verify = bool(settings.get("verifyModels", True))
        library.require_verified = bool(settings.get("requireVerified", True))
        library.allow_bundled_fallback = bool(settings.get("allowBundledFallback", True))
        new_root = settings.get("modelRoot") or None
        if new_root and str(library.root) != str(new_root):
            library.set_root(new_root)
        library.scan()
        self.engine().invalidate()
        if settings.get("preloadOnStart") and self._enabled():
            self.engine().preload()
        self._register_service()

    def _register_panel(self) -> None:
        if NVDASettingsDialog is None or RapidOcrSettingsPanel is None:
            log.warning("RAPIDOCR-PANEL registered=0 reason=import-failed")
            return
        if RapidOcrSettingsPanel not in NVDASettingsDialog.categoryClasses:
            NVDASettingsDialog.categoryClasses.append(RapidOcrSettingsPanel)
            self._panel_registered = True
        log.info("RAPIDOCR-PANEL registered=%s", self._panel_registered)

    def _register_service(self) -> None:
        if self._service is None:
            return
        settings = self.settings()
        should_expose = (
            self._enabled() and bool(settings.get("exposeService", True)) and not self._disabled
        )
        if should_expose:
            service.register(self._service)
        else:
            service.unregister()

    def terminate(self) -> None:
        global _plugin
        if NVDASettingsDialog is not None and RapidOcrSettingsPanel is not None:
            if RapidOcrSettingsPanel in NVDASettingsDialog.categoryClasses:
                NVDASettingsDialog.categoryClasses.remove(RapidOcrSettingsPanel)
        service.unregister()
        try:
            self.ocr_service()._emit("serviceGone", {})
        except Exception:
            pass
        if _plugin is self:
            _plugin = None
        super().terminate()
