#!/usr/bin/env python3
"""CPU vs DirectML benchmark using the add-on's own engine path (dev only).

Runs a few representative model sets through ``EngineManager`` twice (CPU,
then DirectML), checks the recognized text is identical and records timings to
``dev/reports/dml_benchmark.json``.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ADDON = ROOT / "addon"
PKG = ADDON / "globalPlugins" / "rapidOcr"
LIB = PKG / "lib"
MODELS = ROOT / "dev" / "models"
FIXTURE = ROOT / "dev" / "fixtures" / "mixed.png"
REPORTS = ROOT / "dev" / "reports"

for path in (str(ADDON), str(LIB)):
    if path not in sys.path:
        sys.path.append(path)

# The add-on package __init__ imports NVDA modules; register a namespace shim
# so the engine/model modules can be imported outside NVDA (same as tests).
import types  # noqa: E402

_gp = types.ModuleType("globalPlugins")
_gp.__path__ = [str(ADDON / "globalPlugins")]
sys.modules.setdefault("globalPlugins", _gp)
_ro = types.ModuleType("globalPlugins.rapidOcr")
_ro.__path__ = [str(PKG)]
sys.modules.setdefault("globalPlugins.rapidOcr", _ro)

from globalPlugins.rapidOcr import config_spec, engine  # noqa: E402
from globalPlugins.rapidOcr.catalog import Catalog  # noqa: E402
from globalPlugins.rapidOcr.model_library import ModelLibrary  # noqa: E402

SETS = [
    ("v6 tiny", "multi_PP-OCRv6_det_tiny", "multi_PP-OCRv6_rec_tiny"),
    ("v6 small", "multi_PP-OCRv6_det_small", "multi_PP-OCRv6_rec_small"),
    ("v6 medium", "multi_PP-OCRv6_det_medium", "multi_PP-OCRv6_rec_medium"),
    ("v5 server", "ch_PP-OCRv5_det_server", "ch_PP-OCRv5_rec_server"),
]


def main() -> int:
    if not FIXTURE.exists() or not (MODELS / "det").is_dir():
        print("fixtures/models missing")
        return 2
    status = engine.dml_status()
    print("DML status:", status)
    if not status.get("available"):
        print("DirectML unavailable; benchmark only records the reason")
        REPORTS.mkdir(parents=True, exist_ok=True)
        (REPORTS / "dml_benchmark.json").write_text(
            json.dumps(
                {"available": False, "reason": status.get("reason")}, ensure_ascii=False, indent=2
            ),
            encoding="utf-8",
        )
        return 1

    library = ModelLibrary(
        root=MODELS,
        catalog=Catalog(),
        bundled_dir=ADDON / "models" / "bundled",
        index_path=ROOT / "dev" / "models-index.json",
        verify=True,
        require_verified=True,
    )
    library.scan()
    engine._patch_dml_provider_options()

    def run(det_key: str, rec_key: str, use_dml: bool):
        values = {
            "detModel": det_key,
            "recModel": rec_key,
            "clsModel": "off",
            "modelRoot": str(MODELS),
            "useDml": use_dml,
            "advanced": dict(config_spec.advanced_defaults(), dmlDeviceId=-1),
        }
        manager = engine.EngineManager(library, lambda: values)
        started = time.perf_counter()
        result = manager.recognize(str(FIXTURE), timeout=180.0)
        elapsed = time.perf_counter() - started
        return manager, result, elapsed

    report = {"available": True, "device": status, "sets": []}
    failures = 0
    for label, det_key, rec_key in SETS:
        if not (MODELS / "det").exists():
            continue
        try:
            cpu_manager, cpu_result, cpu_seconds = run(det_key, rec_key, False)
            dml_manager, dml_result, dml_seconds = run(det_key, rec_key, True)
        except Exception as exc:  # noqa: BLE001 - benchmark reports failures
            print(f"{label}: FAILED {exc}")
            report["sets"].append({"label": label, "error": str(exc)})
            failures += 1
            continue
        same = cpu_result["text"] == dml_result["text"]
        report["sets"].append(
            {
                "label": label,
                "cpuWallMs": cpu_result["wallMs"],
                "dmlWallMs": dml_result["wallMs"],
                "cpuSeconds": round(cpu_seconds, 2),
                "dmlSeconds": round(dml_seconds, 2),
                "sameText": same,
                "deviceFallback": dml_manager.status()["device"].get("fallbackReason"),
                "lines": len(cpu_result["lines"]),
            }
        )
        print(
            f"{label}: CPU {cpu_result['wallMs']}ms / DML {dml_result['wallMs']}ms sameText={same}"
        )
        if not same:
            failures += 1

    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "dml_benchmark.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"report: {REPORTS / 'dml_benchmark.json'}")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
