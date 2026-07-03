import json

import pytest

import config


def test_load_config_reads_values_from_file(tmp_path):
    config_path = tmp_path / "config.json"
    config_path.write_text(json.dumps({
        "api_key": "SECRET123",
        "port": 5001,
        "cache_dir": "cache",
        "max_age_hours": 24,
    }))

    result = config.load_config(str(config_path))

    assert result["api_key"] == "SECRET123"
    assert result["port"] == 5001
    assert result["cache_dir"] == "cache"
    assert result["max_age_hours"] == 24


def test_load_config_raises_clear_error_when_file_missing(tmp_path):
    missing_path = tmp_path / "does-not-exist.json"

    with pytest.raises(FileNotFoundError, match="config.json"):
        config.load_config(str(missing_path))
