# rapidocr-nvda

[![CI](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/ci.yml)
[![License: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue)](LICENSE)
[![NVDA 2026.3+](https://img.shields.io/badge/NVDA-2026.3%2B-4D6BFE)](https://www.nvaccess.org/)

把 [RapidOCR](https://github.com/RapidAI/RapidOCR) 与 ONNX Runtime 集成进 NVDA
的本地离线 OCR 插件。模型只从本地模型库读取，**运行时不联网**，没有遥测。

## 特点

- **隐私优先**：截图、识别文本、模型使用情况都不离开本机。
- **离线可审计**：运行时没有下载器、镜像或 HTTP 客户端。
- **不只一个对话框**：向其它插件提供带版本号的服务 API（`apiVersion = 1`）。
- **本地模型库**：内置 42 个官方模型元数据；可选 SHA-256 校验；支持自备模型。
- **CPU / DirectML**：同一运行时，GPU 不可用时自动回退 CPU。
- **无障碍界面**：原生 wx 控件、前置标签、命名分组、标准按钮区，CI 含静态无障碍检查。

## 系统要求

- Windows 10/11，64 位。
- NVDA **2026.3** 或更高（64 位 CPython 3.13）。
- 安装 Microsoft Visual C++ 2015-2022 Redistributable (x64)（ONNX Runtime 需要）。

## 安装

1. 从 [Releases](https://github.com/xiaoshunxing/rapidocr-nvda/releases) 下载
   `rapidOcr-1.0.0.nvda-addon`。
2. NVDA 菜单：**工具 → 附加组件商店 → 从文件安装…**，选择该文件。
3. 重启 NVDA。

随包附带 PP-OCRv6 tiny 检测/识别模型（约 6 MB），装完即可用；正式使用建议换成
更大的模型。

## 使用

- 按 **NVDA+Shift+R** 识别当前导航对象。
- 结果窗口支持方向键导航、Enter 激活鼠标位置、Esc 关闭。
- 在 **NVDA 设置 → RapidOCR** 中配置服务、模型库、模型选择、性能与高级参数。
- **设置 → RapidOCR → 模型管理…** 可导入/删除模型；识别模型需要同目录的字典 `.txt`。
- **设置 → RapidOCR → 诊断信息…** 显示运行时、provider、所选设备、模型状态与回退原因，
  不包含识别文本。

## 给其它插件调用

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # rapidOcr 未安装或未启用
    ...

if service.isReady():
    result = service.recognize(image_bytes, timeout=30.0)
    for line in result.lines:
        print(line.text, line.score, line.box)
```

`recognize()` 不能在 NVDA 主线程调用；请使用 `recognizeAsync(image, callback)`，
或在自建线程里调用同步接口。完整契约见 [docs/en/api.md](docs/en/api.md)（英文）。

## 模型

- 默认模型库：`%configPath%\rapidOcr\models`（通常是 `%APPDATA%\nvda`）。
- 可在 **设置 → RapidOCR → 模型库** 改为任意本地目录（离线部署可用共享盘）。
- 目录内置 42 个官方模型的识别/校验元数据，只用于识别与校验，**不会下载**。
- 内置 tiny 模型**不支持日文**，精度低于 small/medium；正式使用建议导入
  `PP-OCRv6_small`（检测+识别，约 31 MB）或更大模型。
- 校验可选。开启 `requireVerified` 时只允许已校验模型；自定义模型可提供旁路
  `<model>.onnx.sha256` 文件。

## 隐私

- 运行时不联网、无遥测、无统计。
- 识别文本不写入 NVDA 日志。
- 模型与模型索引存放在 NVDA 配置目录下。
- 可选 SHA-256 校验仅用于完整性检查，不代表模型来源或许可。

## 构建与测试

前置：Python 3.13（x64）、Git、Windows PowerShell 5.1+。

```powershell
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File tools\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Unit
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -A11y
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -I18n
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Sanitize
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Badges
powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Package
python tools\build_addon.py
```

完整模型矩阵（约 930 MB）：`python tools\fetch_models.py` 后运行
`tools\run_tests.ps1 -Engine`。真机自测：先退出 NVDA，再运行
`tools\run_nvda_selftest.ps1`。

## 文档

- [使用说明](docs/zh-CN/usage.md)
- [模型库规范](docs/zh-CN/model-library.md)
- [服务 API](docs/en/api.md)
- [架构](docs/en/architecture.md)
- [无障碍](docs/zh-CN/accessibility.md)
- [设计意图](docs/zh-CN/design-intent.md)
- [排错](docs/zh-CN/troubleshooting.md)
- [隐私](docs/zh-CN/privacy.md)

## 许可

本插件以 **GPL-2.0-or-later** 发布，见 [LICENSE](LICENSE)。

分发包捆绑 Apache-2.0、MIT/BSD 与 LGPL-3.0-or-later 组件；为兼容起见，包含这些
组件的二进制包整体按 GPL-3.0-or-later 条款传递。详见
[addon/licenses/NOTICE.md](addon/licenses/NOTICE.md) 与
[addon/licenses/bundled-models.md](addon/licenses/bundled-models.md)。

RapidOCR 是其作者的独立项目。本插件由贡献者维护，与 RapidAI、百度、飞桨、
PaddleOCR、微软或 NV Access 无隶属、背书或赞助关系。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
