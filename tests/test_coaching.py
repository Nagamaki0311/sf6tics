import unittest

from coaching import ANTI_AIR, CONVERSION_MOVES, PUNISH_MOVES
from frame_data import move_index
from sf6tics import analyze_scenes


def scene(**values):
    return {
        "id": "a", "round": 1, "video_second": 20,
        "sequence": "jump_in", "outcome": "hit",
        "anti_air_available": True, "anti_air_result": "none",
        **values,
    }


class CoachingTests(unittest.TestCase):
    def test_distinct_character_drills_and_legacy_default(self):
        cases = [
            ({}, "ラリアット"),
            ({"player_character": "dhalsim"}, "ヨガアッパーカット"),
            ({"player_character": "ryu", "controls": "modern"}, "昇龍拳"),
            ({"player_character": "dee_jay"}, "溜め"),
        ]
        for options, expected in cases:
            with self.subTest(options=options):
                record = analyze_scenes([scene(**options)])["scenes"][0]
                self.assertIn(expected, " ".join(record["drill"]["steps"]))
                self.assertEqual(record["finding"], "missed_anti_air")
                self.assertIsNotNone(record["drill"]["reference"])

    def test_unsupported_character_profile_uses_common_drill(self):
        record = analyze_scenes([scene(player_character="luke")])["scenes"][0]
        self.assertEqual(record["player_character"], "luke")
        self.assertIsNone(record["drill"]["reference"])
        self.assertNotIn("ラリアット", str(record["drill"]))

    def test_unverified_and_separate_characters_do_not_inflate_priorities(self):
        result = analyze_scenes([
            scene(match_id="first"),
            scene(id="b", match_id="second", anti_air_available=None),
            scene(id="c", match_id="first"),
            scene(id="d", match_id="second", player_character="ryu"),
            scene(id="e", match_id="second"),
        ])
        self.assertEqual(result["priorities"]["zangief"][0]["observations"], 3)
        self.assertEqual(result["priorities"]["zangief"][0]["matches"], 2)
        self.assertEqual(result["priorities"]["ryu"][0]["observations"], 1)
        self.assertEqual(result["scenes"][1]["finding"], "needs_confirmation")

    def test_blocked_move_reference_and_spacing(self):
        data = {
            "id": "p", "round": 2, "video_second": 28, "sequence": "blocked_move",
            "outcome": "blocked", "opponent_character": "ryu",
            "opponent_move": "ryu__623lp", "response": "out_of_range", "spacing": "far",
        }
        record = analyze_scenes([data])["scenes"][0]
        self.assertEqual(record["finding"], "punish_range")
        self.assertEqual(record["frame_context"]["startup_ceiling"], 23)
        self.assertIn("距離", record["drill"]["focus"])
        with self.assertRaisesRegex(ValueError, "opponent_move"):
            analyze_scenes([{**data, "opponent_character": "ken"}])

    def test_unverified_punish_is_a_review(self):
        data = {
            "id": "p", "round": 1, "video_second": 0,
            "sequence": "blocked_move", "outcome": "blocked",
            "response": "not_attempted",
        }
        result = analyze_scenes([data])
        self.assertEqual(result["scenes"][0]["finding"], "punish_review")
        self.assertEqual(result["priorities"], {})

    def test_conversion_requires_observed_hit_and_dropped_route(self):
        data = {
            "id": "c", "round": 1, "video_second": 0,
            "sequence": "hit_conversion", "outcome": "hit", "response": "dropped",
        }
        self.assertEqual(analyze_scenes([data])["scenes"][0]["finding"], "conversion_dropped")
        self.assertEqual(analyze_scenes([{**data, "outcome": "blocked"}])["scenes"][0]["finding"], "conversion_review")

    def test_wakeup_drills_are_grouped_by_observed_action(self):
        wakeup = {
            "id": "wake-a", "round": 1, "video_second": 0,
            "sequence": "wakeup_pressure", "outcome": "hit", "response": "throw_tech",
        }
        other = {**wakeup, "id": "wake-b", "response": "reversal"}
        results = analyze_scenes([wakeup, other])
        priorities = results["priorities"]["zangief"]
        self.assertEqual([item["observations"] for item in priorities], [1, 1])
        self.assertIn("投げ抜け", priorities[0]["drill"]["focus"])
        self.assertIn("リバーサル", priorities[1]["drill"]["focus"])

    def test_profile_references_resolve_in_the_frame_catalog(self):
        for group in (ANTI_AIR, PUNISH_MOVES, CONVERSION_MOVES):
            for fighter, entry in group.items():
                self.assertTrue(entry[-1].startswith(fighter + "__"))
                self.assertIn(entry[-1], move_index())

    def test_legacy_ground_punish_does_not_turn_into_anti_air_miss(self):
        result = analyze_scenes([scene(outcome="punish_counter", prior_ground_attack=True)])
        self.assertEqual(result["scenes"][0]["finding"], "ground_move_punished")
        self.assertEqual(result["missed_anti_air_opportunities"], 0)
