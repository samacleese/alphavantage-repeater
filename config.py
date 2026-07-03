import json
import os


def load_config(path="config.json"):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Missing {path}. Copy config.example.json to config.json and fill in your API key."
        )
    with open(path) as f:
        return json.load(f)
