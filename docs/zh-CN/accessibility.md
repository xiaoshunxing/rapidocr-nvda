# 界面无障碍规范（NVDA / wxPython）

本插件的所有设置面板与对话框都必须遵守以下规则。规则依据 NVDA 2026.3 自身的 wx 用法与 wxPython 社区实践
（[wxPython 无障碍说明](https://discuss.wxpython.org/t/creating-nvda-accessible-applications/40334/2)）。

## 1. 标签关联：前置 StaticText

NVDA（以及其他 Windows 读屏）把**控件前面紧邻的 `wx.StaticText`** 当作控件的可访问名称。
关联依据是 **sizer 顺序 + HWND 兄弟创建顺序**，因此：

```python
# 正确：标签先创建、紧挨着控件加入同一个 sizer
label = wx.StaticText(panel, label=_("模型目录："))
control = wx.TextCtrl(panel)
sizer.Add(label, flag=wx.ALIGN_CENTER_VERTICAL)
sizer.Add(control, flag=wx.EXPAND)
```

- 优先使用 NVDA 的 `guiHelper.BoxSizerHelper.addLabeledControl(...)` 或
  `guiHelper.associateElements(label, control)`；
- `wx.Button(label=...)` 的 label 本身就是可访问名称，无需额外标签；
- **不要用 `SetName()` 当标签**：它只影响 `FindWindowByName` 查找，读屏不会读；
- 每个可聚焦输入控件都必须有前置标签；没有标签的控件在 NVDA 里只会读"编辑框/组合框"。

## 2. 避免复合控件

某些 wx 控件是"复合窗口"，真正获得焦点的内部 HWND 前面没有 StaticText，标签关联会失效：

| 禁止 | 替代 |
|---|---|
| `wx.SpinCtrlDouble` | `wx.TextCtrl`（保存时校验/夹取范围） |
| `wx.DirPickerCtrl` | `guiHelper.PathSelectionHelper`（TextCtrl + 独立按钮） |
| 自定义绘制控件 | 原生控件，或实现 `wx.Accessible` 并真机验证 |

说明：`wx.SpinCtrl` 是 NVDA 自身设置面板也在用的控件，可以保留（整数参数用它）。

## 3. 分组标题

节标题不能只用加粗的 `wx.StaticText`——那样读屏不会播报"分组名"，用户 Tab 时也不知道自己处在哪个区。
必须使用 **`wx.StaticBoxSizer` 命名分组**：

```python
groupSizer = wx.StaticBoxSizer(wx.VERTICAL, self, label=_("服务与集成"))
group = guiHelper.BoxSizerHelper(self, sizer=groupSizer)
group.addItem(wx.CheckBox(self, label=_("启用 …")))
settingsSizerHelper.addItem(group)
```

NVDA 会把 StaticBox 的 label 作为分组名称播报。设置面板与高级参数页签都必须这样做。

## 4. 对话框规范

- 使用 `wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER`；
- 按钮区必须用 `CreateStdDialogButtonSizer(wx.OK | wx.CANCEL)`（或 `wx.CLOSE`），并调用
  `SetAffirmativeId(...)`、`SetEscapeId(...)`，让 **Esc 关闭、Enter 触发默认按钮**；
- 打开后把焦点放到第一个有意义的控件（`wx.CallAfter(control.SetFocus)`）；
- 不要在对话框里嵌套不必要的滚动容器；内容多时用 `wx.Notebook` 分页；
- 列表控件（`wx.ListCtrl`）前必须有 `wx.StaticText` 标签。

## 5. 静态检查

```powershell
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -A11y
```

`tools/check_a11y.py` 检查：

- 禁止 `wx.SpinCtrlDouble` / `wx.DirPickerCtrl` / `.SetName(`；
- `wx.Dialog` 必须有 `CreateStdDialogButtonSizer` 与 `SetEscapeId`；
- `wx.ListCtrl` 前 25 行必须有 `wx.StaticText`；
- 提示未使用标签辅助函数的 UI 文件。

## 6. 真机验证清单（NVDA 2026.3）

1. **高级参数**（设置 → RapidOCR → 高级参数…）：
   - Tab 进入第一项，应读类似「文本置信度阈值（Global.text_score） 编辑框 -1」；
   - 4 个页签可读；整数/下拉/复选框每项都有名称；
   - Esc 关闭；Enter 触发"确定"；Tab 顺序与视觉顺序一致。
2. **模型库**：焦点到目录输入框应读「模型目录： 编辑框」；「浏览…」按钮可读；模型摘要可读。
3. **模型管理**：列表读「模型列表： 列表」；列头可读；Esc 关闭。
4. **测试面板**：每个控件（含"自动刷新间隔"整数框）都有名称；自检按钮名称完整。

若某项仍只读"编辑框/组合框"而没有名称，请记录：**对话框、页签、第几行、NVDA 读到的内容**，以便定位。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
