# Troubleshooting

## Quick location

- **NVDA Log**: `%TEMP%\nvda.log` ( `<config>\nvda.log` when in isolation test mode). Search for `rapidOcr`.
- **Diagnostic Information**: Go to Settings → RapidOCR → “Diagnostic Information…”, where you can find information such as the Python/library version, the path to the model library, the status of the engine, the status of model verification, and any overrides to advanced parameters (excluding the recognized text).
- **Unit Testing**: `powershell -ExecutionPolicy Bypass -File tools\run_tests.ps1 -Unit`
- **Actual Device Testing**: First, exit the currently running NVDA, and then proceed with `tools\run_nvda_selftest.ps1` (using the isolated configuration directory, and avoiding any interaction with `%APPDATA%\nvda`).

## Frequently Asked Questions

### A message indicating that MSVCP140_1.dll or onnxruntime is missing is displayed during startup, and loading fails.

Onnxruntime requires the Microsoft Visual C++ runtime libraries, which are not included in NVDA. Install **Microsoft Visual C++ 2015-2022 Redistributable (x64)** and then restart NVDA. Pre-check issues will be displayed in the diagnostic information.


### No available models are available in the settings; the recognition process reports “NO_MODEL”.

- Ensure that the `lib/` plugin is complete (do not manually extract the installation package and then delete its files);
- Ensure that the directory specified by “Model Directory” actually exists and contains the file `.onnx`;
- If the model was downloaded, check whether only `.onnx` was copied, and whether the `.txt` dictionary used for model recognition was omitted.
- In “Model Management”, click “Rescan”; reinstall the plugin if the built-in sample model is damaged.

### The model displays "Verification failed".

The file does not match the official SHA256 value; this may be due to a damaged download, subsequent modifications, or an incorrect file name.  
Re-obtain the official model; or disable the “Verify Model SHA256” option and also turn off “Use Only Verified Models” (this is not recommended unless you are using it for your own fine-tuning model).


### The recognition result consists of garbled characters or obvious spelling errors.

Usually, the issue arises when the recognition model does not match the dictionary used. Please ensure that `.txt` is used in conjunction with the rec model (official models use the dictionary name registered with `catalog.json`); do not mix dictionaries from different languages.  
Additionally, for RTL languages such as Arabic, `python-bidi` is required (this plugin already includes it by default). If `python-bidi` is missing, the engine will generate an error message indicating `RTL recognition requires the optional dependency 'python-bidi'`.


### The initial recognition process is very slow / NVDA takes longer to start up.

The model is loaded lazily (only when it is recognized for the first time). To achieve faster initial recognition, you can enable “Pre-load the model at startup,” but this will result in the model occupying permanent memory.  
If you only need the service functionality, you can keep “Enable RapidOCR service” enabled while turning off pre-loading.


### DirectML is not available; even if this option is selected, the computation will still be performed by the CPU.

- Reasons why the checkboxes in “Performance” are disabled or why status messages are displayed: Common causes include Windows versions prior to 1903, failure to use the DirectML runtime (this plugin includes onnxruntime-directml 1.24.4), or the graphics card not supporting DX12.
- Dual GPUs: By default, device 0 is usually the primary display or integrated graphics card. To change this setting, go to “Advanced Options → DirectML Device Order” and adjust the values to 0/1. After saving the changes, re-perform the identification process. You can check which GPU is assigned the value 0/1 on the “Performance” tab of the Task Manager.
- Driver issues can cause the DML engine to fail during initialization. The plugin will automatically reduce the CPU usage, and the reason for the problem can be found in the `fallback=` line of the diagnostic information `设备:`. Try again after updating the graphics card driver.
- Recommendation: Use the CPU for the tiny model; use DirectML for the small/medium/server models.

### Conflicts with other plugins (numpy / onnxruntime)

This plugin places its dependencies in the `globalPlugins/rapidOcr/lib` and `sys.path.append` directories. If another plugin loads a different version of `numpy`/`onnxruntime` first, Python will reuse the modules that were loaded earlier.  
The actual paths of `numpy`/`onnxruntime` can be seen in the diagnostic information. If these paths are not located within the `lib/` directory of this plugin, it means that they are being used by another plugin. In this case, it is recommended to adjust the order in which plugins are loaded or contact the author of the conflicting plugin.


### NVDA+R is still the best option for OCR on Windows.

- `service` The constructed system does not contain any identified entry points.
- `test` By default, NVDA+R is disabled when used in this mode: Go to Settings → RapidOCR (Testing) and check the option “Use RapidOCR to take over NVDA+R”.
- If the hijacking attempt fails, the system will revert to using Windows OCR, and an exception will be logged.

### The `ignoredCallerParams` appears in the log.

The parameters passed in by the caller are set to be locked (specific values are specified for advanced parameters) or are not included in the allowlist. This is the expected behavior; you can change the corresponding settings back to -1 via the “Advanced Parameters” option to follow the official guidelines.


### I want to completely disable it but still keep the plugin.

In the settings, turn off "Enable RapidOCR Service": The inference engine will not be loaded, the service will not be registered, and it will not participate in the startup process (however, the model library will still be scanned to display the current settings).


## Known limitations

- Only NVDA 2026.3+ (64-bit CPython 3.13) is supported; versions 2025.x and earlier use 32-bit CPython 3.11, and there are no corresponding versions of onnxruntime available for these versions.
- Rapidocr only performs tasks related to detection, classification, and recognition; it does not provide functionality for layout analysis, table structure identification, determination of document orientation (0/90/180/270), or determination of the reading order of documents.
- In-process reasoning: Native crashes in onnxruntime/OpenCV can cause NVDA to fail as well (this risk was already identified in version V1).

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
