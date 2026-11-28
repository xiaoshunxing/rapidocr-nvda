"""Engine tests for the CPU / DirectML switch.

Requires ``dev/models`` and the DirectML runtime in the vendored lib.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ADDON = PROJECT_ROOT / "addon"
PKG = ADDON / "globalPlugins" / "rapidOcr"
LIB = PKG / "lib"
MODELS = PROJECT_ROOT / "dev" / "models"
FIXTURES = PROJECT_ROOT / "dev" / "fixtures"
REPORTS = PROJECT_ROOT / "dev" / "reports"

for path in (str(ADDON), str(LIB)):
    if path not in sys.path:
        sys.path.append(path)

from globalPlugins.rapidOcr import config_spec, engine  # noqa: E402
from globalPlugins.rapidOcr.catalog import Catalog  # noqa: E402
from globalPlugins.rapidOcr.model_library import ModelLibrary  # noqa: E402

pytestmark = pytest.mark.skipif(
    not (MODELS / "det").is_dir() or not (FIXTURES / "mixed.png").exists(),
    reason="dev/models or fixtures missing",
)


def make_library() -> ModelLibrary:
    library = ModelLibrary(
        root=MODELS,
        catalog=Catalog(),
        bundled_dir=ADDON / "models" / "bundled",
        index_path=PROJECT_ROOT / "dev" / "models-index.json",
        verify=True,
        require_verified=True,
    )
    library.scan()
    return library


def settings(**overrides):
    values = {
        "detModel": "multi_PP-OCRv6_det_medium",
        "recModel": "multi_PP-OCRv6_rec_medium",
        "clsModel": "off",
        "modelRoot": str(MODELS),
        "useDml": False,
        "advanced": config_spec.advanced_defaults(),
    }
    values.update(overrides)
    return values


def run_once(library, *, use_dml: bool, device_id: int = -1, image: str | None = None):
    values = settings(useDml=use_dml)
    values["advanced"]["dmlDeviceId"] = device_id
    manager = engine.EngineManager(library, lambda: values)
    result = manager.recognize(image or str(FIXTURES / "mixed.png"), timeout=180.0)
    return manager, result


@pytest.fixture(scope="module")
def library():
    return make_library()


def test_dml_runtime_is_available():
    status = engine.dml_status()
    assert status["available"], status.get("reason")


def test_cpu_and_dml_produce_same_text(library):
    cpu_manager, cpu_result = run_once(library, use_dml=False)
    dml_manager, dml_result = run_once(library, use_dml=True)
    assert cpu_result["text"].strip()
    assert cpu_result["text"] == dml_result["text"], (cpu_result["text"], dml_result["text"])
    assert dml_manager.status()["device"]["requested"] is True
    REPORTS.mkdir(parents=True, exist_ok=True)
    payload = {
        "cpu": {"wallMs": cpu_result["wallMs"], "texts": cpu_result["texts"]},
        "dml": {"wallMs": dml_result["wallMs"], "texts": dml_result["texts"]},
        "device": dml_manager.status()["device"],
    }
    (REPORTS / "dml_vs_cpu.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_dml_engine_uses_dml_provider(library):
    from rapidocr.inference_engine.onnxruntime import provider_config as pc

    captured: list[list[str]] = []
    original = pc.ProviderConfig.verify_providers

    def verify(self, session_providers):
        captured.append(list(session_providers))
        return original(self, session_providers)

    pc.ProviderConfig.verify_providers = verify
    try:
        run_once(library, use_dml=True)
    finally:
        pc.ProviderConfig.verify_providers = original
    assert captured, "no session was created"
    assert captured[0][0] == "DmlExecutionProvider", captured
