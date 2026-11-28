# 更新日志

## 版本 1.0.0

- 首个公开版本：本地离线 OCR 服务，不含识别 UI。
- 服务 API（`apiVersion = 1`）：同步/异步识别、取消、状态、模型列表与事件。
- 本地模型库：42 个官方模型元数据、可选 SHA-256 校验、导入/删除/扫描。
- 随包内置 tiny 测试模型：PP-OCRv6 检测、识别模型与字典。
- CPU / DirectML 双后端，DirectML 失败自动回退 CPU。
- 设置面板、模型管理、高级参数与诊断信息。
- 英文源码 + 简体中文翻译；中英文档与公开测试。

## 版本 0.6.1

- 精简模型库摘要，完整模型列表移入模型管理对话框。
- 缩短标签，说明改为 tooltip，保留可访问名称。

## 版本 0.6.0

- 新增 DirectML 推理、失败回退 CPU 与设备序号。
- 诊断信息显示运行时、provider、所选设备与回退原因。

## 版本 0.5.0

- 使用命名 `wx.StaticBoxSizer` 分组，NVDA 播报分组名。
- 新增无障碍静态检查与人工验证清单。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
