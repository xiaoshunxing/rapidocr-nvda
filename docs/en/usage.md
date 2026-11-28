# Instructions for use

## 1. Installation

Download and install `rapidOcr-1.0.0.nvda-addon` (standard build: recognition UI + service API). After installation, restart NVDA. Upon initial startup, the plugin will scan the local model library as well as the built-in example models.


> `service` This component is designed to contain only services, engines, model libraries, and settings, and is intended for integrators to use in building their own solutions; it is not released alongside the main product.


## 2. End-users

### 2.1 Using the built-in model directly

Position the screen reading cursor over the target content (window, image, scanned document), then press **NVDA+Shift+R**. Once the result window appears, you can use the arrow keys to navigate, press Enter to activate the mouse cursor, or press Esc to close the window.


### 2.2 Importing better models

Settings → RapidOCR:


1. Click "Model Management..." → "Import Model...";
2. Select the local `.onnx` file; **To identify the model (rec), you must also select the dictionary `.txt`** (multiple selections are allowed at once).
3. The verification switch continues to use the setting "Verify Model SHA256"; the official model will be compared with the built-in hash table.
4. After the import is successful, return to the main panel and select it from the options "Detection Model / Recognition Model / Directional Classification Model".
5. Confirm to save.

You can also simply place the model in the model library directory (“Open Model Directory”) and then click “Rescan”. For directory specifications, see model-library.md.


### 2.3 Model Selection

- **Detection Model**: Used to locate lines of text. “tiny” is the fastest; “small” provides a balanced performance; “medium/server” offers higher accuracy but requires more processing resources.
- **Recognition Model**: Converts lines of text into readable text. The language to be used is determined by the model; the v6 small/medium version supports 50 different languages, while the v6 tiny version does not include Japanese.
- **Direction Classification Model**: Determines whether a line of text is inverted (0°/180°); turning this option off can save one round of inference; the “Automatic” setting uses the first available model.
- **Automatic Selection**: When no manual selection is made, the built-in example model will be used first, and if it is not available, the first available model in the model library will be used instead.

### 2.4 Advanced Parameters

“Advanced Parameters…” are organized into four categories: **Image and Global Processing / Text Detection / Directional Classification and Recognition / Engines and Threads**.  
To the left of each parameter, the “Chinese name (official parameter name)” is displayed; hovering over the parameter will reveal its description and the default value set by the manufacturer.  
All input controls have been designed in accordance with NVDA accessibility guidelines (including front-end labels, native controls, and default focus settings on Esc/Enter keys).  
For a detailed list of these guidelines and validation requirements, please refer to [Accessibility guidelines](accessibility.md).


By default, all values are set to **-1**, which indicates that “the default value set by the official specifications / is determined by the plugin calling this function”.


- Leave it at -1: Do not write any parameters; RapidOCR will use its default values instead.
- Enter a specific value: This parameter will be locked, and the settings defined by this plugin will take precedence.
- “Follow the official guidelines” is used for boolean/enumerated items and is equivalent to -1.

### 2.5 Performance: CPU / DirectML

- Settings → RapidOCR → **Performance**: Check the option „Use DirectML (GPU) for acceleration“ to prioritize the use of the GPU; if this option is not selected or DirectML is not available, the CPU will be used instead.
- The status line displays the runtime version and whether DirectML is available. When DirectML is not available, the checkbox becomes grayed out, and a reason is provided (e.g., system version issues or missing runtime components).
- On systems with multiple graphics cards, you can select the appropriate adapter under "Advanced Options… → Engines and Threads → DirectML Device ID": `-1` stands for "Automatic" (0), while `0` usually refers to the primary display GPU; the value for a dedicated graphics card may not be 0. You can verify the device ID on the "Performance" tab of the Task Manager.
- Actual measurements (test machine: AMD RX 9060 XT; test image size: 720×220; model used: medium): For the CPU-based method, the execution time was approximately 1865 ms, resulting in a DML time of around 489 ms; for the v5 server-based method, the times were approximately 2213 ms and 982 ms, respectively. **Interestingly, the DML performance of the tiny model was actually slightly slower**. It is recommended to use the CPU-based method for the tiny model, and the DML-based method for the small/medium/server models.
- After the switch is made, it is necessary to re-identify the settings for them to take effect; if the re-identification fails, the reason for the failure will be recorded in the diagnostic information.

## 3. Developers of other add-ons

### 3.1 Service Discovery

```python
import builtins

factory = getattr(builtins, "_rapidOcrService", None)
service = factory() if factory else None
if service is None or service.apiVersion < 1:
    # RapidOCR 插件未安装/未启用：给出友好提示
    ...
```

Equivalently: `import rapid_ocr_service; rapid_ocr_service.getService()`.


### 3.2 Synchronous calls (must be performed in a background thread)

```python
# recognize() loads the engine on first use.
result = service.recognize(image_bytes, timeout=30.0)
for line in result.lines:
    print(line.text, line.score, line.box)
```

`recognize()` Calling it in the main thread of NVDA will immediately trigger an `RapidOcrError(INTERNAL)` error (to prevent the interface from freezing). Please call it within a custom thread.


### 3.3 Asynchronous Calling (Recommended)

```python
def on_done(payload):
    if isinstance(payload, Exception):
        ...
    else:
        ui.message(payload.text.splitlines()[0] if payload.text else "无文字")

token = service.recognizeAsync(image_path, on_done)
# 需要时：service.cancel(token)
```

The callback is executed in NVDA’s main thread queue.


### 3.4 Overriding caller parameters

`recognize(image, params={...})` This setting only takes effect for the key with the option “Advanced settings: Maintain -1/Follow the official settings”.


```python
service.recognize(img, params={"Global.text_score": 0.7, "Det.limit_side_len": 1200})
```

Keys that are set to locked will be ignored (`getStatus()["engine"]["ignoredCallerParams"]` can be used for diagnosis).


### 3.5 Error Codes

`RapidOcrError.code`：`NOT_READY`、`NO_MODEL`、`MODEL_INVALID`、`VERIFY_FAILED`、`BUSY`、`TIMEOUT`、`CANCELLED`、`INTERNAL`。

### 3.6 Status and Model List

- `service.getStatus()`: enabled/ready/engine/model list/model root directory;
- `service.listModels()`: Tasks, sources, volumes, verification status, and availability of each model;
- `service.rescanModels()`: Rescan the model library;
- `service.subscribe("modelsChanged", cb)` / `subscribe("serviceGone", cb)`。

## 4. Create a profile

| | standard (release) | Service (only for integrators) |
|---|---|---|
| Core Services/Engines/Model Libraries/Settings Panel | ✅ | ✅ |
| `NVDA+Shift+R` Recognition, result window, clipboard/browsable messages | ✅ | ❌ |
| “RapidOCR (Testing)” settings panel | ✅ | ❌ |
| Self-test entry (`RAPIDOCR_NVDA_SELFTEST=1`) | ✅ | ❌ |

## 5. Developers: Building and testing

Refer to “Build/Testing” under the root directory `README.md` of the repository; Test script:


- `tools/run_tests.ps1 -Unit`: Unit testing (model library/parameter priorities/service/configuration);
- `tools/run_tests.ps1 -Engine`: 42 model matrices (require dev/models);
- `tools/run_tests.ps1 -A11y` / `-I18n` / `-Sanitize` / `-Badges`: Static checking;
- `tools/run_nvda_selftest.ps1`: Isolation configuration is used to start NVDA and perform concurrent self-tests.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
