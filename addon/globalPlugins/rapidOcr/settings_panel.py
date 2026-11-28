"""NVDA settings panel for rapidOcr (core settings only; the test UI adds its own panel)."""

from __future__ import annotations

import addonHandler
import config
import wx
from gui import guiHelper
from gui.settingsDialogs import SettingsPanel
from logHandler import log

from . import config_spec

addonHandler.initTranslation()


def _get_plugin():
    try:
        from globalPlugins import rapidOcr as core  # type: ignore[import-not-found]

        return core.get_plugin()
    except Exception:
        return None


def _entry_label(entry) -> str:
    location = _("Built-in") if entry.source == "bundled" else _("local")
    return f"{entry.display_name} · {location}"


_AUTO_LABEL = _("Automatic (built-in priority)")
_AUTO_TOOLTIP = _(
    "If no model is manually selected, the built-in sample model will be used by default."
)


class RapidOcrSettingsPanel(SettingsPanel):
    title = _("RapidOCR")

    # --------------------------------------------------------------- layout
    def makeSettings(self, settingsSizer):
        sHelper = guiHelper.BoxSizerHelper(self, sizer=settingsSizer)
        self._plugin = _get_plugin()
        self._readonly = self._plugin is None
        if self._readonly:
            sHelper.addItem(
                wx.StaticText(
                    self,
                    label=_(
                        "The RapidOCR plugin is currently unavailable (either due to security restrictions or initialization failures), so the settings cannot be modified at this time."
                    ),
                )
            )
            return

        settings = self._plugin.settings()
        library = self._plugin.library()

        # --- service group -------------------------------------------------
        # Section headings are real wx.StaticBoxSizer groups (not plain bold
        # StaticText) so NVDA announces them as naming groups.
        serviceGroup = self._group(sHelper, _("Services and Integration"))
        self.enabledCheck = serviceGroup.addItem(
            wx.CheckBox(self, label=_("Enable the RapidOCR service."))
        )
        self.enabledCheck.SetToolTip(
            _("Once it is disabled, the model and inference engine will not be loaded.")
        )
        self.enabledCheck.SetValue(bool(settings.get("enabled", True)))
        self.exposeCheck = serviceGroup.addItem(
            wx.CheckBox(self, label=_("Allow other plugins to call it."))
        )
        self.exposeCheck.SetToolTip(
            _("Other plugins utilize the service API to access these recognition capabilities.")
        )
        self.exposeCheck.SetValue(bool(settings.get("exposeService", True)))
        self.preloadCheck = serviceGroup.addItem(
            wx.CheckBox(self, label=_("Pre-load the model at startup."))
        )
        self.preloadCheck.SetToolTip(_("Faster initial recognition, but it consumes more memory."))
        self.preloadCheck.SetValue(bool(settings.get("preloadOnStart", False)))

        # --- model library group -------------------------------------------
        libraryGroup = self._group(sHelper, _("model library"))
        # PathSelectionHelper = plain TextCtrl + labelled Browse button.
        # The wx.DirPickerCtrl composite is avoided because its inner edit
        # window breaks NVDA's "preceding StaticText" label association.
        rootLabel = wx.StaticText(self, label=_("Model directory:"))
        self.pathHelper = guiHelper.PathSelectionHelper(
            self, _("Browse…"), _("Select the directory for the model library.")
        )
        self.pathHelper.pathControl.Value = settings.get("modelRoot") or str(library.root)
        libraryGroup.addItem(rootLabel)
        libraryGroup.addItem(self.pathHelper.sizer)

        self.verifyCheck = libraryGroup.addItem(
            wx.CheckBox(self, label=_("Verify the SHA256 hash of the model."))
        )
        self.verifyCheck.SetToolTip(
            _(
                "Verify the integrity of the model during import/scanning; it is recommended to enable this option."
            )
        )
        self.verifyCheck.SetValue(bool(settings.get("verifyModels", True)))
        self.requireVerifiedCheck = libraryGroup.addItem(
            wx.CheckBox(self, label=_("Only use verified models."))
        )
        self.requireVerifiedCheck.SetValue(bool(settings.get("requireVerified", True)))
        self.bundledFallbackCheck = libraryGroup.addItem(
            wx.CheckBox(self, label=_("Revert to the built-in sample model"))
        )
        self.bundledFallbackCheck.SetToolTip(
            _(
                "When no available models are available in the model library, the built-in sample model can be used."
            )
        )
        self.bundledFallbackCheck.SetValue(bool(settings.get("allowBundledFallback", True)))

        modelGroup = self._group(sHelper, _("Model selection"))
        usable = [entry for entry in library.entries() if entry.usable]
        det_entries = [entry for entry in usable if entry.task == "det"]
        rec_entries = [entry for entry in usable if entry.task == "rec"]
        cls_entries = [entry for entry in usable if entry.task == "cls"]
        self._det_entries = [None] + det_entries
        self._rec_entries = [None] + rec_entries
        self._cls_entries = [None, "auto"] + cls_entries

        det_labels = [_AUTO_LABEL] + [_entry_label(entry) for entry in det_entries]
        rec_labels = [_AUTO_LABEL] + [_entry_label(entry) for entry in rec_entries]
        cls_labels = [
            _("Turn off direction classification"),
            _("Automatic (built-in priority)"),
        ] + [_entry_label(entry) for entry in cls_entries]

        self.detChoice = modelGroup.addLabeledControl(
            _("Detection model"), wx.Choice, choices=det_labels
        )
        self.detChoice.SetToolTip(_AUTO_TOOLTIP)
        self.detChoice.SetSelection(
            self._selection_for(self._det_entries, settings.get("detModel", ""))
        )

        self.recChoice = modelGroup.addLabeledControl(
            _("Recognition model"), wx.Choice, choices=rec_labels
        )
        self.recChoice.SetToolTip(_AUTO_TOOLTIP)
        self.recChoice.SetSelection(
            self._selection_for(self._rec_entries, settings.get("recModel", ""))
        )

        self.clsChoice = modelGroup.addLabeledControl(
            _("Directional classification model"), wx.Choice, choices=cls_labels
        )
        self.clsChoice.SetToolTip(
            _(
                "Direction classification is disabled by default; when automatic mode is enabled, the first available model is used."
            )
        )
        self.clsChoice.SetSelection(self._cls_selection(settings.get("clsModel", "off")))

        language = settings.get("lang") or ""
        self.langField = modelGroup.addLabeledControl(
            _("Language (optional; leaving it blank will use the default value automatically)"),
            wx.TextCtrl,
        )
        self.langField.SetValue(language)

        self.modelSummary = wx.StaticText(self, label="")
        modelGroup.addItem(self.modelSummary, flag=wx.TOP, border=4)
        self._update_summary(library)

        # --- performance group ---------------------------------------------
        perfGroup = self._group(sHelper, _("performance"))
        dml = self._plugin.engine().dml_status()
        dml_available = bool(dml.get("available"))
        self.dmlCheck = perfGroup.addItem(
            wx.CheckBox(
                self,
                label=_(
                    "Use DirectML (GPU) for acceleration; if not selected, the CPU will be used instead."
                ),
            )
        )
        self.dmlCheck.SetValue(bool(settings.get("useDml", False)) and dml_available)
        self.dmlCheck.Enable(dml_available)
        if dml_available:
            dmlText = _("Runtime {version}: DirectML available (device {device}).").format(
                version=dml.get("version") or "?", device=dml.get("deviceId", 0)
            )
        else:
            dmlText = _("DirectML unavailable: {reason}").format(
                reason=dml.get("reason") or _("Unknown cause")
            )
        self.dmlStatus = wx.StaticText(self, label=dmlText)
        perfGroup.addItem(self.dmlStatus)
        perfGroup.addItem(
            wx.StaticText(
                self,
                label=_(
                    "After the switch is made, re-identification is required for the changes to take effect; the device serial numbers can be found under Advanced Parameters."
                ),
            )
        )

        # --- action buttons -------------------------------------------------
        actionGroup = self._group(sHelper, _("operation"))
        buttonSizer = wx.BoxSizer(wx.HORIZONTAL)
        self.manageButton = wx.Button(self, label=_("Model Management…"))
        self.advancedButton = wx.Button(self, label=_("Advanced parameters…"))
        self.diagnosticsButton = wx.Button(self, label=_("Diagnostic information…"))
        self.defaultsButton = wx.Button(self, label=_("Restore default settings"))
        for button in (
            self.manageButton,
            self.advancedButton,
            self.diagnosticsButton,
            self.defaultsButton,
        ):
            buttonSizer.Add(button, flag=wx.RIGHT, border=6)
        actionGroup.addItem(buttonSizer)

        self.manageButton.Bind(wx.EVT_BUTTON, self._on_manage_models)
        self.advancedButton.Bind(wx.EVT_BUTTON, self._on_advanced)
        self.diagnosticsButton.Bind(wx.EVT_BUTTON, self._on_diagnostics)
        self.defaultsButton.Bind(wx.EVT_BUTTON, self._on_restore_defaults)

        if not usable:
            sHelper.addItem(
                wx.StaticText(
                    self,
                    label=_(
                        'No available models are available. Please open "Model Management..." to import models.'
                    ),
                )
            )

    # ------------------------------------------------------------- helpers
    def _group(self, parentHelper, label: str):
        """Create an accessible named group (NVDA announces StaticBox labels)."""
        boxSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=label)
        group = guiHelper.BoxSizerHelper(self, sizer=boxSizer)
        parentHelper.addItem(group)
        return group

    def _update_summary(self, library) -> None:
        try:
            count = len(library.entries())
            size = library.disk_usage() / 1_000_000
            self.modelSummary.SetLabel(
                _("Model library: {count} models · {size:.1f} MB").format(count=count, size=size)
            )
        except Exception:
            self.modelSummary.SetLabel("")

    @staticmethod
    def _selection_for(entries, wanted: str) -> int:
        for index, entry in enumerate(entries):
            if entry is None and not wanted:
                return index
            if entry is not None and entry.id == wanted:
                return index
        return 0

    def _cls_selection(self, wanted: str) -> int:
        if wanted == "auto":
            return 1
        for index, entry in enumerate(self._cls_entries):
            if entry in (None, "auto"):
                continue
            if entry.id == wanted:
                return index
        return 0

    # -------------------------------------------------------------- events
    def _on_manage_models(self, event):
        from .model_dialog import ModelManagerDialog

        dialog = ModelManagerDialog(self, self._plugin)
        try:
            dialog.ShowModal()
        finally:
            dialog.Destroy()
        self._refresh_model_choices()

    def _on_advanced(self, event):
        from .advanced_dialog import AdvancedSettingsDialog

        dialog = AdvancedSettingsDialog(self, self._plugin)
        try:
            dialog.ShowModal()
        finally:
            dialog.Destroy()

    def _on_diagnostics(self, event):
        from .diagnostics import show_diagnostics

        show_diagnostics(self._plugin, parent=self)

    def _on_restore_defaults(self, event):
        self.enabledCheck.SetValue(True)
        self.exposeCheck.SetValue(True)
        self.preloadCheck.SetValue(False)
        self.verifyCheck.SetValue(True)
        self.requireVerifiedCheck.SetValue(True)
        self.bundledFallbackCheck.SetValue(True)
        try:
            if self.dmlCheck.IsEnabled():
                self.dmlCheck.SetValue(False)
        except Exception:
            pass
        self.langField.SetValue("")
        self.detChoice.SetSelection(0)
        self.recChoice.SetSelection(0)
        self.clsChoice.SetSelection(0)
        config_spec.reset_advanced()
        ui_message(_("The default settings have been restored (effective after saving)."))

    def _refresh_model_choices(self):
        if self._readonly:
            return
        usable = [entry for entry in self._plugin.library().entries() if entry.usable]
        det_entries = [entry for entry in usable if entry.task == "det"]
        rec_entries = [entry for entry in usable if entry.task == "rec"]
        cls_entries = [entry for entry in usable if entry.task == "cls"]
        current_det = self.detChoice.GetStringSelection()
        current_rec = self.recChoice.GetStringSelection()
        current_cls = self.clsChoice.GetStringSelection()

        self._det_entries = [None] + det_entries
        self._rec_entries = [None] + rec_entries
        self._cls_entries = [None, "auto"] + cls_entries
        self.detChoice.Set([_AUTO_LABEL] + [_entry_label(entry) for entry in det_entries])
        self.recChoice.Set([_AUTO_LABEL] + [_entry_label(entry) for entry in rec_entries])
        self.clsChoice.Set(
            [_("Turn off direction classification"), _AUTO_LABEL]
            + [_entry_label(entry) for entry in cls_entries]
        )
        for choice, label in (
            (self.detChoice, current_det),
            (self.recChoice, current_rec),
            (self.clsChoice, current_cls),
        ):
            index = choice.FindString(label)
            choice.SetSelection(index if index != wx.NOT_FOUND else 0)
        try:
            self._update_summary(self._plugin.library())
        except Exception:
            pass

    # -------------------------------------------------------------- saving
    def onSave(self):
        if self._readonly:
            return
        conf = config.conf[config_spec.SECTION]
        conf["enabled"] = self.enabledCheck.GetValue()
        conf["exposeService"] = self.exposeCheck.GetValue()
        conf["preloadOnStart"] = self.preloadCheck.GetValue()
        conf["useDml"] = self.dmlCheck.GetValue()
        conf["modelRoot"] = self.pathHelper.pathControl.Value.strip()
        conf["verifyModels"] = self.verifyCheck.GetValue()
        conf["requireVerified"] = self.requireVerifiedCheck.GetValue()
        conf["allowBundledFallback"] = self.bundledFallbackCheck.GetValue()

        det_entry = self._det_entries[self.detChoice.GetSelection()]
        rec_entry = self._rec_entries[self.recChoice.GetSelection()]
        cls_value = "off"
        cls_index = self.clsChoice.GetSelection()
        cls_entry = self._cls_entries[cls_index]
        if cls_entry == "auto":
            cls_value = "auto"
        elif cls_entry is not None:
            cls_value = cls_entry.id
        conf["detModel"] = "" if det_entry is None else det_entry.id
        conf["recModel"] = "" if rec_entry is None else rec_entry.id
        conf["clsModel"] = cls_value
        conf["lang"] = self.langField.GetValue().strip()
        try:
            self._plugin.on_settings_saved()
        except Exception:
            log.exception("rapidOcr: applying settings failed")


def ui_message(text: str) -> None:
    try:
        import ui

        ui.message(text)
    except Exception:
        pass
