import hashlib
import json
import os
import time


def cache_key(params):
    relevant = {k: v for k, v in params.items() if k != "apikey"}
    canonical = json.dumps(relevant, sort_keys=True)
    return hashlib.sha256(canonical.encode()).hexdigest()


def _cache_path(cache_dir, key):
    return os.path.join(cache_dir, f"{key}.json")


def read_cache(cache_dir, key, max_age_hours):
    entry = _read_entry(cache_dir, key)
    if entry is None:
        return None
    age_hours = (time.time() - entry["fetched_at"]) / 3600
    if age_hours > max_age_hours:
        return None
    return entry["response"]


def read_stale_cache(cache_dir, key):
    entry = _read_entry(cache_dir, key)
    if entry is None:
        return None
    return entry["response"]


def write_cache(cache_dir, key, response):
    os.makedirs(cache_dir, exist_ok=True)
    entry = {"fetched_at": time.time(), "response": response}
    with open(_cache_path(cache_dir, key), "w") as f:
        json.dump(entry, f)


def _read_entry(cache_dir, key):
    path = _cache_path(cache_dir, key)
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)
