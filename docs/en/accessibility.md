# Interface Accessibility Guidelines (NVDA / wxPython)

All setting panels and dialog boxes of this plugin must comply with the following rules. These rules are based on the wx usage specifications in NVDA 2026.3 itself, as well as the practices established by the wxPython community ([wxPython 无障碍说明](https://discuss.wxpython.org/t/creating-nvda-accessible-applications/40334/2)).


## 1. Tag association: StaticText at the beginning

NVDA (as well as other Windows screen readers) considers the **`wx.StaticText`** immediately preceding a control to be the accessible name of that control.  
The basis for this association is **the order in which the controls are created, as determined by their size and their relationship to each other via HWND values**. Therefore:


```python
# Correct: create the label first and add it to the same sizer immediately before the control
label = wx.StaticText(panel, label=_("Model directory:"))
control = wx.TextCtrl(panel)
sizer.Add(label, flag=wx.ALIGN_CENTER_VERTICAL)
sizer.Add(control, flag=wx.EXPAND)
```

- Give priority to using NVDA’s `guiHelper.BoxSizerHelper.addLabeledControl(...)` or…
  `guiHelper.associateElements(label, control)`；
- The label of `wx.Button(label=...)` is itself an accessible name, so no additional label is required.
- **Do not use `SetName()` as a tag**: It only affects searches using `FindWindowByName`; screen readers will not recognize it.
- Every input control that can be focused must have a corresponding label; controls without labels will simply be read as “edit box/combo box” in NVDA.

## 2. Avoid using composite controls

Some wx controls are “composite windows”; the internal HWND that actually receives focus does not have a StaticText element in front of it, which causes the label association to become invalid.


| Prohibit | Replace |
|---|---|
| `wx.SpinCtrlDouble` | `wx.TextCtrl` (Verification during saving/Range of selection) |
| `wx.DirPickerCtrl` | `guiHelper.PathSelectionHelper` (TextCtrl + standalone button) |
| Custom drawing controls | Native controls, or implementing `wx.Accessible` and conducting real-device verification. |

Note: `wx.SpinCtrl` is a control that is also used in NVDA's own settings panel; it can be retained (use it for integer parameters).


## 3. Group Title

The section title cannot be simply formatted in bold as `wx.StaticText`; otherwise, screen readers will not read out the “group name”, and users will not know which section they are in when using the Tab key.  
It is necessary to use **`wx.StaticBoxSizer` to name the groups**.


```python
groupSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=_("服务与集成"))
group = guiHelper.BoxSizerHelper(self, sizer=groupSizer)
group.addItem(wx.CheckBox(self, label=_("启用 …")))
settingsSizerHelper.addItem(group)
```

NVDA will read out the label of the StaticBox as the group name. This setting must be applied both in the settings panel and on the Advanced Parameters tab.


## 4. Dialog box specifications

- Use `wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER`;
- The button area must be defined using `CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)` (or `wx.CLOSE`), and the corresponding function must be called accordingly.
`SetAffirmativeId(...)`, `SetEscapeId(...)`: Use **Esc to close the window, and Enter to activate the default button**.

- After opening it, focus on the first meaningful control element (`wx.CallAfter(control.SetFocus)`).
- Do not nest unnecessary scrolling containers within dialog boxes; use `wx.Notebook` for pagination when there is a large amount of content.
- A `wx.StaticText` tag must be placed before a list control (`wx.ListCtrl`).

## 5. Static inspection

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -A11y
```

`tools/check_a11y.py` Check:


- Prohibit `wx.SpinCtrlDouble` / `wx.DirPickerCtrl` / `.SetName(`;
- `wx.Dialog` must include both `CreateStdDialogButtonSizer` and `SetEscapeId`.
- `wx.ListCtrl` The first 25 lines must contain `wx.StaticText`;
- A message indicating that a UI file does not use any tag-assisted functions.

## 6. List of verifications on actual devices (NVDA 2026.3)

1. **Advanced Parameters** (Settings → RapidOCR → Advanced Parameters…):
   - When using the Tab key to navigate to the first item, it should be displayed as something like “Text Confidence Threshold (Global.text_score) Editing Field -1”.
   - The 4 tabs are readable; each option in the integer/drop-down/checkbox fields has a corresponding name.
   - Esc closes the window; Enter triggers the “OK” button; Tab maintains the same order as the visual display.
2. **Model Library**: The text displayed in the field where users enter the directory should read “Model Directory: Editing Field”; the “Browse…” button should be clearly readable; the model summary should also be easily understandable.
3. **Model Management**: In the list view, it is displayed as "Model List: List"; the column headers are readable; press Esc to close the window.
4. **Test Panel**: Each control element, including the integer field for the “automatic refresh interval”, has a name; the names of all self-check buttons are complete and clear.

If an item still only displays as an "edit box/combo box" without a name, please record the following information: **dialog box, tab, row number, and the content read by NVDA** – this will help in locating the issue.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
