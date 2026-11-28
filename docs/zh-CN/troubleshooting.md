# 排错

## 快速定位

- **NVDA 日志**：`%TEMP%\nvda.log`（隔离测试配置时为 `<config>\nvda.log`）。搜 `rapidOcr`。
- **诊断信息**：设置 → RapidOCR → 「诊断信息…」，包含 Python/库版本、模型库路径、引擎状态、模型校验状态、高级参数覆盖（不含识别文本）。
- **单元测试**：`powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Unit`
- **真机自测**：先退出正在运行的 NVDA，再 `tools\run_nvda_selftest.ps1`（用隔离配置目录，不碰 `%APPDATA%\nvda`）。

## 常见问题

### 启动时提示缺少 MSVCP140_1.dll / onnxruntime 加载失败

onnxruntime 需要 Microsoft Visual C++ 运行库，NVDA 不带 `msvcp140_1.dll`。
安装 **Microsoft Visual C++ 2015-2022 Redistributable (x64)**，重启 NVDA。诊断信息里会显示预检问题。

### 设置里没有可用模型 / 识别报 NO_MODEL

- 确认插件 `lib/` 完整（安装包不要手动解压后删文件）；
- 确认「模型目录」指向的目录存在且含 `.onnx`；
- 若模型来自下载，检查是否只复制了 `.onnx` 而漏了识别模型的 `.txt` 字典；
- 「模型管理」里点「重新扫描」；内置示例模型损坏时重装插件。

### 模型显示「校验失败」

文件与官方 SHA256 不一致：可能是下载损坏、二次修改或文件名张冠李戴。
重新获取官方模型；或关闭「校验模型 SHA256」并关闭「只使用已校验的模型」（不推荐，仅用于自己的微调模型）。

### 识别结果是乱码 / 明显错字

通常是识别模型与字典不匹配：确认 `.txt` 与 rec 模型配套（官方模型用 `catalog.json` 登记的字典名）；不要把不同语种的字典混用。
另外阿拉伯语等 RTL 语言需要 `python-bidi`（本插件已内置），缺失时引擎会报 `RTL recognition requires the optional dependency 'python-bidi'`。

### 首次识别很慢 / NVDA 启动变慢

模型是懒加载的（首次识别才加载）。想要更快的首次识别，可开「启动时预加载模型」，代价是常驻内存。
若只需要服务，可把「启用 RapidOCR 服务」保持开启、预加载关闭。

### DirectML 不可用 / 勾选后仍是 CPU

- 「性能」里复选框置灰或状态行显示原因：常见是 Windows 低于 1903、未使用 DirectML 运行时（本插件已内置 onnxruntime-directml 1.24.4）、或显卡不支持 DX12。
- 双显卡：默认设备 0 往往是主显示/集显；到「高级参数 → DirectML 设备序号」改 0/1，保存后重新识别。可在任务管理器"性能"页确认哪个 GPU 是 0/1。
- 驱动问题会导致 DML 引擎初始化失败；插件会自动回退 CPU，诊断信息 `设备:` 行的 `fallback=` 会给出原因；更新显卡驱动后重试。
- 建议：tiny 模型用 CPU；small/medium/server 用 DirectML。

### 与其它插件冲突（numpy / onnxruntime）

本插件把自己的依赖放在 `globalPlugins/rapidOcr/lib` 并 `sys.path.append`。若另一个插件先加载了不同版本的 `numpy`/`onnxruntime`，Python 会复用先加载的模块。
诊断信息里可看到实际 `numpy`/`onnxruntime` 的路径；如路径不在本插件 `lib/` 下，说明被其它插件占位，建议调整插件加载顺序或联系该插件作者。

### NVDA+R 仍然是 Windows OCR

- `service` 构建没有识别入口；
- `test` 构建里 NVDA+R 劫持默认关闭：设置 → RapidOCR（测试）→ 勾选「用 RapidOCR 接管 NVDA+R」；
- 劫持失败会回退到 Windows OCR 并在日志记录异常。

### 日志里出现 `ignoredCallerParams`

调用方传入的参数被设置锁定（高级参数填了具体值）或不在白名单；这是预期行为，可通过「高级参数」把对应项改回 -1/跟随官方。

### 想完全停用但保留插件

设置里关闭「启用 RapidOCR 服务」：不加载推理引擎、不注册服务、不参与启动流程（仍会扫描模型库以展示设置）。

## 已知限制

- 只支持 NVDA 2026.3+（64 位 CPython 3.13）；2025.x 及更早是 32 位 CPython 3.11，onnxruntime 已无对应轮子。
- rapidocr 只做 det/cls/rec：没有版面分析、表格结构、文档方向（0/90/180/270）与阅读顺序。
- 进程内推理：onnxruntime/OpenCV 的 native crash 会带崩 NVDA（V1 已声明该风险）。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
