from __future__ import annotations

import json

from globalPlugins.rapidOcr import config_spec


def test_register_is_idempotent(fake_config):
    config_spec.register()
    first = dict(fake_config.conf.spec["rapidOcr"])
    config_spec.register()
    assert fake_config.conf.spec["rapidOcr"] == first
    assert "enabled" in first and "advanced" in first


def test_defaults_and_helpers(fake_config):
    config_spec.register()
    fake_config.conf.conf["rapidOcr"] = {}
    assert config_spec.get("enabled") is True
    assert config_spec.get("verifyModels") is True
    assert config_spec.get("modelRoot") == ""
    advanced = config_spec.load_advanced()
    assert advanced == config_spec.DEFAULT_ADVANCED
    assert advanced["textScore"] == -1.0


def test_save_and_load_advanced(fake_config):
    config_spec.register()
    fake_config.conf.conf["rapidOcr"] = {}
    values = config_spec.advanced_defaults()
    values["textScore"] = 0.7
    values["maxSideLen"] = 1600
    values["preprocess"] = "false"
    config_spec.save_advanced(values)
    loaded = config_spec.load_advanced()
    assert loaded["textScore"] == 0.7
    assert loaded["maxSideLen"] == 1600
    assert loaded["preprocess"] == "false"
    # untouched keys keep the -1 / follow-official sentinel
    assert loaded["minSideLen"] == -1
    assert loaded["detThresh"] == -1.0


def test_broken_json_falls_back_to_defaults(fake_config):
    config_spec.register()
    fake_config.conf.conf["rapidOcr"] = {"advanced": "{not json"}
    assert config_spec.load_advanced() == config_spec.DEFAULT_ADVANCED


def test_unknown_keys_are_ignored(fake_config):
    config_spec.register()
    fake_config.conf.conf["rapidOcr"] = {}
    values = config_spec.advanced_defaults()
    values["unknownSetting"] = 123
    values["textScore"] = 0.4
    config_spec.save_advanced(values)
    stored = json.loads(fake_config.conf.conf["rapidOcr"]["advanced"])
    assert "unknownSetting" not in stored
    assert stored["textScore"] == 0.4


def test_reset_advanced(fake_config):
    config_spec.register()
    fake_config.conf.conf["rapidOcr"] = {"advanced": '{"textScore": 0.9}'}
    config_spec.reset_advanced()
    assert config_spec.load_advanced()["textScore"] == -1.0
