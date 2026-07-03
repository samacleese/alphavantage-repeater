# alphavantage-repeater

A local HTTP proxy that caches AlphaVantage API responses so multiple local
apps can share AlphaVantage's very low free-tier daily/burst rate limit
without tripping it.

Local apps point at this repeater instead of `https://www.alphavantage.co`,
using the same query string (`?function=...&symbol=...`). The repeater
serves a cached response if one is less than a day old, and only calls
AlphaVantage itself when the cache is stale or missing.

## Setup

1. Install dependencies:

   ```
   pip install -r requirements.txt
   ```

2. Copy `config.example.json` to `config.json` and fill in your AlphaVantage
   API key:

   ```
   cp config.example.json config.json
   ```

3. Run the server:

   ```
   python app.py
   ```

## Usage

Point local apps at the repeater instead of AlphaVantage directly:

```
curl "http://localhost:5001/query?function=GLOBAL_QUOTE&symbol=FXAIX"
```

The first request for a given set of query params fetches from AlphaVantage
and caches the result. Subsequent requests for the same params return the
cached response until it's more than a day old.

If AlphaVantage returns a rate-limit error and a cached (even if stale)
response exists for that query, the repeater returns the stale cached data
instead of the error.

## Running as a service (Pi deployment)

Following the same layout as `json-store`:

1. Deploy the repo to `/opt/alphavantage-repeater` and create a venv there:

   ```
   sudo mkdir -p /opt/alphavantage-repeater
   sudo chown pi:pi /opt/alphavantage-repeater
   git clone <this repo> /opt/alphavantage-repeater
   cd /opt/alphavantage-repeater
   python3 -m venv venv
   venv/bin/pip install -r requirements.txt
   cp config.example.json config.json  # then fill in the real API key
   ```

2. Install the systemd unit:

   ```
   sudo cp alphavantage-repeater.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now alphavantage-repeater
   ```

The service runs via `gunicorn` against `wsgi:app` (a small entry point that
loads `config.json` and builds the Flask app), bound to port 5001. `python
app.py` remains available for local development and reads the port from
`config.json` instead.
