import json
import subprocess
import sys
import unittest
from pathlib import Path

from sf6tics import analyze_scenes


ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples/scenes.json"


class AnalysisTests(unittest.TestCase):
    def jump(self, **changes):
        scene = {
            "id": "sample",
            "round": 1,
            "video_second": 20,
            "sequence": "jump_in",
            "outcome": "hit",
        }
        scene.update(changes)
        return analyze_scenes([scene])

    def test_four_example_scenes(self):
        result = analyze_scenes(json.loads(EXAMPLES.read_text(encoding="utf-8")))
        self.assertEqual(
            [item["finding"] for item in result["scenes"]],
            ["ground_move_punished", "excluded_launch", "fireball_rush_pressure",
             "air_fireball_followup"],
        )
        self.assertEqual(result["confirmed_anti_air_opportunities"], 0)
        self.assertEqual(result["missed_anti_air_opportunities"], 0)

    def test_unverified_option_is_not_a_miss(self):
        result = self.jump(anti_air_result="none")
        self.assertEqual(result["scenes"][0]["finding"], "needs_confirmation")
        self.assertEqual(result["confirmed_anti_air_opportunities"], 0)

    def test_unconfirmed_input_is_not_a_miss(self):
        result = self.jump(anti_air_available=True)
        self.assertEqual(result["scenes"][0]["finding"], "needs_confirmation")
        self.assertEqual(result["missed_anti_air_opportunities"], 0)

    def test_confirmed_option_without_attempt_on_hit_is_a_miss(self):
        result = self.jump(anti_air_available=True, anti_air_result="none")
        self.assertEqual(result["scenes"][0]["finding"], "missed_anti_air")
        self.assertEqual(result["confirmed_anti_air_opportunities"], 1)
        self.assertEqual(result["missed_anti_air_opportunities"], 1)

    def test_failed_attempt_and_block_do_not_count_as_misses(self):
        failed = self.jump(anti_air_available=True, anti_air_result="failed")
        blocked = self.jump(outcome="blocked", anti_air_available=True, anti_air_result="none")
        self.assertEqual(failed["scenes"][0]["finding"], "anti_air_attempt_failed")
        self.assertEqual(blocked["scenes"][0]["finding"], "guarded_jump")
        self.assertEqual(failed["missed_anti_air_opportunities"], 0)
        self.assertEqual(blocked["missed_anti_air_opportunities"], 0)

    def test_stopping_the_jump_establishes_an_opportunity(self):
        result = self.jump(outcome="no_hit", anti_air_result="stopped")
        self.assertEqual(result["scenes"][0]["finding"], "anti_air_stopped_jump")
        self.assertEqual(result["confirmed_anti_air_opportunities"], 1)

    def test_unavailable_option_is_excluded(self):
        result = self.jump(anti_air_available=False, anti_air_result="none")
        self.assertEqual(result["scenes"][0]["finding"], "no_anti_air_option")
        self.assertEqual(result["confirmed_anti_air_opportunities"], 0)

    def test_invalid_input_reports_the_scene(self):
        with self.assertRaisesRegex(ValueError, r"scenes\[0\].*anti_air_available"):
            self.jump(anti_air_available="yes")
        with self.assertRaisesRegex(ValueError, r"scenes\[0\].*stopped"):
            self.jump(anti_air_result="stopped")
        with self.assertRaisesRegex(ValueError, r"scenes\[1\].*duplicate"):
            scene = json.loads(EXAMPLES.read_text(encoding="utf-8"))[0]
            analyze_scenes([scene, scene])

    def test_cli_reads_file_and_prints_json(self):
        completed = subprocess.run(
            [sys.executable, "sf6tics.py", str(EXAMPLES)],
            cwd=ROOT, capture_output=True, text=True, check=True,
        )
        self.assertEqual(len(json.loads(completed.stdout)["scenes"]), 4)


if __name__ == "__main__":
    unittest.main()
