from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

import pytest

from globalPlugins.rapidOcr import config_spec, engine


def make_entry(
    task: str, name: str, *, version="PP-OCRv6", model_type="tiny", lang="multi", dict_path=None
):
    return SimpleNamespace(
        task=task,
        path=Path("C:/models") / task / name,
        ocr_version=version,
        model_type=model_type,
        lang=lang,
        dict_path=dict_path,
        key=name,
    )


def selection():
    return {
        "det": make_entry("det", "PP-OCRv6_det_tiny.onnx"),
        "rec": make_entry(
            "rec", "PP-OCRv6_rec_tiny.onnx", dict_path=Path("C:/models/rec/ppocrv6_tiny_dict.txt")
        ),
        "cls": None,
    }


def test_defaults_do_not_write_advanced_keys():
    params = engine.build_engine_params(selection(), config_spec.DEFAULT_ADVANCED, "C:/root")
    assert params["Global.model_root_dir"] == "C:/root"
    assert params["Det.model_path"].endswith("PP-OCRv6_det_tiny.onnx")
    assert params["Rec.model_path"].endswith("PP-OCRv6_rec_tiny.onnx")
    assert params["Rec.rec_keys_path"].endswith("ppocrv6_tiny_dict.txt")
    assert params["Global.use_det"] is True
    assert params["Global.use_rec"] is True
    assert params["Global.use_cls"] is False
    # every -1 / "" sentinel must not be written
    for name, (key, _) in engine.ADVANCED_TO_PARAMS.items():
        assert key not in params, f"{name} sentinel leaked into params"


def test_non_default_advanced_values_are_written():
    advanced = dict(config_spec.DEFAULT_ADVANCED)
    advanced.update(
        {
            "textScore": 0.7,
            "maxSideLen": 1600,
            "detLimitType": "max",
            "preprocess": "false",
            "intraOpNumThreads": 2,
        }
    )
    params = engine.build_engine_params(selection(), advanced, "C:/root")
    assert params["Global.text_score"] == 0.7
    assert params["Global.max_side_len"] == 1600
    assert params["Det.limit_type"] == "max"
    assert params["Global.use_preprocess_img"] is False
    assert params["EngineConfig.onnxruntime.intra_op_num_threads"] == 2
    assert "Global.min_side_len" not in params


def test_cls_selection_enables_cls():
    sel = selection()
    sel["cls"] = make_entry(
        "cls",
        "ch_ppocr_mobile_v2.0_cls_mobile.onnx",
        version="PP-OCRv4",
        model_type="mobile",
        lang="ch",
    )
    params = engine.build_engine_params(sel, config_spec.DEFAULT_ADVANCED, "C:/root")
    assert params["Global.use_cls"] is True
    assert params["Cls.model_path"].endswith("cls_mobile.onnx")


def test_enum_params_are_converted():
    pytest.importorskip("rapidocr")
    from rapidocr.utils.typings import LangRec, OCRVersion

    sel = selection()
    sel["rec"] = make_entry(
        "rec",
        "PP-OCRv6_rec_small.onnx",
        lang="ch",
        model_type="small",
        dict_path=Path("C:/models/rec/ppocrv6_dict.txt"),
    )
    params = engine.build_engine_params(sel, config_spec.DEFAULT_ADVANCED, "C:/root")
    assert isinstance(params["Det.ocr_version"], OCRVersion)
    assert isinstance(params["Rec.ocr_version"], OCRVersion)
    assert isinstance(params["Rec.lang_type"], LangRec)


def test_caller_override_semantics():
    base = engine.build_engine_params(selection(), config_spec.DEFAULT_ADVANCED, "C:/root")
    caller = {
        "Global.text_score": 0.62,  # unlocked -> per-call kwarg
        "Det.limit_side_len": 960,  # unlocked -> engine rebuild
        "Det.model_path": "evil.onnx",  # not a tuning key -> ignored
        "Nonexistent": 1,
    }
    extra, kwargs, ignored = engine.plan_caller_overrides(base, caller)
    assert kwargs == {"text_score": 0.62}
    assert extra == {"Det.limit_side_len": 960}
    assert "Det.model_path" in ignored
    assert "Nonexistent" in ignored


def test_locked_key_cannot_be_overridden():
    advanced = dict(config_spec.DEFAULT_ADVANCED)
    advanced["detBoxThresh"] = 0.4
    base = engine.build_engine_params(selection(), advanced, "C:/root")
    assert base["Det.box_thresh"] == 0.4
    extra, kwargs, ignored = engine.plan_caller_overrides(base, {"Det.box_thresh": 0.9})
    assert not extra and not kwargs
    assert "Det.box_thresh" in ignored


def test_image_input_types_are_documented():
    # engine passes bytes/path/ndarray straight to RapidOCR; only sanity check
    assert engine.CALLER_ALLOWED_KEYS
    assert "Global.text_score" in engine.CALLER_ALLOWED_KEYS
