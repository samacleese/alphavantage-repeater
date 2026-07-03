import json
import time
from unittest.mock import patch

import pytest

import app as app_module
import cache

VALID_RESPONSE = {
    "Global Quote": {
        "01. symbol": "FXAIX",
        "05. price": "260.6700",
    }
}

RATE_LIMIT_RESPONSE = {
    "Information": "We have detected your API key as XXX and our standard "
    "API rate limit is 25 requests per day."
}


@pytest.fixture
def client(tmp_path):
    test_config = {
        "api_key": "TESTKEY",
        "cache_dir": str(tmp_path),
        "max_age_hours": 24,
    }
    flask_app = app_module.create_app(test_config)
    flask_app.config["TESTING"] = True
    return flask_app.test_client()


def test_cache_hit_returns_cached_response_without_calling_api(client, tmp_path):
    key = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "FXAIX"})
    cache.write_cache(str(tmp_path), key, VALID_RESPONSE)

    with patch.object(app_module.requests, "get") as mock_get:
        response = client.get("/query?function=GLOBAL_QUOTE&symbol=FXAIX")

    mock_get.assert_not_called()
    assert response.get_json() == VALID_RESPONSE


def test_cache_miss_calls_api_and_writes_cache(client, tmp_path):
    with patch.object(app_module.requests, "get") as mock_get:
        mock_get.return_value.json.return_value = VALID_RESPONSE
        response = client.get("/query?function=GLOBAL_QUOTE&symbol=FXAIX")

    mock_get.assert_called_once()
    assert response.get_json() == VALID_RESPONSE

    key = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "FXAIX"})
    assert cache.read_cache(str(tmp_path), key, max_age_hours=24) == VALID_RESPONSE


def test_rate_limit_response_falls_back_to_stale_cache(client, tmp_path):
    key = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "FXAIX"})
    cache.write_cache(str(tmp_path), key, VALID_RESPONSE)
    path = cache._cache_path(str(tmp_path), key)
    with open(path) as f:
        data = json.load(f)
    data["fetched_at"] = time.time() - (25 * 3600)
    with open(path, "w") as f:
        json.dump(data, f)

    with patch.object(app_module.requests, "get") as mock_get:
        mock_get.return_value.json.return_value = RATE_LIMIT_RESPONSE
        response = client.get("/query?function=GLOBAL_QUOTE&symbol=FXAIX")

    assert response.get_json() == VALID_RESPONSE
    assert cache.read_stale_cache(str(tmp_path), key) == VALID_RESPONSE


def test_rate_limit_response_with_no_cache_passes_through(client, tmp_path):
    with patch.object(app_module.requests, "get") as mock_get:
        mock_get.return_value.json.return_value = RATE_LIMIT_RESPONSE
        response = client.get("/query?function=GLOBAL_QUOTE&symbol=NOPE")

    assert response.get_json() == RATE_LIMIT_RESPONSE

    key = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "NOPE"})
    assert cache.read_stale_cache(str(tmp_path), key) is None
