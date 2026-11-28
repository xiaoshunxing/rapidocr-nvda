"""Configuration specification and helpers for the rapidOcr add-on.

All settings live in ``config.conf["rapidOcr"]``.  Numeric tuning values are
stored in the ``advanced`` JSON string and use ``-1`` ("follow official /
let the calling plug-in decide") as their default.  Values are only written
into RapidOCR ``params`` when they are not ``-1``; see ``engine.py``.
"""

from __future__ import annotations

import copy
import json
import re

SECTION = "rapidOcr"
TESTUI_SECTION = "rapidOcrTestUi"

SPEC = {
    # service / lifecycle
    "enabled": "boolean(default=True)",
    "exposeService": "boolean(default=True)",
    "preloadOnStart": "boolean(default=False)",
    "useDml": "boolean(default=False)",
    # model library
    "modelRoot": "string(default='')",
    "verifyModels": "boolean(default=True)",
    "requireVerified": "boolean(default=True)",
    "allowBundledFallback": "boolean(default=True)",
    "detModel": "string(default='')",
    "recModel": "string(default='')",
    "clsModel": "string(default='off')",
    "lang": "string(default='')",
    # advanced parameter overrides (JSON string; see DEFAULT_ADVANCED)
    "advanced": "string(default='{}')",
}

#: Default advanced overrides.  ``-1`` / ``""`` means "do not set this key",
#: i.e. RapidOCR's own default is used, and a calling plug-in may override it.
DEFAULT_ADVANCED: dict = {
    # Global
    "textScore": -1.0,
    "maxSideLen": -1,
    "minSideLen": -1,
    "minHeight": -1,
    "widthHeightRatio": -1.0,
    "preprocess": "",  # "" = follow official, "true"/"false"
    "verticalPadding": "",
    "returnWordBox": "",
    # Det
    "detThresh": -1.0,
    "detBoxThresh": -1.0,
    "detUnclipRatio": -1.0,
    "detLimitSideLen": -1,
    "detMaxCandidates": -1,
    "detLimitType": "",  # "" = follow official, otherwise "min"/"max"
    "detScoreMode": "",  # "" = follow official, otherwise "fast"/"slow"
    "useDilation": "",
    # Cls
    "clsThresh": -1.0,
    "clsBatchNum": -1,
    # Rec
    "recBatchNum": -1,
    # Engine
    "intraOpNumThreads": -1,
    "interOpNumThreads": -1,
    "dmlDeviceId": -1,  # -1 = automatic (device 0); only used when useDml is on
}


def _config_module():
    import config  # type: ignore[import-not-found]

    return config


def register() -> None:
    """Register the add-on config section (idempotent) and ensure defaults exist."""
    ensure_section()


def ensure_section():
    """Return the config section, creating it (with spec defaults) if needed.

    NVDA validates ``config.conf`` against ``config.conf.spec``; a section that
    is only present in the spec may not materialise until the user saves, so we
    create it explicitly on first start.
    """
    config = _config_module()
    if SECTION not in config.conf.spec:
        config.conf.spec[SECTION] = dict(SPEC)
    try:
        section_obj = config.conf[SECTION]
    except Exception:
        config.conf[SECTION] = {}
        section_obj = config.conf[SECTION]
    for key in SPEC:
        try:
            present = key in section_obj
        except Exception:
            present = False
        if not present:
            default = _spec_default(key)
            if default is not None:
                try:
                    section_obj[key] = default
                except Exception:
                    pass
    return section_obj


def section():
    return ensure_section()


def _spec_default(key: str):
    """Derive a default from the configobj spec string (e.g. ``boolean(default=True)``).

    configobj fills sections with defaults on NVDA's side; this helper keeps the
    code robust when a key is missing (e.g. fresh install, unit tests).
    """
    spec = SPEC.get(key, "")
    match = re.search(r"default\s*=\s*('([^']*)'|\"([^\"]*)\"|([^,)]+))", spec)
    if not match:
        return None
    raw = match.group(2) if match.group(2) is not None else match.group(3)
    if raw is not None:
        return raw
    raw = (match.group(4) or "").strip()
    lowered = raw.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    try:
        return int(raw)
    except ValueError:
        try:
            return float(raw)
        except ValueError:
            return raw


def get(key: str, default=None):
    try:
        return section()[key]
    except Exception:
        fallback = _spec_default(key)
        return default if fallback is None else fallback


def set_value(key: str, value) -> None:
    section()[key] = value


def as_dict() -> dict:
    values = {}
    config = _config_module()
    for key in SPEC:
        try:
            values[key] = config.conf[SECTION][key]
        except Exception:
            pass
    return values


def advanced_defaults() -> dict:
    return copy.deepcopy(DEFAULT_ADVANCED)


def load_advanced() -> dict:
    """Merge stored JSON over the defaults; returns a plain dict."""
    values = advanced_defaults()
    raw = get("advanced", "{}")
    if isinstance(raw, dict):  # tolerate configobj handing back a dict
        stored = raw
    else:
        try:
            stored = json.loads(raw or "{}")
        except (TypeError, ValueError):
            stored = {}
    if isinstance(stored, dict):
        for key, value in stored.items():
            if key in values:
                values[key] = value
    return values


def save_advanced(values: dict) -> None:
    merged = advanced_defaults()
    for key, value in values.items():
        if key in merged:
            merged[key] = value
    set_value("advanced", json.dumps(merged, ensure_ascii=False, sort_keys=True))


def reset_advanced() -> None:
    set_value("advanced", "{}")
