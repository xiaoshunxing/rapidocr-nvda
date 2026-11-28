# rapidocr-nvda（RapidOCR 本地 OCR 服务）

[![tests](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/tests.yml/badge.svg)](https://github.com/xiaoshunxing/rapidocr-nvda/actions/workflows/tests.yml)
[![license: GPL-2.0-or-later](https://img.shields.io/badge/license-GPL--2.0--or--later-blue.svg)](COPYING.txt)

把 **RapidOCR**（PaddleOCR 模型的 ONNX 实现）运行在 NVDA 内置 Python 中，向其它
NVDA 插件提供**本地、离线**的 OCR 服务。模型只从本地模型库读取，运行时不联网。

本插件是**纯服务**：不提供识别入口或结果窗口；识别能力由其它插件通过
服务 API 调用。设置面板用于管理服务、模型库、模型选择、性能、高级参数与诊断。

本插件与 NV Access、RapidAI、百度/飞桨没有隶属关系；许可为 **GPL-2.0-or-later**。

## 功能

- 服务 API（`apiVersion = 1`）：同步/异步识别、取消、状态、模型列表、事件。
- 本地模型库：扫描、导入、删除、可选 SHA-256 校验、旁路哈希、磁盘统计。
- 42 个官方模型的识别/校验元数据（`catalog.json`），运行时不下载。
- CPU / DirectML 双后端，DirectML 失败自动回退 CPU。
- 设置面板、模型管理、高级参数、诊断信息（不含识别文本）。
- 英文源码 + 简体中文翻译；中英文档与公开测试。

## 环境要求

- Windows 10/11，64 位。
- NVDA **2026.3** 或更高（64 位 CPython 3.13）。
- Microsoft Visual C++ 2015-2022 Redistributable (x64)（ONNX Runtime 需要）。

## 安装

1. 从 [Releases](https://github.com/xiaoshunxing/rapidocr-nvda/releases) 下载最新的
   `.nvda-addon`。
2. 在 NVDA 中打开该文件安装，重启 NVDA。
3. 打开 NVDA 菜单 → 选项 → 设置 → **RapidOCR**，按需配置模型和参数。

## 配置

设置面板包含：

- **服务与集成**：启用服务、允许其它插件调用、启动时预加载。
- **模型库**：模型目录、模型状态摘要、模型管理、重新扫描。
- **模型选择**：检测 / 识别 / 方向分类模型。
- **性能**：DirectML 与设备序号。
- **高级参数**：四个页签；`-1` 表示“官方默认 / 由调用方决定”。
- **诊断信息**：运行时、provider、设备、模型状态与回退原因。

## 内置测试模型

本插件随包内置 tiny 测试模型：PP-OCRv6 检测、识别模型与字典。

更多模型可从以下官方渠道获取：

- RapidOCR 官方 ONNX 模型（ModelScope）：<https://www.modelscope.cn/models/RapidAI/RapidOCR>
- RapidOCR 模型列表：<https://rapidai.github.io/RapidOCRDocs/main/model_list/>
- PaddleOCR 官方模型列表：<https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/model_list.md>

模型归属、转换声明与许可见 [NOTICE.md](NOTICE.md) 与
[src/licenses/bundled-models.md](src/licenses/bundled-models.md)。

## 其它插件调用

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # rapidOcr 未安装或未启用
    ...

# recognize() 首次调用会自动加载引擎；无可用模型时抛 NO_MODEL。
result = service.recognize(image_bytes, timeout=30.0)
for line in result.lines:
    print(line.text, line.score, line.box)
```

`recognize()` 不能在 NVDA 主线程调用；请使用 `recognizeAsync(image, callback)` 或自建
工作线程。完整契约见 [docs/开发文档-中文.md](docs/开发文档-中文.md)（英文
[docs/DevGuide-EN.md](docs/DevGuide-EN.md)）。

## 隐私

- 运行时不联网、无遥测。
- 识别文本不写入 NVDA 日志。
- 模型与模型索引位于 NVDA 配置目录（`%configPath%\rapidOcr`）。
- 可选 SHA-256 校验仅用于完整性检查，不代表模型来源或许可。

## 构建与测试

前置：Python 3.13（x64）、Git、Windows PowerShell 5.1+。

```powershell
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File scripts\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe

python -m pytest tests\unit -q
python scripts\check_a11y.py
python scripts\check_i18n.py
python scripts\check_sanitize.py
python scripts\check_badges.py
python scripts\build_addon.py
python -m pytest tests\test_package.py -q
```

完整模型矩阵（约 930 MB）见 [docs/开发文档-中文.md](docs/开发文档-中文.md)。

## 目录

```text
src/                 插件源（manifest、globalPlugins/rapidOcr、doc、locale、models、licenses）
scripts/             构建、测试、文档、检查脚本
tests/               单元、引擎矩阵、包级测试
docs/                开发文档、发布流程、发布说明
```

## 许可与致谢

- 许可：**GPL-2.0-or-later**，完整协议见 [COPYING.txt](COPYING.txt)。
- 上游：RapidOCR（Apache-2.0）、PaddleOCR（Apache-2.0）；模型权重版权归百度及
  PaddleOCR 权利人，RapidOCR 仅做 ONNX 转换。
- 修改版作者：**xiaoshunxing**（GitHub：[@xiaoshunxing](https://github.com/xiaoshunxing)）。
- 第三方运行时组件与测试模型声明见 [NOTICE.md](NOTICE.md)。

## 免责声明

本插件与 NV Access、RapidAI、百度/飞桨没有隶属关系；按 GPL 协议“不提供担保”分发。

## English summary

rapidocr-nvda runs RapidOCR (PaddleOCR models converted to ONNX) inside NVDA's
bundled Python and exposes a local, offline OCR service to other add-ons. It
does not install a recognition command, result window, or test panel. Models
are read from a local model library; there is no network access at runtime.
The service API is versioned (`apiVersion = 1`). The add-on is licensed under
GPL-2.0-or-later; see [COPYING.txt](COPYING.txt) and [NOTICE.md](NOTICE.md).

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
