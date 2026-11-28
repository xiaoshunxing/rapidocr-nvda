# NOTICE / 第三方归属与修改声明

本插件以 **GPL-2.0-or-later** 发布，完整协议见 [COPYING.txt](COPYING.txt)。

本插件是独立的 NVDA 插件，与 NV Access、RapidAI、百度/飞桨没有隶属关系。

## 运行时组件

| 组件 | 版本 | 许可 | 许可文件（安装包内 `licenses/`；仓库内 `src/licenses/`） |
|---|---|---|---|
| RapidOCR（`rapidocr`） | 3.10.0 | Apache-2.0 | `licenses/rapidocr-LICENSE.txt` |
| ONNX Runtime（DirectML 构建） | 1.24.4 | MIT | `licenses/onnxruntime-LICENSE.txt` + `licenses/onnxruntime-ThirdPartyNotices.txt` |
| Microsoft DirectML | 随 ORT | Microsoft DirectML 许可 | `licenses/directml-LICENSE-Microsoft.txt` |
| NumPy | 2.5.4 | BSD-3-Clause | `licenses/numpy-LICENSE.txt` |
| OpenCV（headless） | 4.13.0.92 | Apache-2.0 | `licenses/opencv-LICENSE.txt` + `licenses/opencv-3RD-PARTY.txt` |
| Pillow | 13.0.0 | HPND | `licenses/pillow-LICENSE.txt` |
| Shapely / GEOS | 2.2.0 | BSD-3-Clause / LGPL-2.1 | `licenses/shapely-LICENSE.txt` + `licenses/shapely-LICENSE_GEOS.txt` |
| pyclipper | 1.4.0 | MIT | `licenses/pyclipper-LICENSE.txt` |
| python-bidi | 0.6.12 | LGPL-3.0-or-later | `licenses/python-bidi-COPYING-LGPL3.txt` + `-GPL3.txt` |
| PyYAML | 6.0.3 | MIT | `licenses/PyYAML-LICENSE.txt` |
| OmegaConf | 2.4.0 | BSD-3-Clause | `licenses/omegaconf-LICENSE.txt` |
| tqdm | 4.70.1 | MPL-2.0 AND MIT | `licenses/tqdm-LICENCE.txt` |
| colorlog | 6.12.0 | MIT | `licenses/colorlog-LICENSE.txt` |
| six | 1.17.0 | MIT | `licenses/six-LICENSE.txt` |

分发包捆绑 Apache-2.0 与 LGPL-3.0-or-later 组件；为兼容起见，包含这些组件的二进制包整体按
GPL-3.0-or-later 条款传递。源码仍以 GPL-2.0-or-later 提供。

## 内置测试模型

本插件随包内置 tiny 测试模型（PP-OCRv6 检测、识别模型与字典），用于测试。

- 文件、大小、SHA-256 与来源见 [licenses/bundled-models.md](licenses/bundled-models.md)。
- 模型权重来自 PaddleOCR 官方模型，经 RapidOCR 转换为 ONNX；上游版权归百度及
  PaddleOCR 权利人，按 Apache-2.0 分发；RapidOCR 仅做格式转换，不转移所有权。
- RapidOCR 的模型许可原文见 `licenses/rapidocr-MODEL_LICENSES.md`（仓库内为 `src/licenses/rapidocr-MODEL_LICENSES.md`）。
- 不暗示百度、飞桨、PaddleOCR、RapidAI 的背书或官方关联。

更多模型可从以下官方渠道获取：

- RapidOCR 官方 ONNX 模型（ModelScope）：<https://www.modelscope.cn/models/RapidAI/RapidOCR>
- RapidOCR 模型列表：<https://rapidai.github.io/RapidOCRDocs/main/model_list/>
- PaddleOCR 官方模型列表：<https://github.com/PaddlePaddle/PaddleOCR/blob/main/docs/version3.x/model_list.md>

用户自行导入的模型不属于本插件的分发内容，其许可与合规由用户负责；SHA-256 校验仅用于
完整性检查，不构成来源担保。

## 源码提供

- 本仓库：<https://github.com/xiaoshunxing/rapidocr-nvda>
- Release 源码压缩包与安装包同一版本。

再分发时请附带 `COPYING.txt` 与本声明，并保留上游作者与修改者署名。

## 免责声明

本插件按 GPL 协议“不提供担保”分发；与 NV Access、RapidAI、百度/飞桨没有隶属关系。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
