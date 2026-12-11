"""Read the bundled frame-data snapshot."""

from functools import lru_cache
import gzip
import json
from pathlib import Path


@lru_cache(maxsize=1)
def load_catalog():
    path = Path(__file__).resolve().parent / "data/frames.json.gz"
    with gzip.open(path, "rt", encoding="utf-8") as data:
        snapshot = json.load(data)
    if snapshot["schema"] != 1:
        raise ValueError("unsupported frame data schema")
    return snapshot["source"], {item["id"]: item for item in snapshot["characters"]}


@lru_cache(maxsize=1)
def move_index():
    _, characters = load_catalog()
    return {move["id"]: move for fighter in characters.values() for move in fighter["moves"]}
