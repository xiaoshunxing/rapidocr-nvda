# Translation

## Source strings

English is the source language. User-visible strings are wrapped in `_()` and
each module that uses `_()` calls `addonHandler.initTranslation()`.

## Chinese catalog

`addon/locale/zh_CN/LC_MESSAGES/nvda.po` is compiled to `nvda.mo` at build time.
Translated manifest fields live in `addon/locale/zh_CN/manifest.ini`.

## Adding or changing strings

1. Add the English string with `_("...")`.
2. Run `python tools/i18n.py extract` to update `addon/locale/rapidOcr.pot`.
3. Add the entry to `nvda.po`; run `python tools/i18n.py check`.
4. Build and test on a Chinese NVDA UI.

## Machine translation

The initial English documentation and the first English source pass were
produced with a local HY-MT model and then reviewed. Machine translation is a
starting point, not a substitute for review. Keep product names, model file
names, API keys, and code examples unchanged.

## Glossary

| Term | Keep as |
|---|---|
| RapidOCR, RapidAI, PaddleOCR, ONNX Runtime, DirectML, NVDA | unchanged |
| `det`, `rec`, `cls` | unchanged |
| model file names (`PP-OCRv6_*`, `*.onnx`, `*.txt`) | unchanged |
| parameter keys (`Global.text_score`, `Det.limit_side_len`, ...) | unchanged |
| `-1` | unchanged |

Corrections to translations are welcome as pull requests. Please keep the
screenshot-free, text-only diffs reviewable.

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
