"""Engine matrix tests: every downloaded model must load and run.

Requires ``dev/models`` (fetch with ``python scripts/fetch_models.py``) and the
generated fixtures (``python scripts/make_fixtures.py``).
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
ADDON = PROJECT_ROOT / "src"
PKG = ADDON / "globalPlugins" / "rapidOcr"
LIB = PKG / "lib"
MODELS = PROJECT_ROOT / "dev" / "models"
FIXTURES = PROJECT_ROOT / "dev" / "fixtures"
REPORTS = PROJECT_ROOT / "dev" / "reports"

for path in (str(ADDON), str(LIB)):
    if path not in sys.path:
        sys.path.append(path)

pytestmark = pytest.mark.skipif(
    not (MODELS / "det").is_dir(), reason="dev/models not downloaded (run scripts/fetch_models.py)"
)


def _fixture(name: str = "mixed.png") -> str:
    path = FIXTURES / name
    if not path.exists():
        pytest.skip("fixtures missing (run scripts/make_fixtures.py)")
    return str(path)


@pytest.fixture(scope="session")
def library():
    from globalPlugins.rapidOcr.catalog import Catalog
    from globalPlugins.rapidOcr.model_library import ModelLibrary

    lib = ModelLibrary(
        root=MODELS,
        catalog=Catalog(),
        bundled_dir=ADDON / "models" / "bundled",
        index_path=PROJECT_ROOT / "dev" / "models-index.json",
        verify=True,
        require_verified=True,
    )
    entries = lib.scan()
    if not entries:
        pytest.skip("no models found in dev/models")
    return lib


def _run(selection: dict, image: str | None = None):
    from rapidocr import RapidOCR

    from globalPlugins.rapidOcr import config_spec, engine

    params = engine.build_engine_params(selection, config_spec.DEFAULT_ADVANCED, MODELS)
    started = time.time()
    ocr = RapidOCR(params=params)
    result = ocr(image if image is not None else _fixture())
    return result, time.time() - started


def _selection(library, det=None, rec=None, cls=None):
    usable = library.usable_models()

    def pick(task, wanted):
        if wanted is not None:
            return wanted
        candidates = [entry for entry in usable if entry.task == task]
        return candidates[0] if candidates else None

    return {
        "det": pick("det", det),
        "rec": pick("rec", rec),
        "cls": pick("cls", cls) if cls else None,
    }


def _record(
    report: list, kind: str, name: str, elapsed: float, lines: int, ok: bool, error: str = ""
):
    report.append(
        {
            "kind": kind,
            "model": name,
            "seconds": round(elapsed, 2),
            "lines": lines,
            "ok": ok,
            "error": error,
        }
    )


def test_bundled_default_pipeline(library):
    report = []
    result, elapsed = _run(_selection(library))
    text = "\n".join(result.txts or ())
    assert text.strip(), "bundled tiny pipeline returned no text"
    assert any(keyword in text for keyword in ("RapidOCR", "NVDA", "12345")), text
    _record(report, "bundled", "det+rec tiny", elapsed, len(result.txts or ()), True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "bundled.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_each_det_model(library):
    report = []
    fixtures = [_fixture("mixed.png"), _fixture("large.png")]
    det_models = library.usable_models("det")
    assert det_models, "no detection models"
    rec = [entry for entry in library.usable_models("rec") if entry.lang in ("multi", "ch")][0]
    for det in det_models:
        for image in fixtures:
            try:
                result, elapsed = _run({"det": det, "rec": rec, "cls": None}, image)
                lines = len(result.txts or ())
                assert lines > 0, f"{det.key} produced no lines on {image}"
                _record(report, "det", det.key or det.path.name, elapsed, lines, True)
            except Exception as exc:  # noqa: BLE001 - collected into report
                _record(report, "det", det.key or det.path.name, 0, 0, False, str(exc))
                raise
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "det_matrix.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_each_rec_model(library):
    report = []
    image = _fixture("mixed.png")
    det = [
        entry for entry in library.usable_models("det") if entry.key == "multi_PP-OCRv6_det_tiny"
    ][0]
    rec_models = library.usable_models("rec")
    assert len(rec_models) >= 20, f"expected all downloaded rec models, got {len(rec_models)}"
    for rec in rec_models:
        try:
            result, elapsed = _run({"det": det, "rec": rec, "cls": None}, image)
            lines = len(result.txts or ())
            _record(report, "rec", rec.key or rec.path.name, elapsed, lines, True)
        except Exception as exc:  # noqa: BLE001
            _record(report, "rec", rec.key or rec.path.name, 0, 0, False, str(exc))
            raise
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "rec_matrix.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_each_cls_model(library):
    report = []
    image = _fixture("mixed.png")
    base = _selection(library)
    cls_models = library.usable_models("cls")
    assert cls_models, "no direction classification models"
    for cls in cls_models:
        try:
            result, elapsed = _run({"det": base["det"], "rec": base["rec"], "cls": cls}, image)
            lines = len(result.txts or ())
            _record(report, "cls", cls.key or cls.path.name, elapsed, lines, True)
        except Exception as exc:  # noqa: BLE001
            _record(report, "cls", cls.key or cls.path.name, 0, 0, False, str(exc))
            raise
    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / "cls_matrix.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def test_bgr_ndarray_input(library):
    import numpy as np
    from PIL import Image

    image = np.asarray(Image.open(_fixture("mixed.png")).convert("RGB"))[:, :, ::-1].copy()
    result, elapsed = _run(_selection(library), image)
    assert result.txts and any("RapidOCR" in text for text in result.txts)


def test_blank_image_does_not_crash(library):
    result, elapsed = _run(_selection(library), _fixture("blank.png"))
    assert result is not None
