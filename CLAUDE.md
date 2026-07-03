# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

- Run all tests: `python3 -m pytest tests/`
- Run a single test file: `python3 -m pytest tests/test_cache.py`
- Run a single test: `python3 -m pytest tests/test_app.py::test_cache_hit_returns_cached_response_without_calling_api`
- Run the server locally: `python3 app.py` (requires `config.json`, see README)

## Architecture

This is a caching proxy for the AlphaVantage stock API, built to work around
AlphaVantage's very low free-tier rate limit (25 requests/day). Local apps on
the Pi call this repeater instead of `alphavantage.co` directly, using the
same query-string shape (`?function=...&symbol=...`).

Three modules, each with a narrow responsibility:

- `cache.py` — pure file-based cache. `cache_key()` builds a stable key from
  request query params with `apikey` stripped out (so requests that only
  differ by which caller's key was used still share a cache entry). Cache
  entries are JSON files on disk (`{cache_dir}/{key}.json`) with a
  `fetched_at` timestamp. `read_cache()` enforces the max-age cutoff;
  `read_stale_cache()` returns an entry regardless of age.
- `config.py` — loads `config.json` (api key, port, cache dir, max age).
  Raises `FileNotFoundError` with a pointer to `config.example.json` if
  missing.
- `app.py` — the Flask app. `create_app(config_dict)` is a factory (not a
  module-level singleton) so tests can inject an isolated cache dir instead
  of touching the real filesystem. The single `/query` route:
  1. Builds a cache key from the incoming query params.
  2. Returns the cached response if fresh.
  3. Otherwise calls AlphaVantage with the real API key from config.
  4. If AlphaVantage returns a rate-limit payload (`"Information"` or
     `"Note"` key), falls back to a stale cache entry if one exists, rather
     than passing the error straight through to the caller.
  5. Otherwise caches the new response and returns it.

The rate-limit fallback logic is the main subtlety in this codebase — a
rate-limit error must never overwrite a good cache entry, and stale data is
preferred over an error whenever there's a choice.

## Testing notes

Tests never call the real AlphaVantage API — the daily quota is too tight to
burn on test runs. `tests/test_app.py` mocks `app.requests.get` instead.
Each test gets an isolated cache directory via pytest's `tmp_path` fixture.
