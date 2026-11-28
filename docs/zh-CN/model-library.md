# 本地模型库规范

## 1. 位置

- 默认：`%configPath%\rapidOcr\models`（`%configPath%` 通常是 `%APPDATA%\nvda`，便携版/`-c` 启动时随之变化）；
- 可在 设置 → RapidOCR → 「模型目录」改成任意本地目录（企业离线分发常用共享盘/固定目录）；
- 插件只在 `configPath` 下写文件，绝不写 NVDA 安装目录。

## 2. 目录与命名

```
<模型库>/
├── det/PP-OCRv6_det_small.onnx
├── rec/PP-OCRv6_rec_small.onnx
│       ppocrv6_dict.txt            # 识别字典，与模型同目录
└── cls/ch_ppocr_mobile_v2.0_cls_mobile.onnx
```

- 允许任意子目录层级（递归扫描 `*.onnx`）。
- 文件名与官方模型一致时，插件自动识别任务/版本/语种/规格，并对 SHA256（`catalog.json` 内置 42 个官方模型）。
- 文件名不匹配时作为「自定义模型」：
  - 导入对话框里手动选择任务（检测/识别/方向分类）；
  - 识别模型必须提供字典（`.txt`）；
  - 可选旁路哈希文件 `<model>.onnx.sha256`（十六进制摘要），开启校验时使用。

## 3. 字典（rec 专用）

识别模型需要字符字典，解析顺序：

1. `catalog.json` 中该模型登记的字典文件名（与模型同目录）；
2. `<model>.txt`（与模型同名前缀）；
3. 同目录 `dict.txt`；
4. 同目录恰好一个 `.txt`（唯一时才采用）。

都不满足 → 模型标记「不可用（识别模型缺少字典文件）」。

## 4. 校验（可选）

| 设置 | 行为 |
|---|---|
| `verifyModels=False` | 不计算/不比对哈希（缓存中已有的哈希仍会复用），状态「未校验」 |
| `verifyModels=True` + 官方模型 | 与 `catalog.json` 的 SHA256 比对，不一致 → 「校验失败」且不可用 |
| `verifyModels=True` + 自定义模型 | 有旁路 `.sha256` 则比对；没有 → 「未校验」 |
| `requireVerified=True`（默认） | 只有「已校验」模型可用 |
| `requireVerified=False` | 允许使用「未校验」模型（日志 warning） |

`verifyModels=False` 时，官方模型若已有缓存哈希且不匹配，仍会被判失败（缓存来自之前开启校验的扫描，或本次扫描 `force_hash`）。

## 5. 导入

「模型管理… → 导入模型…」：

1. 选择 `.onnx`；识别模型请同时选择字典 `.txt`（可一次多选）；
2. 复制到库内 `det/`、`rec/`、`cls/`（**复制**，原文件不动）；
3. 计算 SHA256（若开启校验）；
4. 与已有模型比较哈希去重；同名文件自动加 `(2)` 后缀；
5. 写入索引 `configPath\rapidOcr\library.json`（可删，会重建）。

导入失败不会留下半成品（临时目录 + 原子移动）。

## 6. 删除 / 清理

- 内置示例模型只读、不可删除；
- 本地模型可删除（同时删除配对字典）；
- 「模型管理」对话框显示总占用；删除只影响库内文件。

## 7. 内置示例模型

`addon/models/bundled/`：`PP-OCRv6_det_tiny.onnx`、`PP-OCRv6_rec_tiny.onnx`、`ppocrv6_tiny_dict.txt`（约 6 MB）。
它是「最小可用组合」，默认优先级：用户显式选择 > 内置示例 > 库内第一个可用模型。
tiny 不支持日文；需要日文/更高精度请导入 v6 small/medium 等模型。

## 8. 官方模型清单（42 个）

`addon/globalPlugins/rapidOcr/catalog.json` 由 `tools/gen_catalog.py` 从 RapidOCR 3.10.0 的 `default_models.yaml` 生成，
包含 model_key、任务、版本、语种、规格、对应 PaddleOCR 模型名、体积、SHA256、字典文件名。
它只用于**识别与校验**，不包含下载逻辑。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
