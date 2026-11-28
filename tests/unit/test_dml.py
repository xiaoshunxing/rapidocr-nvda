from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from globalPlugins.rapidOcr import config_spec, engine


def make_entry(task: str, name: str):
    return SimpleNamespace(
        task=task,
        path=Path("C:/models") / task / name,
        ocr_version="PP-OCRv6",
        model_type="tiny",
        lang="ch",
        dict_path=Path("C:/models/rec/dict.txt") if task == "rec" else None,
        key=name,
    )


def selection():
    return {"det": make_entry("det", "det.onnx"), "rec": make_entry("rec", "rec.onnx"), "cls": None}


def test_dml_params_are_optional_and_locked():
    default = engine.build_engine_params(selection(), config_spec.DEFAULT_ADVANCED, "C:/root")
    assert "EngineConfig.onnxruntime.use_dml" not in default

    params = engine.build_engine_params(
        selection(), config_spec.DEFAULT_ADVANCED, "C:/root", use_dml=True, dml_device_id=2
    )
    assert params["EngineConfig.onnxruntime.use_dml"] is True
    assert params["EngineConfig.onnxruntime.dml_ep_cfg"] == {"device_id": 2}


def test_dml_device_auto_is_zero():
    params = engine.build_engine_params(
        selection(), config_spec.DEFAULT_ADVANCED, "C:/root", use_dml=True, dml_device_id=-1
    )
    assert params["EngineConfig.onnxruntime.dml_ep_cfg"] == {"device_id": 0}


@pytest.mark.skipif(sys.platform != "win32", reason="DirectML is Windows only")
def test_dml_status_available(monkeypatch):
    class FakeOrt:
        __version__ = "1.24.4"

        @staticmethod
        def get_available_providers():
            return ["DmlExecutionProvider", "CPUExecutionProvider"]

    monkeypatch.setitem(sys.modules, "onnxruntime", FakeOrt)
    engine.reset_dml_status_cache()
    status = engine.dml_status()
    assert status["available"] is True
    assert status["version"] == "1.24.4"
    assert "DmlExecutionProvider" in status["providers"]


@pytest.mark.skipif(sys.platform != "win32", reason="DirectML is Windows only")
def test_dml_status_missing_provider(monkeypatch):
    class FakeOrt:
        __version__ = "1.31.1"

        @staticmethod
        def get_available_providers():
            return ["CPUExecutionProvider"]

    monkeypatch.setitem(sys.modules, "onnxruntime", FakeOrt)
    engine.reset_dml_status_cache()
    status = engine.dml_status()
    assert status["available"] is False
    assert "DirectML" in status["reason"]


class FakeLibrary:
    def resolve_selection(self, det_model="", rec_model="", cls_model="off"):
        chosen = selection()
        return chosen["det"], chosen["rec"], chosen["cls"]


def make_manager(monkeypatch, *, available: bool, device_id: int = 0):
    settings = {
        "useDml": True,
        "modelRoot": "C:/models",
        "advanced": {"dmlDeviceId": device_id},
        "detModel": "",
        "recModel": "",
        "clsModel": "off",
    }
    monkeypatch.setattr(
        engine,
        "dml_status",
        lambda: {
            "available": available,
            "reason": "" if available else "no dml",
            "providers": ["CPUExecutionProvider"],
            "version": "x",
        },
    )
    monkeypatch.setattr(engine, "_patch_dml_provider_options", lambda: None)
    manager = engine.EngineManager(FakeLibrary(), lambda: settings)
    return manager


def test_prepare_falls_back_when_dml_unavailable(monkeypatch):
    manager = make_manager(monkeypatch, available=False)
    captured = []
    monkeypatch.setattr(
        manager, "_get_or_build", lambda params: captured.append(dict(params)) or object()
    )
    manager._prepare(None)
    assert not captured[0].get("EngineConfig.onnxruntime.use_dml", False)
    assert manager._dml_fallback_reason == "no dml"


def test_prepare_uses_dml_when_available(monkeypatch):
    manager = make_manager(monkeypatch, available=True, device_id=3)
    captured = []
    monkeypatch.setattr(
        manager, "_get_or_build", lambda params: captured.append(dict(params)) or object()
    )
    manager._prepare(None)
    params = captured[0]
    assert params["EngineConfig.onnxruntime.use_dml"] is True
    assert params["EngineConfig.onnxruntime.dml_ep_cfg"] == {"device_id": 3}
    assert manager._dml_fallback_reason is None


def test_prepare_falls_back_when_dml_build_fails(monkeypatch):
    manager = make_manager(monkeypatch, available=True)
    captured = []

    def fake_build(params):
        captured.append(dict(params))
        if params.get("EngineConfig.onnxruntime.use_dml"):
            raise engine.EngineError("INTERNAL", "boom")
        return object()

    monkeypatch.setattr(manager, "_get_or_build", fake_build)
    manager._prepare(None)
    assert len(captured) == 2
    assert captured[0]["EngineConfig.onnxruntime.use_dml"] is True
    assert not captured[1].get("EngineConfig.onnxruntime.use_dml", False)
    assert "CPU" in (manager._dml_fallback_reason or "")


def test_status_exposes_device_info(monkeypatch):
    manager = make_manager(monkeypatch, available=True, device_id=1)
    device = manager.status()["device"]
    assert device["requested"] is True
    assert device["deviceId"] == 1
    assert device["available"] is True
