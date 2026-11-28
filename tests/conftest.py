"""Shared test configuration.

The add-on package ``globalPlugins.rapidOcr`` imports NVDA modules in its
``__init__.py``.  Unit tests must not execute that file, so we register a
lightweight namespace package for ``globalPlugins.rapidOcr`` whose ``__path__``
points at the real source directory.  Submodules (model_library, engine,
service, …) can then be imported normally, relative imports included.
"""

from __future__ import annotations

import os
import sys
import types
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ADDON_DIR = PROJECT_ROOT / "addon"
PKG_DIR = ADDON_DIR / "globalPlugins" / "rapidOcr"
LIB_DIR = PKG_DIR / "lib"

# Vendored runtime (numpy/rapidocr/...) is importable from tests as well.
for path in (str(ADDON_DIR), str(LIB_DIR)):
    if path not in sys.path:
        sys.path.append(path)

# Fake parent packages: do not run rapidOcr/__init__.py (it imports NVDA).
_global_plugins = types.ModuleType("globalPlugins")
_global_plugins.__path__ = [str(ADDON_DIR / "globalPlugins")]
sys.modules.setdefault("globalPlugins", _global_plugins)

_rapidocr_pkg = types.ModuleType("globalPlugins.rapidOcr")
_rapidocr_pkg.__path__ = [str(PKG_DIR)]
sys.modules.setdefault("globalPlugins.rapidOcr", _rapidocr_pkg)

os.environ.setdefault("RAPIDOCR_CONFIG_DIR", str(PROJECT_ROOT / "dev" / "test-config"))
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")


@pytest.fixture
def fake_config(monkeypatch):
    """Install a minimal ``config`` module understood by config_spec."""

    class _Conf:
        def __init__(self):
            self.spec: dict = {}
            self.conf: dict = {}

        def __getitem__(self, key):
            return self.conf.setdefault(key, {})

        def __setitem__(self, key, value):
            self.conf[key] = value

        def __contains__(self, key):
            return key in self.conf

    module = types.ModuleType("config")
    module.conf = _Conf()
    monkeypatch.setitem(sys.modules, "config", module)
    return module


@pytest.fixture
def bundled_dir() -> Path:
    return ADDON_DIR / "models" / "bundled"


@pytest.fixture
def catalog():
    from globalPlugins.rapidOcr.catalog import Catalog

    return Catalog()
