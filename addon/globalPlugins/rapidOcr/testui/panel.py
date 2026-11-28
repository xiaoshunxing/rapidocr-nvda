"""Settings panel contributed by the test UI build profile."""

from __future__ import annotations

import addonHandler
import config
import wx
from gui import guiHelper
from gui.settingsDialogs import SettingsPanel
from logHandler import log

from . import SECTION, get_settings, register_spec

addonHandler.initTranslation()


def _speak(text: str) -> None:
    try:
        import ui

        ui.message(text)
    except Exception:
        log.debug(str(text))


class TestUiPanel(SettingsPanel):
    title = _("RapidOCR (testing)")

    def makeSettings(self, settingsSizer):
        register_spec()
        sHelper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        values = get_settings()

        behaviorGroup = self._group(sHelper, _("Identifying behavior"))
        self.hijackCheck = behaviorGroup.addItem(
            wx.CheckBox(
                self,
                label=_(
                    "Use RapidOCR to replace NVDA+R (experimental; if disabled, use NVDA+Shift+R instead)."
                ),
            )
        )
        self.hijackCheck.SetValue(bool(values.get("hijackNvdaR", False)))
        self.autoSayAllCheck = behaviorGroup.addItem(
            wx.CheckBox(
                self,
                label=_(
                    "The result will be automatically read aloud after the recognition is completed."
                ),
            )
        )
        self.autoSayAllCheck.SetValue(bool(values.get("autoSayAll", True)))
        self.autoRefreshCheck = behaviorGroup.addItem(
            wx.CheckBox(
                self,
                label=_(
                    "Automatically refresh the recognition results (in real-time subtitle mode)."
                ),
            )
        )
        self.autoRefreshCheck.SetValue(bool(values.get("autoRefresh", False)))
        self.intervalSpin = behaviorGroup.addLabeledControl(
            _("Automatic refresh interval (in milliseconds)"),
            wx.SpinCtrl,
            min=500,
            max=10000,
            initial=1500,
        )
        try:
            self.intervalSpin.SetValue(int(values.get("autoRefreshInterval", 1500)))
        except Exception:
            self.intervalSpin.SetValue(1500)

        outputGroup = self._group(sHelper, _("output"))
        labels = [
            _("Result window (navigable/clickable)"),
            _("Messages can be viewed."),
            _("Copy only to the clipboard."),
        ]
        modes = ["resultWindow", "browseableMessage", "clipboard"]
        current = values.get("outputMode", "resultWindow")
        self.outputChoice = outputGroup.addLabeledControl(
            _("Result presentation method"), wx.Choice, choices=labels
        )
        self.outputChoice.SetSelection(modes.index(current) if current in modes else 0)
        self._modes = modes
        self.copyCheck = outputGroup.addItem(
            wx.CheckBox(self, label=_("After recognition, copy it to the clipboard."))
        )
        self.copyCheck.SetValue(bool(values.get("copyToClipboard", False)))
        self.beepsCheck = outputGroup.addItem(
            wx.CheckBox(
                self, label=_("A prompt sound is emitted when the recognition process begins.")
            )
        )
        self.beepsCheck.SetValue(bool(values.get("beeps", True)))
        self.speakErrorsCheck = outputGroup.addItem(
            wx.CheckBox(self, label=_("Voice prompts in case of failure"))
        )
        self.speakErrorsCheck.SetValue(bool(values.get("speakErrors", True)))

        selftestGroup = self._group(sHelper, _("Self-check (does not rely on NVDA logs)"))
        selftestRow = wx.BoxSizer(wx.HORIZONTAL)
        self.selftestButton = wx.Button(self, label=_("Run the engine self-check (built-in image)"))
        self.recognizeButton = wx.Button(self, label=_("Identify the current navigation object."))
        self.stateButton = wx.Button(self, label=_("Check the test status…"))
        for button in (self.selftestButton, self.recognizeButton, self.stateButton):
            selftestRow.Add(button, flag=wx.RIGHT, border=6)
        selftestGroup.addItem(selftestRow)
        self.selftestButton.Bind(wx.EVT_BUTTON, self._on_selftest)
        self.recognizeButton.Bind(wx.EVT_BUTTON, self._on_recognize)
        self.stateButton.Bind(wx.EVT_BUTTON, self._on_show_state)

        sHelper.addItem(
            wx.StaticText(
                self,
                label=_(
                    "Note: This panel is for testing purposes only; the official build version (service profile) does not include this identification feature."
                    "If the log level of NVDA is set to OFF, use the self-check button mentioned above to view the results."
                ),
            )
        )

    # ------------------------------------------------------------- handlers
    def _group(self, parentHelper, label: str):
        """Create an accessible named group (NVDA announces StaticBox labels)."""
        boxSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=label)
        group = guiHelper.BoxSizerHelper(self, sizer=boxSizer)
        parentHelper.addItem(group)
        return group

    def _on_selftest(self, event):
        from . import run_bundled_selftest

        _speak(_("The engine is currently undergoing self-check. Please wait a moment…"))
        run_bundled_selftest(
            lambda ok, message: wx.CallAfter(
                self._show_outcome, ok, message, _("Engine self-check")
            )
        )

    def _on_recognize(self, event):
        from .output import recognize_navigator

        recognize_navigator()

    def _on_show_state(self, event):
        from . import get_state

        state = get_state()
        lines = [
            _("The test interface has been loaded: {value}").format(value=state.get("loaded")),
            _("The settings panel has been registered: {value}").format(
                value=state.get("panelInstalled")
            ),
            _("Shortcut key: {value}").format(value=", ".join(state.get("gestures") or []) or "—"),
            _("NVDA+Shift+R: Registered as {value}").format(value=state.get("gestureRegistered")),
            _("Recent actions: {value}").format(value=state.get("lastAction") or "—"),
            _("Latest time: {value}").format(value=state.get("lastTime") or "—"),
            _("Recent results: {value}").format(value=state.get("lastResult") or "—"),
            _("Recent error: {value}").format(value=state.get("lastError") or "—"),
        ]
        wx.MessageBox("\n".join(lines), _("RapidOCR Test Status"), parent=self)

    def _show_outcome(self, ok, message, title):
        _speak(message)
        wx.MessageBox(
            message,
            f"{title} {'OK' if ok else 'FAILED'}",
            style=wx.ICON_INFORMATION if ok else wx.ICON_ERROR,
            parent=self,
        )

    def onSave(self):
        try:
            conf = config.conf[SECTION]
        except Exception:
            log.exception("rapidOcr: test UI config section missing")
            return
        old_hijack = False
        try:
            old_hijack = bool(config.conf[SECTION].get("hijackNvdaR", False))
        except Exception:
            pass
        conf["hijackNvdaR"] = self.hijackCheck.GetValue()
        conf["autoSayAll"] = self.autoSayAllCheck.GetValue()
        conf["autoRefresh"] = self.autoRefreshCheck.GetValue()
        conf["autoRefreshInterval"] = int(self.intervalSpin.GetValue())
        conf["outputMode"] = self._modes[self.outputChoice.GetSelection()]
        conf["copyToClipboard"] = self.copyCheck.GetValue()
        conf["beeps"] = self.beepsCheck.GetValue()
        conf["speakErrors"] = self.speakErrorsCheck.GetValue()

        from . import install_hijack, revert_hijack

        new_hijack = self.hijackCheck.GetValue()
        if new_hijack and not old_hijack:
            install_hijack()
        elif old_hijack and not new_hijack:
            revert_hijack()
