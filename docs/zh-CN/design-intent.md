# 设计意图

## 1. 为什么运行时零联网

OCR 的输入往往是屏幕内容（可能包含隐私信息）。把「模型下载」从运行时移除，带来四个直接收益：

1. **隐私**：识别内容、截图、模型使用情况都不离开本机；插件没有遥测。
2. **可审计**：插件代码里没有 HTTP 客户端调用，企业/内网可以直接放行。
3. **稳定**：不受 ModelScope/HuggingFace 可达性、代理、证书影响（这是同类插件常见的故障源）。
4. **责任清晰**：模型由用户/组织提供与管理，插件只负责加载与校验。

因此本插件没有「自动下载」「镜像源」「在线模型」等设置；模型全部来自本地模型库。

## 2. 为什么内置一个最小模型

随包带 **PP-OCRv6 tiny 检测 + tiny 识别 + 字典（约 6 MB）**：

- 装完即可用（开箱验证、离线演示）；
- 是本地模型库**目录/命名/字典配对**的活范例；
- 用户模型缺失/损坏时作为兜底（可关闭）。

它是「最小可用组合」：单独一个检测模型无法输出文字，所以选 det+rec 两件套。代价是 tiny **不支持日文**、精度低于 small/medium——UI 与文档如实标注「示例模型，建议替换」。

## 3. 为什么校验是可选的

- 默认开启：官方模型有 SHA256 可对照，能发现下载损坏、文件替换等供应链问题。
- 可关闭：用户的微调模型、私有模型没有官方哈希；关闭后模型按「未校验」使用，状态在 UI 常驻显示。
- 自定义模型可提供旁路哈希：模型同目录放 `<model>.onnx.sha256`（内容为十六进制摘要），开启校验时优先使用。
- `requireVerified`（默认开）决定「未校验模型能否被选用」；关掉它则允许使用未校验模型，但每次使用记 warning 日志。

## 4. `-1` 参数语义（高级设置）

RapidOCR 官方允许用户覆盖大量参数（边长、阈值、线程数……）。如果插件把每个参数都填成「官方默认值」再传进去，会让参数看起来被设置锁定，第三方插件无法按场景覆盖。

因此高级参数引入三级决策：

| 设置值 | 写入 params？ | 谁决定 |
|---|---|---|
| `-1`（数值）/ `""`（布尔、枚举） | 否 | RapidOCR 官方默认；调用方 `recognize(params=...)` 可覆盖 |
| 具体值 | 是 | **本插件设置锁定**，调用方覆盖被忽略（debug 日志记录） |
| 未出现在 `params` 且无人覆盖 | — | 官方默认 |

实现上由纯函数 `build_engine_params()` + `plan_caller_overrides()` 保证，单元测试覆盖「锁定 / 未锁定 / 官方默认」三种优先级。

## 5. 服务是长期契约，识别 UI 是标准入口

插件的长期价值是「NVDA 环境里有一个可被其它 add-on 复用的 RapidOCR 服务」，同时也需要一个普通用户可直接使用的识别入口。因此 1.0 的发布形态是：

- 核心（服务/引擎/模型库/设置）与识别 UI 解耦；
- 标准构建包含 `testui/` 与 `NVDA+Shift+R`，同时保留服务 API；
- `service` profile 只包含核心，供集成方/无界面部署自行构建，不随 Release 发布。

## 6. 进程内推理的取舍

V1 选择「进程内 + 单工作线程 + 30 秒看门狗」：

- 与「把 RapidOCR 放进 NVDA Python 环境、让其它插件直接调用」的目标一致；
- 实现简单、没有 IPC 开销；
- 风险是 native crash（onnxruntime/OpenCV 段错误）会带崩 NVDA。

先例里（xyOCR、Sonata）用外部进程隔离，但那需要额外分发一个 Python 运行时，并让「环境里的 RapidOCR」变成 RPC 调用。V1 接受 native crash 风险并在文档声明；若实际遇到稳定性问题，V2 再引入可选的子进程后端，服务 API 保持不变。

## 7. CPU 与 DirectML 双后端

- 运行时统一为 **onnxruntime-directml**：它同时提供 `DmlExecutionProvider` 与 `CPUExecutionProvider`，因此一个安装包即可在 CPU / GPU 之间切换，不需要两套运行时。
- 默认走 CPU；主设置面板「性能」里的复选框请求 DirectML，高级参数「DirectML 设备序号」选择 DXGI 适配器（0=默认，双显卡常需手动选独显）。
- **失败自动回退**：DML 不可用（运行时/系统版本/驱动）或 DML 引擎构建失败时，自动用 CPU 参数重建，诊断信息记录回退原因，不阻断识别。
- **兼容性 shim**：RapidOCR 3.10 把 `dml_ep_cfg` 以 OmegaConf 对象传给 onnxruntime，而 ORT 只接受普通 dict，会导致静默回退 CPU；插件在构建 DML 引擎时把该选项转成 dict（只改选项传递，不改推理路径）。
- 性能取舍：DML 对 tiny 模型可能更慢（传输开销），对 small/medium/server 明显更快；测试机实测（720×220 混合图）CPU→DML：tiny 337→412 ms、small 821→485 ms、medium 1865→489 ms、v5 server 2213→982 ms。
- 边界：仅 Windows 10 1903+ / DX12 设备；同一 session 单线程 Run（插件本就是单工作线程）；不支持 CUDA。
- 许可：`DirectML.dll` 是微软专有组件，按 Microsoft DirectML 许可随应用分发（保留许可与 Notices）；已随包附带许可文本。

## 8. 与既有 OCR 插件共存

- 不占用任何端口/HTTP 服务（LION-modified 等用 127.0.0.1:23353）；
- 默认不劫持 NVDA+R、不抢其它插件手势；标准构建用独立的 `NVDA+Shift+R`；
- 服务注册键唯一（`builtins._rapidOcrService`）；
- 导入 `numpy`/`onnxruntime` 后校验 `__file__` 是否落在本插件 `lib/` 下，被其它插件占位时告警并提示（诊断信息里可见）。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
