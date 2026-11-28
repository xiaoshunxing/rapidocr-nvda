# 内置测试模型

本目录为随包内置的 tiny 测试模型，用于服务验证。

| 文件 | 作用 |
|---|---|
| `PP-OCRv6_det_tiny.onnx` | 文本检测（tiny） |
| `PP-OCRv6_rec_tiny.onnx` | 文本识别（tiny） |
| `ppocrv6_tiny_dict.txt` | 识别字典（与 rec 模型配套） |

更多模型可从以下官方渠道获取：

- RapidOCR 官方 ONNX 模型（ModelScope）：<https://www.modelscope.cn/models/RapidAI/RapidOCR>
- RapidOCR 模型列表：<https://rapidai.github.io/RapidOCRDocs/main/model_list/>
- PaddleOCR 官方模型列表：<https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/model_list.md>

模型归属、转换声明与许可见 `licenses/bundled-models.md` 与 `NOTICE.md`。本目录只读，插件不会修改它。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
