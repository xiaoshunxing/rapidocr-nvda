"""Test-only recognition entry point for rapidOcr (shipped only in the test build).

Provides ``NVDA+Shift+R`` to recognize the current navigator object and an
optional experimental hijack of NVDA+R.  The long-term deliverable is the
service-only build; this module can be deleted (see docs/removing-testui.md).
"""

from __future__ import annotations

import addonHandler
import globalPluginHandler
import globalVars
from logHandler import log
from scriptHandler import script

addonHandler.initTranslation()


class GlobalPlugin(globalPluginHandler.GlobalPlugin):
    scriptCategory = _("RapidOCR")

    def __init__(self):
        super().__init__()
        self._testui = None
        if getattr(globalVars.appArgs, "secure", False):
            return
        try:
            from globalPlugins.rapidOcr import testui

            self._testui = testui
            testui.install()
            testui.register_plugin(self)
            if testui.get_settings().get("hijackNvdaR"):
                testui.install_hijack()
        except Exception:
            log.exception("rapidOcr: test UI initialisation failed")

    @script(
        description=_("Use RapidOCR to identify the current navigation object."),
        gesture="kb:NVDA+shift+r",
    )
    def script_recognizeWithRapidOcr(self, gesture):
        try:
            from globalPlugins.rapidOcr.testui import record

            record("NVDA+Shift+R pressed")
        except Exception:
            pass
        try:
            from globalPlugins.rapidOcr.testui import recognize_navigator

            recognize_navigator()
        except Exception:
            log.exception("rapidOcr: recognition gesture failed")

    def terminate(self):
        if self._testui is not None:
            try:
                self._testui.uninstall()
            except Exception:
                log.exception("rapidOcr: test UI teardown failed")
        super().terminate()
