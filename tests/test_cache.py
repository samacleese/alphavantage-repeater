import json
import time

import cache


def _age_cache_entry(cache_dir, key, hours_old):
    path = cache._cache_path(cache_dir, key)
    with open(path) as f:
        data = json.load(f)
    data["fetched_at"] = time.time() - (hours_old * 3600)
    with open(path, "w") as f:
        json.dump(data, f)


def test_cache_key_excludes_apikey_and_is_order_independent():
    key_a = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "FXAIX", "apikey": "AAA"})
    key_b = cache.cache_key({"apikey": "BBB", "symbol": "FXAIX", "function": "GLOBAL_QUOTE"})

    assert key_a == key_b


def test_cache_key_differs_for_different_params():
    key_a = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "FXAIX"})
    key_b = cache.cache_key({"function": "GLOBAL_QUOTE", "symbol": "VFSTX"})

    assert key_a != key_b


def test_read_cache_returns_none_when_no_file_exists(tmp_path):
    result = cache.read_cache(str(tmp_path), "missing-key", max_age_hours=24)

    assert result is None


def test_write_then_read_cache_returns_the_response(tmp_path):
    response = {"Global Quote": {"05. price": "260.6700"}}

    cache.write_cache(str(tmp_path), "some-key", response)
    result = cache.read_cache(str(tmp_path), "some-key", max_age_hours=24)

    assert result == response


def test_read_cache_returns_none_when_entry_is_older_than_max_age(tmp_path):
    response = {"Global Quote": {"05. price": "260.6700"}}
    cache.write_cache(str(tmp_path), "some-key", response)
    _age_cache_entry(str(tmp_path), "some-key", hours_old=25)

    result = cache.read_cache(str(tmp_path), "some-key", max_age_hours=24)

    assert result is None


def test_read_stale_cache_returns_none_when_no_file_exists(tmp_path):
    result = cache.read_stale_cache(str(tmp_path), "missing-key")

    assert result is None


def test_read_stale_cache_returns_response_regardless_of_age(tmp_path):
    response = {"Global Quote": {"05. price": "260.6700"}}
    cache.write_cache(str(tmp_path), "some-key", response)
    _age_cache_entry(str(tmp_path), "some-key", hours_old=100)

    result = cache.read_stale_cache(str(tmp_path), "some-key")

    assert result == response
