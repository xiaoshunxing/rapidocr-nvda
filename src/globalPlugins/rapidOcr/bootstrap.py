"""Early bootstrap for the rapidOcr add-on.

This module must be imported before any third-party runtime module
(``numpy``, ``onnxruntime``, ``rapidocr``, ``cv2``) because it:

* appends the vendored ``lib`` directory to ``sys.path``;
* sets memory-friendly environment defaults (OpenBLAS thread count);
* runs cheap runtime/DLL preflight checks and remembers the problems.

It is deliberately tolerant of running outside NVDA so that unit tests can
import it without the screen reader being present.
"""

from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

_PKG_DIR = Path(__file__).resolve().parent
# globalPlugins/rapidOcr -> globalPlugins -> add-on root
_ADDON_ROOT = _PKG_DIR.parent.parent
_LIB_DIR = _PKG_DIR / "lib"

_prepared = False
_problems: list[str] = []


def package_dir() -> Path:
    return _PKG_DIR


def addon_root() -> Path:
    return _ADDON_ROOT


def lib_dir() -> Path:
    return _LIB_DIR


def bundled_models_dir() -> Path:
    return _ADDON_ROOT / "models" / "bundled"


def licenses_dir() -> Path:
    return _ADDON_ROOT / "licenses"


def config_dir() -> Path:
    """Return NVDA's configuration directory (works in tests via env var)."""
    try:
        import globalVars  # type: ignore[import-not-found]

        return Path(globalVars.appArgs.configPath)
    except Exception:
        env = os.environ.get("RAPIDOCR_CONFIG_DIR")
        if env:
            return Path(env)
        appdata = os.environ.get("APPDATA")
        if appdata:
            return Path(appdata) / "nvda"
        return Path.home() / "nvda"


def data_dir() -> Path:
    """Add-on private data directory (models, cache, logs live here)."""
    return config_dir() / "rapidOcr"


def prepare() -> list[str]:
    """Make the vendored runtime importable and run preflight checks.

    Returns the list of problems found (empty when everything looks fine).
    Safe to call more than once.
    """
    global _prepared
    problems: list[str] = []

    if not _LIB_DIR.is_dir():
        problems.append(f"The built-in runtime library directory is missing: {_LIB_DIR}")
    else:
        lib = str(_LIB_DIR)
        if lib not in sys.path:
            # append (not insert) so that NVDA's own modules always win
            sys.path.append(lib)

    # numpy/OpenBLAS otherwise spawns one worker per core, which costs
    # ~0.5 GB of private memory in a 16-core machine.
    os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
    os.environ.setdefault("OMP_NUM_THREADS", os.environ["OPENBLAS_NUM_THREADS"])

    problems.extend(_check_runtime())
    _problems[:] = problems
    _prepared = True
    return problems


def is_prepared() -> bool:
    return _prepared


def preflight_problems() -> list[str]:
    return list(_problems)


def _check_runtime() -> list[str]:
    problems: list[str] = []
    if sys.version_info[:2] != (3, 13):
        problems.append(
            f"NVDA's built-in Python is not supported: {sys.version.split()[0]} (requires Python 3.13)"
        )

    if sys.platform == "win32":
        try:
            ctypes.WinDLL("msvcp140_1.dll")
        except Exception:
            problems.append(
                "The MSVCP140_1.dll file is missing (it is required by onnxruntime). "
                "Install Microsoft Visual C++ 2015-2022 Redistributable (x64)."
            )

    if _LIB_DIR.is_dir():
        for required in ("rapidocr", "onnxruntime", "numpy", "cv2"):
            if not (_LIB_DIR / required).exists():
                problems.append(
                    f"The built-in runtime library is incomplete; the following component is missing:{required}"
                )
    return problems


def _module_info(name: str) -> str:
    try:
        module = __import__(name)
        version = getattr(module, "__version__", "?")
        location = getattr(module, "__file__", "?")
        return f"{name} {version} @ {location}"
    except Exception as exc:  # pragma: no cover - diagnostics only
        return f"{name}: Not available{exc.__class__.__name__}: {exc})"


def describe_runtime() -> list[str]:
    """Human readable runtime description used by diagnostics."""
    lines = [
        f"Python: {sys.version}",
        "Architecture: 64-bit" if sys.maxsize > 2**32 else "Architecture: 32-bit",
        f"Plugin directory:{_ADDON_ROOT}",
        f"Built-in runtime libraries:{_LIB_DIR}",
        f"Configuration directory:{config_dir()}",
    ]
    for name in ("numpy", "onnxruntime", "rapidocr", "cv2", "shapely", "pyclipper"):
        if (_LIB_DIR / name).exists() or name in sys.modules:
            lines.append(_module_info(name))
    if _problems:
        lines.append("Pre-inspection issues:")
        lines.extend(f"  - {p}" for p in _problems)
    return lines
