import requests
from flask import Flask, jsonify, request

import cache
import config as config_module

ALPHAVANTAGE_URL = "https://www.alphavantage.co/query"


def _is_rate_limit_response(data):
    return "Information" in data or "Note" in data


def create_app(app_config):
    app = Flask(__name__)

    @app.route("/query")
    def query():
        params = request.args.to_dict()
        key = cache.cache_key(params)

        cached = cache.read_cache(app_config["cache_dir"], key, app_config["max_age_hours"])
        if cached is not None:
            return jsonify(cached)

        upstream_params = dict(params)
        upstream_params["apikey"] = app_config["api_key"]
        data = requests.get(ALPHAVANTAGE_URL, params=upstream_params).json()

        if _is_rate_limit_response(data):
            stale = cache.read_stale_cache(app_config["cache_dir"], key)
            if stale is not None:
                return jsonify(stale)
            return jsonify(data)

        cache.write_cache(app_config["cache_dir"], key, data)
        return jsonify(data)

    return app


if __name__ == "__main__":
    loaded_config = config_module.load_config()
    flask_app = create_app(loaded_config)
    flask_app.run(port=loaded_config.get("port", 5001))
