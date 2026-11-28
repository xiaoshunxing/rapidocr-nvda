# 这个插件可以做什么

rapidocr-nvda 把 RapidOCR（PaddleOCR 模型的 ONNX 实现）运行在 NVDA 内置 Python 中，
向其它 NVDA 插件提供**本地、离线**的 OCR 服务。

本插件是**纯服务**：不提供识别入口或结果窗口。识别能力由其它插件通过服务
API 调用；本插件的设置面板用于管理服务、模型库、模型选择、性能、高级参数与诊断。

# 环境要求

- Windows 10/11，64 位。
- NVDA 2026.3 或更高。
- Microsoft Visual C++ 2015-2022 Redistributable (x64)。

# 安装

1. 下载 `rapidOcr-1.0.0.nvda-addon`。
2. 在 NVDA 中打开该文件安装，重启 NVDA。
3. 打开 NVDA 菜单 → 选项 → 设置 → **RapidOCR**。

# 配置

设置面板包含：

- **服务与集成**：启用服务、允许其它插件调用、启动时预加载。
- **模型库**：模型目录、模型状态摘要、模型管理、重新扫描。
- **模型选择**：检测 / 识别 / 方向分类模型。
- **性能**：DirectML 与设备序号。
- **高级参数**：四个页签；`-1` 表示“官方默认 / 由调用方决定”。
- **诊断信息**：运行时、provider、设备、模型状态与回退原因。

模型库默认位于 `%configPath%\rapidOcr\models`，可改为任意本地目录。

# 内置测试模型与模型获取

本插件随包内置 tiny 测试模型：PP-OCRv6 检测、识别模型与字典，用于测试。

更多模型可从以下官方渠道获取：

- RapidOCR 官方 ONNX 模型（ModelScope）：<https://www.modelscope.cn/models/RapidAI/RapidOCR>
- RapidOCR 模型列表：<https://rapidai.github.io/RapidOCRDocs/main/model_list/>
- PaddleOCR 官方模型列表：<https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/model_list.md>

# 导入模型

1. 设置 → RapidOCR → **模型管理…** → **导入模型…**；
2. 选择本地 `.onnx` 文件；识别模型需要同时选择同目录的字典 `.txt`；
3. 官方模型会与 `catalog.json` 的 SHA-256 比对；自定义模型可用旁路
   `<model>.onnx.sha256`；
4. 回到主面板，在检测 / 识别 / 方向分类模型中选择；
5. 确定保存。

# 给其它插件调用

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
工作线程。完整契约见仓库 `docs/开发文档-中文.md`。

# 隐私

- 运行时不联网、无遥测。
- 识别文本不写入 NVDA 日志。
- 模型与模型索引位于 NVDA 配置目录。
- SHA-256 校验仅用于完整性检查。

# 故障排查

| 现象 | 处理 |
|---|---|
| 没有可用模型 / `NO_MODEL` | 在模型管理中导入检测与识别模型；识别模型需要同目录字典 |
| 模型显示“校验失败” | 文件与官方 SHA-256 不一致；重新获取模型，或关闭校验并使用旁路哈希 |
| 设置里没有本插件 | 确认 NVDA 版本 ≥ 2026.3，插件已启用并重启 |
| DirectML 不可用 | 自动回退 CPU；诊断信息会显示原因 |
| 缺少 `MSVCP140_1.dll` | 安装 Microsoft Visual C++ 2015-2022 Redistributable (x64) |

# 版本与许可

当前版本 1.0.0。许可：GPL-2.0-or-later，见仓库 `COPYING.txt` 与 `NOTICE.md`。

模型归属、转换声明与许可见 `NOTICE.md` 与 `COPYING.txt`。

[![powered by dsh](../dsh-badge.png)](https://github.com/deepseek-ai/deepseek-harness)
