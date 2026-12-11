"""Analyze manually annotated Street Fighter 6 replay scenes."""

import argparse
import json
import sys
from pathlib import Path


SEQUENCES = (
    "jump_in",
    "launch",
    "blocked_ground_fireball_to_rush",
    "blocked_air_fireball_to_ground_attack",
)
HIT_OUTCOMES = ("hit", "counter_hit", "punish_counter")
OUTCOMES = ("unknown", "blocked", "no_hit") + HIT_OUTCOMES
ANTI_AIR_RESULTS = ("unknown", "none", "stopped", "failed")
REQUIRED_FIELDS = {"id", "round", "video_second", "sequence", "outcome"}
JUMP_FIELDS = {"prior_ground_attack", "anti_air_available", "anti_air_result"}


def validate_scene(scene):
    if not isinstance(scene, dict):
        raise ValueError("expected an object")
    missing = REQUIRED_FIELDS - scene.keys()
    if missing:
        raise ValueError(f"missing fields: {', '.join(sorted(missing))}")
    if scene["sequence"] not in SEQUENCES:
        raise ValueError(f"invalid sequence: {scene['sequence']!r}")
    allowed = REQUIRED_FIELDS | JUMP_FIELDS if scene["sequence"] == "jump_in" else REQUIRED_FIELDS
    extra = scene.keys() - allowed
    if extra:
        raise ValueError(f"unexpected fields: {', '.join(sorted(extra))}")
    if not isinstance(scene["id"], str) or not scene["id"].strip():
        raise ValueError("id must be a nonempty string")
    for name, minimum in (("round", 1), ("video_second", 0)):
        value = scene[name]
        if type(value) is not int or value < minimum:
            raise ValueError(f"{name} must be an integer >= {minimum}")
    if scene["outcome"] not in OUTCOMES:
        raise ValueError(f"invalid outcome: {scene['outcome']!r}")
    if type(scene.get("prior_ground_attack", False)) is not bool:
        raise ValueError("prior_ground_attack must be a boolean")
    available = scene.get("anti_air_available")
    if available is not None and type(available) is not bool:
        raise ValueError("anti_air_available must be a boolean or null")
    response = scene.get("anti_air_result", "unknown")
    if response not in ANTI_AIR_RESULTS:
        raise ValueError(f"invalid anti_air_result: {response!r}")
    if response == "stopped" and (available is False or scene["outcome"] in HIT_OUTCOMES):
        raise ValueError("anti_air_result=stopped conflicts with the outcome or availability")


def classify_jump(scene):
    outcome = scene["outcome"]
    response = scene.get("anti_air_result", "unknown")
    available = scene.get("anti_air_available")
    if outcome == "punish_counter" and scene.get("prior_ground_attack"):
        return (
            "ground_move_punished",
            "直前に地上技を出し、相手のジャンプ攻撃がパニッシュカウンターになりました。",
            "同じ間合いで、地上技を振った場合と待った場合を再現して比較してください。",
        )
    if response == "stopped":
        return (
            "anti_air_stopped_jump",
            "対空でジャンプ攻撃を止めました。",
            "機能した技と間合いを記録し、同じ軌道への対応に使ってください。",
        )
    if response == "failed":
        return (
            "anti_air_attempt_failed",
            "対空行動は出ましたが、飛び込みを止められませんでした。",
            "技の選択と入力タイミングを一つずつ変えて、結果を比較してください。",
        )
    if outcome == "blocked":
        return (
            "guarded_jump",
            "ジャンプ攻撃をガードしました。",
            "着地後の攻防も確認して、ガードした後の対応を検討してください。",
        )
    if available is False:
        return (
            "no_anti_air_option",
            "実際の行動と間合いを前提に、成立する対空がないことを確認しました。",
            "飛ばれる前の位置取りや地上技の選び方を見直してください。",
        )
    if available is True and response == "none" and outcome in HIT_OUTCOMES:
        return (
            "missed_anti_air",
            "成立する対空が確認できた場面で、対空行動が出ずジャンプ攻撃を受けました。",
            "同じ距離と軌道で、成立を確認した対空を練習してください。",
        )
    return (
        "needs_confirmation",
        "飛び込みの結果、対空の成立条件、入力のいずれかが未確認です。",
        "入力履歴と行動可能な時点を見直し、同じ間合いで対空が成立するか確かめてください。",
    )


def classify(scene):
    sequence = scene["sequence"]
    if sequence == "jump_in":
        return classify_jump(scene)
    if sequence == "launch":
        return (
            "excluded_launch",
            "相手はザンギエフの攻撃を受けて浮きました。",
            "相手の飛び込みとして集計する必要はありません。",
        )
    if sequence == "blocked_ground_fireball_to_rush":
        return (
            "fireball_rush_pressure",
            "地上弾をガードした後、相手がドライブラッシュで接近しました。",
            "ラッシュに割り込める間があったか、密着後にどの入力が出たかを確認してください。",
        )
    return (
        "air_fireball_followup",
        "空中弾をガードした後、相手が着地して地上攻撃を出しました。",
        "空中弾への対応と着地後の対応を分け、後者で行動可能だった時点を確認してください。",
    )


def analyze_scenes(scenes):
    if not isinstance(scenes, list):
        raise ValueError("expected a JSON array of scenes")
    seen = set()
    results = []
    for index, scene in enumerate(scenes):
        try:
            validate_scene(scene)
            if scene["id"] in seen:
                raise ValueError(f"duplicate id: {scene['id']!r}")
        except ValueError as error:
            raise ValueError(f"scenes[{index}]: {error}") from error

        seen.add(scene["id"])
        finding, evidence, practice = classify(scene)
        opportunity = scene["sequence"] == "jump_in" and (
            scene.get("anti_air_available") is True or finding == "anti_air_stopped_jump"
        )
        results.append({
            "observation": dict(scene),
            "finding": finding,
            "evidence": evidence,
            "practice": practice,
            "confirmed_anti_air_opportunity": opportunity,
        })

    return {
        "scenes": results,
        "confirmed_anti_air_opportunities": sum(
            item["confirmed_anti_air_opportunity"] for item in results
        ),
        "missed_anti_air_opportunities": sum(
            item["finding"] == "missed_anti_air" for item in results
        ),
    }


def main():
    parser = argparse.ArgumentParser(description="モダンのザンギエフのリプレイ場面を判定します。")
    parser.add_argument("scenes", type=Path, help="観察した場面を記録したJSONファイル")
    args = parser.parse_args()
    try:
        scenes = json.loads(args.scenes.read_text(encoding="utf-8"))
        result = analyze_scenes(scenes)
    except (OSError, ValueError) as error:
        parser.exit(1, f"sf6tics: {error}\n")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
