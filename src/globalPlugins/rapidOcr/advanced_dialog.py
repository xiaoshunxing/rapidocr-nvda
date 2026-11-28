"""Advanced parameter dialog — NVDA accessible, native wx controls.

Accessibility rules applied here (see docs/accessibility.md):
* every input is created by ``guiHelper.BoxSizerHelper.addLabeledControl`` so
  the ``wx.StaticText`` label is created and placed immediately before the
  control (NVDA reads that preceding static text as the accessible name);
* generic/composite controls whose inner HWND breaks label association
  (``wx.SpinCtrlDouble``, ``wx.DirPickerCtrl``) are avoided: floats use plain
  ``wx.TextCtrl``, integers use ``wx.SpinCtrl`` (the same control NVDA itself
  uses in its settings), booleans/enums use ``wx.Choice``;
* the dialog uses a standard button sizer, ``SetEscapeId`` and an initial
  focus so Escape/Enter/tab order behave like native dialogs.

Values keep the "-1 / follow the official default" sentinel semantics: -1 (numbers) or ""
(booleans/enums) are not written into RapidOCR params.
"""

from __future__ import annotations

import addonHandler
import wx
from gui import guiHelper
from logHandler import log

from . import config_spec
from .engine import ADVANCED_TO_PARAMS

addonHandler.initTranslation()

#: (key, Chinese name, kind, options, tooltip)
#: kind: "int" -> (min, max); "float" -> (min, max); "tristate" / "enum" -> options
GROUPS = [
    (
        _("Image and Global Context"),
        [
            (
                "textScore",
                _("Text confidence threshold"),
                "float",
                (-1.0, 1.0),
                _(
                    "Global.text_score; The default value set by the official team is 0.5. Lines identified as having a score lower than this value will be discarded."
                ),
            ),
            (
                "maxSideLen",
                _("Maximum side length of the image (in pixels)"),
                "int",
                (-1, 10000),
                _(
                    "Global.max_side_len: The default value set by the official team is 2000. If this value is exceeded, the size will be reduced proportionally."
                ),
            ),
            (
                "minSideLen",
                _("Minimum side length of the image (in pixels)"),
                "int",
                (-1, 10000),
                _(
                    "Global.min_side_len: The default value set by the official team is 30. If this value is set to a smaller number, the image will be scaled proportionally in size."
                ),
            ),
            (
                "minHeight",
                _("Minimum height for edge filling (in pixels)"),
                "int",
                (-1, 10000),
                _(
                    "Global.min_height; The default value set by the official specifications is 30. This value is used when padding the edges of screenshots containing single-line text."
                ),
            ),
            (
                "widthHeightRatio",
                _("Threshold for the aspect ratio of border fill"),
                "float",
                (-1.0, 50.0),
                _(
                    "Global.width_height_ratio: The default value set by the official team is 8. If the aspect ratio exceeds this value, borders will be added at the top and bottom to adjust the display."
                ),
            ),
            (
                "preprocess",
                _("Enable image preprocessing"),
                "tristate",
                (),
                _(
                    "Global.use_preprocess_img; If this option is disabled, the width parameter will not take effect."
                ),
            ),
            (
                "verticalPadding",
                _("Enable vertical edge filling"),
                "tristate",
                (),
                _(
                    "Global.use_vertical_padding; When this option is disabled, the padding parameter will no longer take effect."
                ),
            ),
            (
                "returnWordBox",
                _("Return the coordinate values for each character."),
                "tristate",
                (),
                _(
                    "Global.return_word_box; It is required for NVDA to locate the result window by clicking on it."
                ),
            ),
        ],
    ),
    (
        _("Text detection"),
        [
            (
                "detThresh",
                _("Binaryization threshold"),
                "float",
                (-1.0, 1.0),
                _("Det.thresh; the default value set by the official team is 0.3."),
            ),
            (
                "detBoxThresh",
                _("Text box threshold"),
                "float",
                (-1.0, 1.0),
                _("Det.box_thresh; The default value set by the official team is 0.5."),
            ),
            (
                "detUnclipRatio",
                _("Text box border expansion ratio"),
                "float",
                (-1.0, 5.0),
                _("Det.unclip_ratio; the default value set by the official team is 1.6."),
            ),
            (
                "detLimitSideLen",
                _("Detect the side length"),
                "int",
                (-1, 10000),
                _(
                    "Det.limit_side_len; the default value set by the official specifications is 736."
                ),
            ),
            (
                "detMaxCandidates",
                _("Maximum number of candidate boxes"),
                "int",
                (-1, 100000),
                _("Det.max_candidates; The default value set by the official team is 1000."),
            ),
            (
                "detLimitType",
                _("Side length limitation method"),
                "enum",
                ("", "min", "max"),
                _('Det.limit_type; The default value set by the official specifications is "min".'),
            ),
            (
                "detScoreMode",
                _("Scoring mechanism"),
                "enum",
                ("", "fast", "slow"),
                _("det.score_mode; The default value set by the official team is “fast”."),
            ),
            (
                "useDilation",
                _("expansion treatment"),
                "tristate",
                (),
                _(
                    "Det.use_dilation; This option is enabled by default according to the official specifications."
                ),
            ),
        ],
    ),
    (
        _("Direction classification and recognition"),
        [
            (
                "clsThresh",
                _("Direction classification threshold"),
                "float",
                (-1.0, 1.0),
                _("Cls.cls_thresh; The default value set by the official team is 0.9."),
            ),
            (
                "clsBatchNum",
                _("Batch size based on direction classification"),
                "int",
                (-1, 128),
                _("Cls.cls_batch_num; The default value set by the official team is 6."),
            ),
            (
                "recBatchNum",
                _("Identify the batch size"),
                "int",
                (-1, 128),
                _("Rec.rec_batch_num; the default value set by the official team is 6."),
            ),
        ],
    ),
    (
        _("Engine and threads"),
        [
            (
                "intraOpNumThreads",
                _("Number of reasoning threads"),
                "int",
                (-1, 64),
                _(
                    "EngineConfig.onnxruntime.intra_op_num_threads; The default value set by the official documentation is -1 (automatic selection)."
                ),
            ),
            (
                "interOpNumThreads",
                _("Number of parallel threads for the operator"),
                "int",
                (-1, 64),
                _(
                    "EngineConfig.onnxruntime.inter_op_num_threads; The default value set by the official documentation is -1 (automatic selection)."
                ),
            ),
            (
                "dmlDeviceId",
                _("DirectML Device Serial Number"),
                "int",
                (-1, 15),
                _(
                    "DirectML adapter ID (DXGI): 0 = Default/main display GPU; For systems with multiple GPUs, this can be confirmed in Task Manager. This setting takes effect only when the “Use DirectML” option is selected."
                ),
            ),
        ],
    ),
]

_TRISTATE_LABELS = [_("Follow the official guidelines."), _("open"), _("close")]
_TRISTATE_VALUES = ["", "true", "false"]

_HINT = _(
    'The value -1 or "Follow the official settings" indicates that no parameters should be written; in this case, the default settings of RapidOCR will be used, and this setting can also be overridden when called by other plugins.'
    "Entering a specific value will lock that setting (overwrites made by the caller will be ignored)."
)


class AdvancedSettingsDialog(wx.Dialog):
    def __init__(self, parent, plugin):
        super().__init__(
            parent,
            title=_("Advanced parameters for RapidOCR"),
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
        )
        self.plugin = plugin
        self._controls: dict[str, tuple[str, object, tuple]] = {}
        self._first_control = None
        self._build()
        self.SetMinSize((680, 470))
        self.SetSize((720, 500))
        self.CentreOnParent()
        wx.CallAfter(self._focus_first)

    # --------------------------------------------------------------- layout
    def _build(self) -> None:
        outer = wx.BoxSizer(wx.VERTICAL)

        hint = wx.StaticText(self, label=_HINT)
        hint.Wrap(680)
        outer.Add(hint, flag=wx.EXPAND | wx.ALL, border=10)

        notebook = wx.Notebook(self)
        values = config_spec.load_advanced()
        for title, items in GROUPS:
            notebook.AddPage(self._build_page(notebook, title, items, values), title)
        outer.Add(notebook, proportion=1, flag=wx.EXPAND | wx.LEFT | wx.RIGHT, border=10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        resetButton = wx.Button(
            self, label=_("Restore all settings to the official default values.")
        )
        resetButton.Bind(wx.EVT_BUTTON, self._on_reset)
        buttons.Add(resetButton, flag=wx.ALIGN_CENTER_VERTICAL)
        buttons.AddStretchSpacer()
        buttons.Add(
            self.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), flag=wx.ALIGN_CENTER_VERTICAL
        )
        outer.Add(buttons, flag=wx.EXPAND | wx.ALL, border=10)

        self.SetSizer(outer)
        self.SetAffirmativeId(wx.ID_OK)
        self.SetEscapeId(wx.ID_CANCEL)
        self.Bind(wx.EVT_BUTTON, self._on_save, id=wx.ID_OK)

    def _build_page(self, parent, title: str, items, values) -> wx.Panel:
        page = wx.Panel(parent)
        # A named StaticBox group gives the page an accessible group label
        # (NVDA announces “…grouping”; merely the tab label is not always sufficient.)
        group = wx.StaticBoxSizer(wx.VERTICAL, page, label=title)
        helper = guiHelper.BoxSizerHelper(page, sizer=group)

        for key, name, kind, options, tooltip in items:
            label_text = f"{name}（{self._official_name(key)}）"
            # Create the StaticText BEFORE the control so it is the control's
            # preceding HWND sibling (NVDA reads it as the accessible name).
            label = wx.StaticText(page, label=label_text)
            control = self._make_control(page, kind, options, values.get(key))
            control.SetToolTip(tooltip)
            sizer = guiHelper.associateElements(label, control)
            helper.addItem(sizer, flag=wx.EXPAND | wx.BOTTOM, border=8)
            self._controls[key] = (kind, control, options)
            if self._first_control is None:
                self._first_control = control

        page.SetSizer(group)
        return page

    @staticmethod
    def _official_name(key: str) -> str:
        entry = ADVANCED_TO_PARAMS.get(key)
        return entry[0] if entry else key

    # ------------------------------------------------------------- controls
    @staticmethod
    def _make_control(parent, kind: str, options, value):
        if kind == "int":
            minimum, maximum = options
            control = wx.SpinCtrl(parent, min=minimum, max=maximum)
            control.SetValue(int(value) if isinstance(value, (int, float)) else -1)
            return control
        if kind == "float":
            control = wx.TextCtrl(parent)
            style = control.GetWindowStyleFlag()
            control.SetWindowStyleFlag(style | wx.TE_RIGHT)
            if isinstance(value, (int, float)) and float(value) != -1.0:
                control.SetValue(f"{float(value):g}")
            else:
                control.SetValue("-1")
            return control
        if kind == "tristate":
            control = wx.Choice(parent, choices=_TRISTATE_LABELS)
            control.SetSelection(
                0 if value in ("", None) else (1 if str(value).lower() == "true" else 2)
            )
            return control
        labels = [_("Follow the official guidelines.")] + [option for option in options if option]
        control = wx.Choice(parent, choices=labels)
        if value in options and value != "":
            control.SetSelection(list(options).index(value))
        else:
            control.SetSelection(0)
        return control

    @staticmethod
    def _read_control(kind: str, control, options):
        if kind == "int":
            return control.GetValue()
        if kind == "float":
            text = control.GetValue().strip()
            if text == "":
                return -1.0
            try:
                number = float(text)
            except ValueError as exc:
                raise ValueError(
                    _(
                        "Please enter a number. (-1 indicates following the official default settings.)"
                    )
                ) from exc
            minimum, maximum = options
            if number == -1.0:
                return -1.0
            if not (minimum <= number <= maximum):
                raise ValueError(
                    _("Value out of range: {minimum} ~ {maximum}").format(
                        minimum=minimum, maximum=maximum
                    )
                )
            return round(number, 4)
        if kind == "tristate":
            index = control.GetSelection()
            return _TRISTATE_VALUES[index if index >= 0 else 0]
        index = control.GetSelection()
        if index <= 0:
            return ""
        return options[index] if index < len(options) else ""

    # --------------------------------------------------------------- events
    def _focus_first(self):
        if self._first_control is not None:
            self._first_control.SetFocus()

    def _on_reset(self, event):
        defaults = config_spec.advanced_defaults()
        for key, (kind, control, _options) in self._controls.items():
            value = defaults.get(key)
            if kind == "int":
                control.SetValue(int(value))
            elif kind == "float":
                control.SetValue("-1" if float(value) == -1.0 else f"{float(value):g}")
            else:
                control.SetSelection(0)
        _speak(_("All default official settings have been restored. (Save after confirmation.)"))

    def _on_save(self, event):
        values = {}
        for key, (kind, control, _options) in self._controls.items():
            try:
                values[key] = self._read_control(kind, control, options)
            except ValueError as exc:
                _speak(str(exc))
                wx.MessageBox(str(exc), _("Incorrect input."), style=wx.ICON_ERROR, parent=self)
                control.SetFocus()
                return
        try:
            config_spec.save_advanced(values)
            if self.plugin is not None:
                self.plugin.engine().invalidate()
        except Exception:
            log.exception("rapidOcr: saving advanced settings failed")
            wx.MessageBox(
                _("Saving the advanced parameters failed. For details, refer to the NVDA logs."),
                _("error"),
                parent=self,
            )
            return
        _speak(_("Advanced parameters have been saved."))
        self.EndModal(wx.ID_OK)


def _speak(text: str) -> None:
    try:
        import ui

        ui.message(text)
    except Exception:
        log.debug(str(text))
