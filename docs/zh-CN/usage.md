# 使用方法

## 1. 安装

下载并安装 `rapidOcr-1.0.0.nvda-addon`（标准版：识别界面 + 服务 API）。安装后重启 NVDA。首次启动时插件会扫描本地模型库与内置示例模型。

> `service` 构建只包含服务/引擎/模型库/设置，供集成方自行构建，不随 Release 发布。

## 2. 终端用户

### 2.1 直接用（内置模型）

把读屏光标定位到目标内容（窗口、图片、扫描件），按 **NVDA+Shift+R**，结果窗口出现后可用方向键导航、Enter 激活鼠标位置、Esc 关闭。

### 2.2 导入更好的模型

设置 → RapidOCR：

1. 点「模型管理…」→「导入模型…」；
2. 选择本地 `.onnx` 文件；**识别模型（rec）需要同时选择字典 `.txt`**（可一次多选）；
3. 校验开关沿用设置里的「校验模型 SHA256」；官方模型会与内置哈希表比对；
4. 导入成功后回到主面板，在「检测模型 / 识别模型 / 方向分类模型」里选中；
5. 确定保存。

也可以把模型直接放进模型库目录（「打开模型目录」）后点「重新扫描」。目录规范见 model-library.md。

### 2.3 模型选择

- **检测模型**：定位文字行。tiny 最快；small 均衡；medium/server 精度高、体积大。
- **识别模型**：把文字行转成文本。语言由模型决定；v6 small/medium 覆盖 50 语种，v6 tiny 不含日文。
- **方向分类模型**：判断文字行是否倒置（0°/180°）；「关闭」可省一次推理；「自动」使用第一个可用模型。
- **自动选择**：没有手动选择时优先用内置示例模型，其次用模型库中第一个可用模型。

### 2.4 高级参数

「高级参数…」按四页组织：**图像与全局 / 文本检测 / 方向分类与识别 / 引擎与线程**。
每个参数左侧显示「中文名称（官方参数名）」，鼠标悬停可看说明与官方默认值。
所有输入控件都按 NVDA 无障碍规范创建（前置标签、原生控件、Esc/Enter/初始焦点），
规范与验证清单见 [无障碍规范](accessibility.md)。

所有数值默认 **-1**，含义是「官方默认 / 由调用方插件决定」：

- 保留 -1：不写入参数，RapidOCR 用自己的默认值；
- 填具体值：锁定该参数，本插件设置优先；
- 「跟随官方」用于布尔/枚举项，等价于 -1；

### 2.5 性能：CPU / DirectML

- 设置 → RapidOCR → **性能**：勾选「使用 DirectML（GPU）加速」即优先使用 GPU；不勾选或 DML 不可用时走 CPU。
- 状态行会显示运行时版本、DirectML 是否可用；不可用时复选框置灰并说明原因（系统版本、运行时缺失等）。
- 双显卡机器可在「高级参数… → 引擎与线程 → DirectML 设备序号」选择适配器：`-1`=自动（0），`0` 通常是主显示 GPU，独显可能不是 0；可在任务管理器"性能"页确认序号。
- 实测（测试机 AMD RX 9060 XT，720×220 混合图，medium 模型）：CPU ≈1865 ms → DML ≈489 ms；v5 server ≈2213→982 ms；**tiny 模型 DML 反而略慢**，建议 tiny 用 CPU、small/medium/server 用 DML。
- 切换后需要重新识别生效；失败会在诊断信息中记录回退原因。

## 3. 其它 add-on 开发者

### 3.1 服务发现

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # RapidOCR 插件未安装/未启用：给出友好提示
    ...
```

等价地：`import rapid_ocr_service; rapid_ocr_service.getService()`。

### 3.2 同步调用（必须在后台线程）

```python
if service.isReady():
    result = service.recognize(image_bytes, timeout=30.0)
    for line in result.lines:
        print(line.text, line.score, line.box)
```

`recognize()` 在 NVDA 主线程调用会立即抛 `RapidOcrError(INTERNAL)`（防止卡界面），请在自建线程里调用。

### 3.3 异步调用（推荐）

```python
def on_done(payload):
    if isinstance(payload, Exception):
        ...
    else:
        ui.message(payload.text.splitlines()[0] if payload.text else "无文字")

token = service.recognizeAsync(image_path, on_done)
# 需要时：service.cancel(token)
```

回调在 NVDA 主线程队列中执行。

### 3.4 调用方参数覆盖

`recognize(image, params={...})` 只对「高级设置保持 -1/跟随官方」的键生效：

```python
service.recognize(img, params={"Global.text_score": 0.7, "Det.limit_side_len": 1200})
```

被设置锁定的键会被忽略（`getStatus()["engine"]["ignoredCallerParams"]` 可诊断）。

### 3.5 错误码

`RapidOcrError.code`：`NOT_READY`、`NO_MODEL`、`MODEL_INVALID`、`VERIFY_FAILED`、`BUSY`、`TIMEOUT`、`CANCELLED`、`INTERNAL`。

### 3.6 状态与模型列表

- `service.getStatus()`：enabled/ready/engine/模型列表/模型根目录；
- `service.listModels()`：每个模型的任务、来源、体积、校验状态、是否可用；
- `service.rescanModels()`：重新扫描模型库；
- `service.subscribe("modelsChanged", cb)` / `subscribe("serviceGone", cb)`。

## 4. 构建 profile

| | standard（发布） | service（仅集成方） |
|---|---|---|
| 核心服务/引擎/模型库/设置面板 | ✅ | ✅ |
| `NVDA+Shift+R` 识别、结果窗口、剪贴板/可浏览消息 | ✅ | ❌ |
| 「RapidOCR（测试）」设置面板 | ✅ | ❌ |
| 自测入口（`RAPIDOCR_NVDA_SELFTEST=1`） | ✅ | ❌ |

## 5. 开发者：构建与测试

见仓库根 `README.md` 的「构建 / 测试」；测试脚本：

- `tools/run_tests.ps1 -Unit`：单元测试（模型库/参数优先级/服务/配置）；
- `tools/run_tests.ps1 -Engine`：42 个模型矩阵（需要 dev/models）；
- `tools/run_tests.ps1 -A11y` / `-I18n` / `-Sanitize` / `-Badges`：静态检查；
- `tools/run_nvda_selftest.ps1`：隔离配置启动 NVDA 并跑自测。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
