"""Consumer test add-on: exercises the rapidOcr service API from another add-on."""

from __future__ import annotations

import builtins

import addonHandler
import globalPluginHandler
from logHandler import log

addonHandler.initTranslation()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    def __init__(self):
        super().__init__()
        # rapidOcr may be initialised after this add-on depending on load order;
        # retry the probe a few times on the NVDA main thread.
        self._attempts = 0
        try:
            import wx

            wx.CallLater(1500, self._probe_with_retry)
        except Exception:
            self._probe()

    def _probe_with_retry(self) -> None:
        self._attempts += 1
        marker = self._probe()
        if not marker and self._attempts < 4:
            try:
                import wx

                wx.CallLater(1500, self._probe_with_retry)
            except Exception:
                pass

    @staticmethod
    def _probe() -> bool:
        factory = getattr(builtins, "_rapidOcrService", None)
        if factory is None:
            if getattr(GlobalPlugin, "_quiet", False):
                return False
            log.info("RAPIDOCR-CONSUMER SKIP no service")
            return False
        try:
            service = factory()
            status = service.getStatus()
            print(
                f"RAPIDOCR-CONSUMER OK apiVersion={service.apiVersion} ready={status.get('ready')} models={len(status.get('models') or [])}"
            )
            log.info(
                "RAPIDOCR-CONSUMER OK apiVersion=%s ready=%s models=%s",
                service.apiVersion,
                status.get("ready"),
                len(status.get("models") or []),
            )
            return True
        except Exception as exc:  # noqa: BLE001 - test marker
            print(f"RAPIDOCR-CONSUMER FAIL {exc}")
            log.error("RAPIDOCR-CONSUMER FAIL %s", exc)
            return False
