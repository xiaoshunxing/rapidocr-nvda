from __future__ import annotations

import builtins
import sys
import threading
from pathlib import Path

import pytest

from globalPlugins.rapidOcr import service
from globalPlugins.rapidOcr.engine import EngineError


class FakeEngine:
    def __init__(self):
        self.error = None

    def is_loaded(self):
        return True

    def status(self):
        return {"loaded": True, "models": {"det": "det.onnx", "rec": "rec.onnx", "cls": None}}

    def recognize(self, image, params=None, timeout=30.0):
        if self.error is not None:
            raise self.error
        return {
            "text": "hello\nworld",
            "lines": [
                {"text": "hello", "score": 0.9, "box": [[0, 0], [10, 0], [10, 10], [0, 10]]},
                {"text": "world", "score": 0.8, "box": [[0, 20], [10, 20], [10, 30], [0, 30]]},
            ],
            "scores": [0.9, 0.8],
            "elapsed": 0.12,
            "wallMs": 130,
            "imageSize": [100, 40],
            "models": {"det": "det.onnx", "rec": "rec.onnx", "cls": None},
            "wordResults": None,
        }


class FakeLibrary:
    root = Path("C:/config/rapidOcr/models")

    def entries(self):
        return []

    def scan(self, force_hash=False):
        return []


def make_settings(**overrides):
    values = {"enabled": True, "modelRoot": ""}
    values.update(overrides)
    return lambda: values


def make_service(engine=None, settings=None):
    return service.RapidOcrService(
        engine or FakeEngine(), FakeLibrary(), settings or make_settings()
    )


def test_register_and_unregister():
    svc = make_service()
    service.register(svc)
    try:
        assert builtins._rapidOcrService() is svc
        assert sys.modules[service.MODULE_NAME].getService() is svc
    finally:
        service.unregister()
    assert getattr(builtins, "_rapidOcrService", None) is None
    assert service.MODULE_NAME not in sys.modules


def test_recognize_from_worker_thread():
    svc = make_service()
    result_box = {}

    def run():
        result_box["result"] = svc.recognize(b"fake-image")

    thread = threading.Thread(target=run)
    thread.start()
    thread.join(5)
    result = result_box["result"]
    assert result.text == "hello\nworld"
    assert len(result.lines) == 2
    assert result.lines[0].text == "hello"
    assert result.wall_ms == 130
    assert result.models["rec"] == "rec.onnx"


def test_recognize_on_main_thread_is_refused():
    svc = make_service()
    with pytest.raises(service.RapidOcrError) as excinfo:
        svc.recognize(b"fake-image")
    assert excinfo.value.code == service.CODE_INTERNAL
    assert "main thread" in excinfo.value.message.lower()


def test_recognize_disabled_service():
    svc = make_service(settings=make_settings(enabled=False))
    with pytest.raises(service.RapidOcrError) as excinfo:
        svc.recognize(b"fake-image")
    assert excinfo.value.code == service.CODE_NOT_READY


def test_engine_errors_are_mapped():
    engine = FakeEngine()
    engine.error = EngineError("NO_MODEL", "no model")
    svc = make_service(engine=engine)
    caught = {}

    def run():
        try:
            svc.recognize(b"fake-image")
        except service.RapidOcrError as exc:
            caught["error"] = exc

    thread = threading.Thread(target=run)
    thread.start()
    thread.join(5)
    assert caught["error"].code == service.CODE_NO_MODEL


def test_recognize_async_callback():
    svc = make_service()
    done = threading.Event()
    received = {}

    def callback(payload):
        received["payload"] = payload
        done.set()

    svc.recognizeAsync(b"fake-image", callback)
    assert done.wait(5)
    assert received["payload"].text == "hello\nworld"


def test_recognize_async_callback_receives_error():
    engine = FakeEngine()
    engine.error = EngineError("TIMEOUT", "timeout")
    svc = make_service(engine=engine)
    done = threading.Event()
    received = {}

    def callback(payload):
        received["payload"] = payload
        done.set()

    svc.recognizeAsync(b"fake-image", callback)
    assert done.wait(5)
    assert isinstance(received["payload"], service.RapidOcrError)
    assert received["payload"].code == service.CODE_TIMEOUT


def test_status_and_models():
    svc = make_service()
    status = svc.getStatus()
    assert status["apiVersion"] == 1
    assert status["ready"] is True
    assert status["engine"]["loaded"] is True
    assert svc.listModels() == []


def test_subscribe_and_emit():
    svc = make_service()
    done = threading.Event()
    svc.subscribe("modelsChanged", lambda payload: done.set())
    svc.rescanModels()
    assert done.wait(5)
