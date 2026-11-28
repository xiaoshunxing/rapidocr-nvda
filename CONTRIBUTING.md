# 贡献指南

## 开始之前

- 阅读 [AGENTS.md](AGENTS.md) 与 [开发文档](docs/开发文档-中文.md)。
- 安全问题请按 [SECURITY.md](SECURITY.md) 私密报告，不要开公开 issue。
- 本插件只支持 Windows 64 位、NVDA 2026.3+、Python 3.13。

## 开发环境

```powershell
python -m venv dev\venv
dev\venv\Scripts\python.exe -m pip install -r requirements-dev.txt
powershell -ExecutionPolicy Bypass -File scripts\fetch_libs.ps1 -Python dev\venv\Scripts\python.exe
```

`src\globalPlugins\rapidOcr\lib` 是构建产物，不提交。

## 检查与测试

```powershell
python -m pytest tests\unit -q
python scripts\check_a11y.py
python scripts\check_i18n.py
python scripts\check_sanitize.py
python scripts\check_badges.py
python scripts\build_addon.py
python -m pytest tests\test_package.py -q
```

完整模型矩阵见 [开发文档](docs/开发文档-中文.md)。

## 约定

- **纯服务**：不要加入识别入口、结果窗口或测试用途的界面/脚本。
- **无运行时联网**：不要加入下载器、更新检查或遥测。
- **不记录识别文本**：日志与诊断只包含路径、模型名、耗时与错误码。
- **无障碍**：使用原生 wx 控件、前置 `StaticText` 标签、命名分组、标准按钮区与
  Esc/Enter 行为；运行 `check_a11y.py`。
- **翻译**：英文为源语言；界面字符串用 `_()`，每个使用 `_()` 的模块调用
  `addonHandler.initTranslation()`；更新 `src/locale/zh_CN/LC_MESSAGES/nvda.po`。
- **公开文案**：文末 dsh 徽章；manifest/locale manifest 用纯文本等价行。详见
  [AGENTS.md](AGENTS.md)。
- **测试模型**：不要删除 `src/models/bundled` 的 3 个测试模型；它们用于包级与引擎测试。
- **提交**：一个 PR 一个主题；`git commit -s`（DCO）。

[![](https://img.shields.io/badge/powered_by-dsh-4D6BFE?style=flat-square&logo=deepseek&logoColor=white)](https://github.com/deepseek-ai/deepseek-harness)
