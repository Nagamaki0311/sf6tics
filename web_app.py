"""Serve sf6tics to a browser on the same computer."""

import argparse
from functools import lru_cache
import gzip
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from sf6tics import analyze_scenes


ROOT = Path(__file__).resolve().parent
MAX_REQUEST = 256 * 1024
ASSETS = {
    "/": ("web/index.html", "text/html"),
    "/app.js": ("web/app.js", "text/javascript"),
    "/styles.css": ("web/styles.css", "text/css"),
    "/examples/scenes.json": ("examples/scenes.json", "application/json"),
}


@lru_cache(maxsize=1)
def load_catalog():
    with gzip.open(ROOT / "data/frames.json.gz", "rt", encoding="utf-8") as data:
        snapshot = json.load(data)
    if snapshot["schema"] != 1:
        raise ValueError("unsupported frame data schema")
    return snapshot["source"], {item["id"]: item for item in snapshot["characters"]}


class AppHandler(BaseHTTPRequestHandler):
    def respond(self, body, content_type, status=HTTPStatus.OK):
        self.send_response(status)
        self.send_header("Content-Type", f"{content_type}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json_response(self, result, status=HTTPStatus.OK):
        self.respond(json.dumps(result, ensure_ascii=False).encode(), "application/json", status)

    def allowed_host(self):
        port = self.server.server_port
        return self.headers.get("Host") in {f"localhost:{port}", f"127.0.0.1:{port}"}

    def do_GET(self):
        if not self.allowed_host():
            return self.json_response({"error": "ローカルのURLから開いてください。"}, HTTPStatus.FORBIDDEN)
        if self.path in ASSETS:
            filename, content_type = ASSETS[self.path]
            return self.respond((ROOT / filename).read_bytes(), content_type)

        source, characters = load_catalog()
        if self.path == "/api/catalog":
            roster = [
                {"id": item["id"], "name": item["name"], "moveCount": len(item["moves"])}
                for item in characters.values()
            ]
            return self.json_response({"source": source, "characters": roster})
        prefix = "/api/characters/"
        if self.path.startswith(prefix):
            character = characters.get(self.path.removeprefix(prefix))
            if character is not None:
                return self.json_response(character)
        self.json_response({"error": "ページが見つかりません。"}, HTTPStatus.NOT_FOUND)

    def do_POST(self):
        origin = self.headers.get("Origin")
        if not self.allowed_host() or (origin and origin != f"http://{self.headers.get('Host')}"):
            return self.json_response({"error": "ローカルのURLから開いてください。"}, HTTPStatus.FORBIDDEN)
        if self.path != "/api/analyze":
            return self.json_response({"error": "ページが見つかりません。"}, HTTPStatus.NOT_FOUND)
        if self.headers.get_content_type() != "application/json":
            return self.json_response({"error": "JSONを送信してください。"}, HTTPStatus.UNSUPPORTED_MEDIA_TYPE)
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length > MAX_REQUEST:
                return self.json_response({"error": "場面データが大きすぎます。"}, HTTPStatus.REQUEST_ENTITY_TOO_LARGE)
            if length <= 0:
                raise ValueError("場面データを入力してください。")
            result = analyze_scenes(json.loads(self.rfile.read(length)))
        except (ValueError, RecursionError) as error:
            return self.json_response({"error": str(error)}, HTTPStatus.BAD_REQUEST)
        self.json_response(result)


def main():
    parser = argparse.ArgumentParser(description="sf6ticsをローカルのWebブラウザで使います。")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    load_catalog()
    with ThreadingHTTPServer(("127.0.0.1", args.port), AppHandler) as server:
        print(f"sf6tics: http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
