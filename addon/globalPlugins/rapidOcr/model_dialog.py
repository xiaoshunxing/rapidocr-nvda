"""Model manager dialog: local model library operations (import/verify/remove)."""

from __future__ import annotations

import os

import addonHandler
import wx
from logHandler import log

from .model_library import TASK_LABELS

addonHandler.initTranslation()


def _fmt_size(size: int) -> str:
    if size >= 1_000_000_000:
        return f"{size / 1_000_000_000:.2f} GB"
    if size >= 1_000_000:
        return f"{size / 1_000_000:.1f} MB"
    return f"{size / 1000:.0f} KB"


def _fmt_verified(verified) -> str:
    if verified is True:
        return _("Verified")
    if verified is False:
        return _("Verification failed.")
    return _("Not verified")


class ModelManagerDialog(wx.Dialog):
    def __init__(self, parent, plugin):
        super().__init__(parent, title=_("RapidOCR Model Management"))
        self.plugin = plugin
        self.library = plugin.library()
        self._entries = []
        self._build()
        self._refresh()
        self.SetSize((900, 520))
        self.CentreOnParent()

    # --------------------------------------------------------------- layout
    def _build(self) -> None:
        sizer = wx.BoxSizer(wx.VERTICAL)
        # A plain preceding StaticText gives the list its accessible name.
        self.listLabel = wx.StaticText(self, label=_("Model List:"))
        sizer.Add(self.listLabel, flag=wx.LEFT | wx.TOP, border=8)
        self.listCtrl = wx.ListCtrl(self, style=wx.LC_REPORT | wx.LC_SINGLE_SEL)
        for index, (title, width) in enumerate(
            (
                (_("Type"), 90),
                (_("Name"), 240),
                (_("Source"), 60),
                (_("Size"), 80),
                (_("Verification"), 80),
                (_("Status"), 60),
                (_("Problem"), 240),
            )
        ):
            self.listCtrl.InsertColumn(index, title, width=width)
        sizer.Add(self.listCtrl, proportion=1, flag=wx.EXPAND | wx.ALL, border=8)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.importButton = wx.Button(self, label=_("Import model…"))
        self.removeButton = wx.Button(self, label=_("Delete"))
        self.verifyButton = wx.Button(self, label=_("Re-verify"))
        self.openButton = wx.Button(self, label=_("Open model directory"))
        self.rescanButton = wx.Button(self, label=_("Rescan"))
        for button in (
            self.importButton,
            self.removeButton,
            self.verifyButton,
            self.openButton,
            self.rescanButton,
        ):
            buttons.Add(button, flag=wx.RIGHT, border=6)
        buttons.AddStretchSpacer()
        buttons.Add(self.CreateStdDialogButtonSizer(wx.CLOSE), flag=wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(buttons, flag=wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, border=8)

        self.pathText = wx.StaticText(self, label="")
        sizer.Add(self.pathText, flag=wx.LEFT | wx.BOTTOM, border=4)
        self.summaryText = wx.StaticText(self, label="")
        sizer.Add(self.summaryText, flag=wx.LEFT | wx.BOTTOM, border=8)
        self.SetSizer(sizer)

        self.importButton.Bind(wx.EVT_BUTTON, self._on_import)
        self.removeButton.Bind(wx.EVT_BUTTON, self._on_remove)
        self.verifyButton.Bind(wx.EVT_BUTTON, self._on_verify)
        self.openButton.Bind(wx.EVT_BUTTON, self._on_open)
        self.rescanButton.Bind(wx.EVT_BUTTON, self._on_rescan)

        self.SetAffirmativeId(wx.ID_CLOSE)
        self.SetEscapeId(wx.ID_CLOSE)
        self.Bind(wx.EVT_BUTTON, self._on_close, id=wx.ID_CLOSE)
        wx.CallAfter(self.listCtrl.SetFocus)

    # -------------------------------------------------------------- refresh
    def _refresh(self) -> None:
        self.library.scan()
        self._entries = sorted(
            self.library.entries(), key=lambda entry: (entry.task, entry.path.name.lower())
        )
        self.listCtrl.DeleteAllItems()
        for entry in self._entries:
            status = _("available") if entry.usable else _("Unavailable")
            row = self.listCtrl.InsertItem(
                self.listCtrl.GetItemCount(), TASK_LABELS.get(entry.task, entry.task)
            )
            self.listCtrl.SetItem(row, 1, entry.path.name)
            self.listCtrl.SetItem(
                row, 2, _("Built-in") if entry.source == "bundled" else _("local")
            )
            self.listCtrl.SetItem(row, 3, _fmt_size(entry.size_bytes))
            self.listCtrl.SetItem(row, 4, _fmt_verified(entry.verified))
            self.listCtrl.SetItem(row, 5, status)
            self.listCtrl.SetItem(row, 6, "；".join(entry.problems))
        self.pathText.SetLabel(_("Model directory: {root}").format(root=self.library.root))
        usable_count = sum(1 for entry in self._entries if entry.usable)
        self.summaryText.SetLabel(
            _("{count} models · {size} ({usable} usable)").format(
                count=len(self._entries),
                size=_fmt_size(self.library.disk_usage()),
                usable=usable_count,
            )
        )
        self.Layout()

    def _selected_entry(self):
        index = self.listCtrl.GetFirstSelected()
        if index < 0 or index >= len(self._entries):
            return None
        return self._entries[index]

    # -------------------------------------------------------------- actions
    def _on_import(self, event):
        wildcard = _("Model files (*.onnx; *.txt) | *.onnx; *.txt | All files (*.*) | *.*")
        with wx.FileDialog(
            self,
            _(
                "Import a local model (for recognition models, both the dictionary file and the .txt file must be selected)."
            ),
            wildcard=wildcard,
            style=wx.FD_OPEN | wx.FD_MULTIPLE | wx.FD_FILE_MUST_EXIST,
        ) as dialog:
            if dialog.ShowModal() != wx.ID_OK:
                return
            paths = dialog.GetPaths()
        if not paths:
            return
        try:
            report = self.library.import_files(paths)
        except Exception as exc:
            log.exception("rapidOcr: import failed")
            wx.MessageBox(str(exc), _("Import failed."), style=wx.ICON_ERROR, parent=self)
            return
        self._refresh()
        message = report.summary()
        if report.errors:
            message += "\n" + "\n".join(report.errors[:5])
            wx.MessageBox(message, _("Import results"), style=wx.ICON_WARNING, parent=self)
        else:
            _speak(message)

    def _on_remove(self, event):
        entry = self._selected_entry()
        if entry is None:
            _speak(_("Please select a model first."))
            return
        if entry.source == "bundled":
            wx.MessageBox(
                _("The built-in example models cannot be deleted."),
                _("Cannot be deleted."),
                style=wx.ICON_INFORMATION,
                parent=self,
            )
            return
        if (
            wx.MessageBox(
                _("Are you sure you want to delete the model {name}?").format(name=entry.path.name),
                _("Confirm deletion"),
                style=wx.YES_NO | wx.ICON_QUESTION,
                parent=self,
            )
            != wx.YES
        ):
            return
        try:
            self.library.remove(entry)
        except Exception as exc:
            wx.MessageBox(str(exc), _("Deletion failed."), style=wx.ICON_ERROR, parent=self)
            return
        self._refresh()
        _speak(_("Deleted"))

    def _on_verify(self, event):
        entry = self._selected_entry()
        if entry is None:
            _speak(_("Please select a model first."))
            return
        try:
            refreshed = self.library.verify_entry(entry)
        except Exception as exc:
            wx.MessageBox(str(exc), _("Verification failed."), style=wx.ICON_ERROR, parent=self)
            return
        self._refresh()
        if refreshed.verified is True:
            _speak(_("Verification passed."))
        elif refreshed.verified is False:
            wx.MessageBox(
                "；".join(refreshed.problems) or _("Verification failed."),
                _("Verification failed."),
                style=wx.ICON_WARNING,
                parent=self,
            )
        else:
            _speak(_("Not verified (no hash value available for comparison)."))

    def _on_open(self, event):
        try:
            os.startfile(str(self.library.ensure_root()))
        except Exception:
            log.exception("rapidOcr: cannot open model directory")

    def _on_rescan(self, event):
        self._refresh()
        _speak(_("Re-scanning has been completed."))

    def _on_close(self, event):
        self.EndModal(wx.ID_CLOSE)


def _speak(text: str) -> None:
    try:
        import ui

        ui.message(text)
    except Exception:
        log.debug(text)
