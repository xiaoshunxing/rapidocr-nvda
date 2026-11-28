# 安全策略

## 支持版本

安全修复只针对最新的 `1.x` 版本。

## 报告漏洞

请使用 GitHub 的 **Private vulnerability reporting**（Security → Report a vulnerability），
不要开公开 issue。

请包含：

- 受影响版本与 NVDA 版本；
- 问题描述与影响；
- 复现步骤或最小模型/图片（如相关）；
- 是否需要恶意模型、恶意插件或本地访问权限。

## 威胁模型

- **模型文件是不可信输入。** ONNX 解析与推理在 ONNX Runtime/OpenCV 原生代码中执行；
  恶意模型可能导致崩溃或漏洞。只导入可信模型；SHA-256 只用于完整性检查。
- **原生崩溃会影响 NVDA。** 1.x 在进程内推理；ONNX Runtime/OpenCV 的原生崩溃可能
  终止 NVDA。这是已知限制。
- **运行时不联网。** 插件不发送图片、文本、模型路径或使用数据；没有遥测。
- **插件间调用。** 服务是进程内 API；其他插件以 NVDA 同等权限运行，服务不做沙箱。
- **捆绑运行时。** `src/globalPlugins/rapidOcr/lib` 由固定版本 wheel 生成；相关漏洞
  也应报告给上游项目。

## 处理方式

我们会确认报告、评估严重性、准备修复与版本，并按需致谢报告者。请给协调披露留出时间。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
