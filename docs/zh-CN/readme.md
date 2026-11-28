# rapidOcr for NVDA

在 NVDA 内运行的本地离线 OCR，基于 RapidOCR 与 ONNX Runtime。

## 系统要求

- Windows 10/11，64 位。
- NVDA 2026.3 或更高。
- Microsoft Visual C++ 2015-2022 Redistributable (x64)。

## 安装

1. 下载 `rapidOcr-1.0.0.nvda-addon`。
2. NVDA：工具 → 附加组件商店 → 从文件安装…，选择该文件。
3. 重启 NVDA。

随包附带 PP-OCRv6 tiny 检测/识别模型，装完即可用；精度低于更大模型，且不支持日文。

## 识别

把导航对象移到要读的内容上，按 **NVDA+Shift+R**。结果窗口支持方向键导航、
Enter 激活鼠标位置、Esc 关闭。

标准版不替换 NVDA 自带的 Windows OCR；`NVDA+R` 仍是 Windows OCR。

## 设置

**NVDA 设置 → RapidOCR** 包含：

- **服务与集成**：启用服务、允许其它插件调用、启动时预加载。
- **模型库**：模型目录、摘要、模型管理、重新扫描。
- **模型选择**：检测 / 识别 / 方向分类模型。
- **性能**：DirectML 复选框与设备序号。
- **高级参数**：四个页签；`-1` 表示「官方默认 / 由调用方决定」。
- **诊断信息**：运行时、provider、设备、模型状态、回退原因；不包含识别文本。

## 模型管理

导入 `.onnx` 文件；识别模型还需要同目录的字典 `.txt`。官方模型与内置 SHA-256
目录比对；自定义模型可用旁路 `<model>.onnx.sha256`。

默认模型库为 `%configPath%\rapidOcr\models`，可改为任意本地目录（离线部署可用共享盘）。

## 给其它插件

服务注册为 `builtins._rapidOcrService`，也可 `import rapid_ocr_service`。详见
[api.md](../en/api.md)（英文）。

## 隐私

运行时不联网、无遥测、识别文本不写日志。详见 [privacy.md](privacy.md)。

## 排错

见 [troubleshooting.md](troubleshooting.md)。诊断信息是最快的入口，可查看运行时、
模型状态与 DirectML 回退原因。

## 许可

GPL-2.0-or-later。第三方组件与模型权重见 `addon/licenses/NOTICE.md` 与
`addon/licenses/bundled-models.md`。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
