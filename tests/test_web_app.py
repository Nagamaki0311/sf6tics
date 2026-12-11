from http.client import HTTPConnection
from http.server import ThreadingHTTPServer
import json
import threading
import unittest

from web_app import AppHandler, load_catalog


class WebAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), AppHandler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join()

    def call(self, method, path, body=None, headers=None):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=4)
        try:
            conn.request(method, path, body=body, headers=headers or {})
            response = conn.getresponse()
            return response.status, response.read()
        finally:
            conn.close()

    def test_catalog_contains_provenance_and_three_replay_characters(self):
        status, payload = self.call("GET", "/api/catalog")
        catalog = json.loads(payload)
        self.assertEqual(status, 200)
        self.assertEqual(catalog["source"]["license"], "CC-BY-SA-4.0")
        self.assertEqual(len(catalog["source"]["revision"]), 40)
        roster = {item["id"]: item["moveCount"] for item in catalog["characters"]}
        self.assertTrue({"zangief", "ryu", "akuma"} <= roster.keys())
        self.assertGreaterEqual(len(roster), 32)
        self.assertGreaterEqual(sum(roster.values()), 2442)

    def test_variants_have_distinct_ids_and_keep_frame_values(self):
        _, characters = load_catalog()
        for character in characters.values():
            moves = character["moves"]
            self.assertEqual(len(moves), len({move["id"] for move in moves}))
        status, payload = self.call("GET", "/api/characters/zangief")
        self.assertEqual(status, 200)
        variants = [
            move for move in json.loads(payload)["moves"]
            if move["name"]["en"] == "Double Lariat"
        ]
        self.assertEqual({move["input"]["numpad"] for move in variants}, {"PP", "PPP"})
        self.assertEqual({move["startup"] for move in variants}, {12, 15})

    def test_example_analysis_and_invalid_request(self):
        _, payload = self.call("GET", "/examples/scenes.json")
        headers = {"Content-Type": "application/json"}
        status, body = self.call("POST", "/api/analyze", payload, headers)
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["scenes"][0]["finding"], "ground_move_punished")
        self.assertEqual(data["missed_anti_air_opportunities"], 0)
        status, _ = self.call("POST", "/api/analyze", b"{}", headers)
        self.assertEqual(status, 400)

    def test_only_serves_application_files_on_local_host(self):
        self.assertEqual(self.call("GET", "/")[0], 200)
        self.assertEqual(self.call("GET", "/data/frames.json.gz")[0], 404)
        self.assertEqual(self.call("GET", "/api/characters/missing")[0], 404)
        self.assertEqual(self.call("GET", "/", headers={"Host": "example.com"})[0], 403)


if __name__ == "__main__":
    unittest.main()
