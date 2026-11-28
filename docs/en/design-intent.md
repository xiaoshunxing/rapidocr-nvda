# Design intent

## 1. Why is there no network connection during runtime?

The input for OCR is often screen content, which may contain sensitive information. Removing the option to “download the model” during runtime brings four direct benefits:


1. **Privacy**: The identification of content, taking screenshots, and the use of models all take place locally on the device; the plugin does not perform any remote monitoring.
2. **Auditable**: Since there are no HTTP client calls in the plugin code, it can be directly allowed through enterprise or intranet networks.
3. **Stability**: It is not affected by issues related to ModelScope/HuggingFace’s accessibility, proxies, or certificates – these are common causes of failures in similar plugins.
4. **Clear responsibilities**: The model is provided and managed by the user/organization, while the plugin is solely responsible for loading and verification.

Therefore, this plugin does not include settings such as “automatic download,” “mirror source,” or “online models”; all models come from the local model library.


## 2. Why is a minimal model included by default?

Included in the package is the **PP-OCRv6 tiny detection tool, tiny recognition software, and a dictionary (approximately 6 MB)**.


- It can be used immediately after installation (verification upon opening the package, offline demonstration available).
- It is a living example of the **directory/naming/dictionary pairing** in the local model library.
- Used as a backup option when the user model is missing or damaged (can be disabled).

It represents the “minimum feasible combination”: A single detection model alone is unable to generate text, so the det+rec combination is chosen. However, the downside is that tiny **does not support Japanese**, and its accuracy is lower than that of small/medium – the UI and documentation clearly state that “this is an example model; it is recommended to use another alternative”.


## 3. Why is verification optional?

- Enabled by default: Official models use SHA256 for verification, which helps detect issues in the supply chain, such as damaged downloads or file replacements.
- Can be disabled: Users’ fine-tuned models and private models do not have official hashes. When disabled, these models will be labeled as “unverified” and this status will be permanently displayed in the UI.
- Custom models can provide a bypass hash: Place `<model>.onnx.sha256` (which contains a hexadecimal summary) in the same directory as the model; it will be used preferentially when verification is enabled.
- `requireVerified` (enabled by default) determines whether unverified models can be used; if it is disabled, unverified models can still be used, but a warning log will be generated each time they are utilized.

## 4. `-1` Parameter Semantics (Advanced Settings)

RapidOCR officially allows users to override a large number of parameters (such as edge length, threshold, number of threads, etc.). If a plugin sets each parameter to its “official default value” before submitting it, it will give the impression that these parameters are fixed and cannot be adjusted according to specific use cases. As a result, third-party plugins will not be able to override these parameters based on their actual needs.


Therefore, the introduction of advanced parameters involves a three-level decision-making process:


| setting value | Write it into the params? | Who makes the decision? |
|---|---|---|
| `-1` (numeric value) / `""` (boolean, enumeration) | No | The default setting for RapidOCR is this; the caller `recognize(params=...)` can override this setting. |
| specific value | Yes | **This plugin setting is locked**, and any attempts by the caller to override it will be ignored (only logged for debugging purposes). |
| It does not appear in `params` and has not been overridden by anyone. | — | Default setting by the official team |

In terms of implementation, this is ensured by the pure functions `build_engine_params()` and `plan_caller_overrides()`. Unit tests cover three priority levels: “locked”, “unlocked”, and “official default”.


## 5. Services represent long-term agreements; identifying the UI is the standard approach for accessing these services.

The long-term value of this plugin lies in the fact that it provides a RapidOCR service that can be reused by other add-ons within the NVDA ecosystem. At the same time, it is also necessary to provide an interface that ordinary users can use directly for text recognition. Therefore, the release format of version 1.0 is as follows:


- The core components (services, engines, model libraries, settings) are decoupled from the recognition UI;
- The standard configuration includes `testui/` and `NVDA+Shift+R`, while also retaining the service API.
- The `service` profile only contains essential components and is intended for integration developers or those who wish to deploy the system without using an interface to build it themselves; it is not released alongside any official updates.

## 6. The decision-making process regarding in-process reasoning

For V1, select “In-process + Single worker thread + 30-second watchdog”:


- This is in line with the goal of “integrating RapidOCR into the NVDA Python environment so that other plugins can directly use it”.
- It is easy to implement and does not incur any IPC overhead;
- The risk is that a native crash (an error occurring within the onnxruntime/OpenCV components) could cause NVDA to fail as well.

In previous implementations (such as xyOCR and Sonata), external processes were used for isolation, but this required the additional distribution of a Python runtime and transformed the “RapidOCR component within the environment” into an RPC-based system. Version V1 accepted the risk of native crashes and explicitly mentioned this in the documentation; if stability issues actually occurred, Version V2 introduced an optional sub-process backend, while the service API remained unchanged.


## 7. Dual backends: CPU and DirectML

- During runtime, the unified choice is **onnxruntime-directml**: It provides both `DmlExecutionProvider` and `CPUExecutionProvider`, so a single installation package can be used to switch between CPU and GPU, eliminating the need for two separate runtime environments.
- By default, the CPU is used. In the “Performance” section of the main settings panel, check the box to enable DirectML; in the advanced settings, select the DXGI adapter for the “DirectML Device ID” parameter (0 = default value). In cases where multiple graphics cards are installed, it is often necessary to manually select the dedicated graphics card.
- **Automatic rollback in case of failure**: When DML is unavailable (due to runtime issues, system version, or driver problems), or when the construction of the DML engine fails, the system automatically reverts to the original configuration using CPU parameters. Diagnostic information is recorded to identify the cause of the failure, ensuring that the identification process is not disrupted.
- **Compatibility shim**: In RapidOCR 3.10, `dml_ep_cfg` is passed to onnxruntime as an OmegaConf object, whereas ORT only accepts regular dictionaries. This results in a silent fallback to using the CPU for processing. The plugin converts this format into a regular dictionary when building the DML engine (only the format is changed; the inference process itself remains unchanged).
- Performance considerations: DML operations may be slower on the tiny model due to additional transmission overhead, but they are significantly faster on small/medium/server models. According to actual tests on a test machine (using a 720×220 composite image), the execution times for DML operations were as follows: on the tiny model, 337→412 ms; on the small model, 821→485 ms; on the medium model, 1865→489 ms; and on the v5 server model, 2213→982 ms.
- Requirements: Only Windows 10 1903+ and DX12-compatible devices are supported; single-threaded execution within the same session is required (since the plugin is designed to operate using a single thread); CUDA is not supported.
- License: `DirectML.dll` is a proprietary component of Microsoft, which is distributed alongside applications in accordance with the Microsoft DirectML license terms (including the license text and relevant notices); the license text is already included in the package.

## 8. Coexistence with existing OCR plugins

- It does not occupy any ports or HTTP services (for versions modified by LION, 127.0.0.1:23353 is used).
- By default, NVDA+R and gestures used by other plugins are not intercepted; for standard builds, an independent `NVDA+Shift+R` is used.
- The service registration key must be unique (`builtins._rapidOcrService`);
- After importing `numpy`/`onnxruntime`, verify whether `__file__` falls under this plugin `lib/`. If it is occupied by another plugin, an alarm should be generated and a notification should be provided (this information can be found in the diagnostic reports).

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
