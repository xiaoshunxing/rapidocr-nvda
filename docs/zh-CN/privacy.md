# 隐私

rapidocr-nvda 设计为无需网络即可工作。

- **运行时不联网**：插件运行路径不导入 HTTP 客户端，不下载模型、不检查更新、
  不上报遥测。
- **无遥测**：没有统计、崩溃上报或使用数据收集。
- **识别文本不写日志**：日志只包含模型名、路径、耗时与错误码，不包含 OCR 结果；
  诊断信息同样不含识别文本。
- **截图留在本机**：识别从 NVDA 导航对象或你提供的文件读取图像，字节不会发送到任何地方。
- **数据位置**：模型与模型索引位于 NVDA 配置目录（`%configPath%\rapidOcr`）；
  不写 NVDA 安装目录。
- **模型是用户数据**：导入模型的来源与许可由用户负责；可选 SHA-256 只是完整性校验，
  不代表来源担保。

在 bug 报告中分享 NVDA 日志前请先检查；NVDA 自身可能记录其它应用内容。rapidOcr
相关日志不含识别文本。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
