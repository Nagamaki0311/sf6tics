"""Reproducible drills for observed replay situations."""

from frame_data import move_index


# Reference IDs identify a snapshot variant. They do not establish control-mode availability.
ANTI_AIR = {
    "zangief": (
        "ダブルラリアットで届く間合いを測る",
        "相手が跳んだ位置と、正面に残る軌道かを先に見る。",
        "正面の飛びをダブルラリアットで試す。ほぼ真上やめくりになる距離は別の録画にし、ガードした場合と比較する。",
        "zangief__ppp",
    ),
    "dhalsim": (
        "近い飛びと先端からの飛びを見分ける",
        "長い地上技を振った直後か、待って対空を選べたかを区別する。",
        "近めで正面から来る飛びはヨガアッパーカットを候補にする。開始位置を少しずらし、空振りや相打ちが出た距離を分けて記録する。",
        "dhalsim__4mp",
    ),
    "ryu": (
        "昇龍拳を出す位置と入力をそろえる",
        "相手が跳んだときに自分が地上で自由に動けるかを先に見る。",
        "昇龍拳を候補にして、同じ飛びを左右から再生する。逆側で失敗した場合は入力履歴で方向を確認する。",
        "ryu__623mp",
    ),
    "dee_jay": (
        "下溜めの有無を見分ける",
        "相手が飛ぶ前から下溜めがあったかを入力履歴で確認する。",
        "下溜めを維持した状態でジャックナイフマキシマムを試す。その後、前歩き直後からの飛びも録画し、間に合わない条件を確認する。",
        "dee_jay__[2]8hk",
    ),
}

DEFAULT_ANTI_AIR = (
    "相手の軌道に合う対空を見つける",
    "反応できる時点で地上の行動を終えていたかを確認する。",
    "選んだキャラの対空候補を一つ試す。同じ距離でも正面とめくりは分け、空振りや相打ちは記録する。",
    None,
)

AIR_FINDINGS = {
    "ground_move_punished", "anti_air_stopped_jump", "anti_air_attempt_failed",
    "guarded_jump", "no_anti_air_option", "missed_anti_air", "needs_confirmation",
}
PRIORITY_FINDINGS = {
    "ground_move_punished", "missed_anti_air", "anti_air_attempt_failed", "punish_timing",
    "punish_range", "wakeup_hit", "conversion_dropped",
}
MODE_CHECK = {
    "modern": "モダンの入力で出る技をトレモで確認する。簡易入力と手動入力は別に記録する。",
    "classic": "クラシックの入力表示を見て、左右で方向を取り違えていないか確認する。",
    "unknown": "リプレイと同じ操作タイプを選び、技が出る入力を確認する。",
}

PUNISH_MOVES = {
    "zangief": ("しゃがみ弱K", "zangief__2lk"),
    "dhalsim": ("立ち弱P", "dhalsim__5lp"),
    "ryu": ("しゃがみ弱P", "ryu__2lp"),
    "dee_jay": ("立ち弱P", "dee_jay__5lp"),
}
CONVERSION_MOVES = {
    "zangief": ("しゃがみ中P", "zangief__2mp"),
    "dhalsim": ("しゃがみ弱P", "dhalsim__2lp"),
    "ryu": ("しゃがみ中P", "ryu__2mp"),
    "dee_jay": ("立ち弱P", "dee_jay__5lp"),
}

PRESSURE = {
    "fireball_rush_pressure": (
        "弾ガード後の動き始めを確認する",
        "弾を防いで動けるようになる時点と、ラッシュの攻撃が届く時点を確認する。",
        "ダミーに地上弾→ラッシュ攻撃と、地上弾→様子見の2通りを録画する。",
        "まずガードを継続する。余裕が見つかった距離だけ短いけん制を試し、弾だけの録画では技を出さない。",
    ),
    "air_fireball_followup": (
        "空中弾と着地後の攻撃を見分ける",
        "空中弾の処理直後にボタンを押して、着地後の地上攻撃に負けていないかを見る。",
        "同じ距離で空中弾→着地攻撃と、空中弾→様子見を録画する。",
        "弾を防ぎ、着地後もいったんガードする。着地後に行動可能な間が確認できた録画だけで反撃を試す。",
    ),
}
WAKEUP_FOCUS = {
    "attack": "起き上がりに押した技が発生する前に、相手の打撃が重なったかを見る。",
    "throw_tech": "投げ抜けを入力した時点で、相手が投げ間合いに残っていたかを見る。",
    "jump": "ジャンプが出る前に打撃を受けたか、先に自分が空中にいたかを見る。",
    "reversal": "リバーサル表示と必要なゲージを確認し、入力が出たかを確かめる。",
    "guard": "ガード方向、立ち・しゃがみの切り替え、投げの有無を確認する。",
}


def frame_context(scene):
    move_id = scene.get("opponent_move")
    if not move_id:
        return None
    move = move_index().get(move_id)
    if move is None or not move_id.startswith(scene.get("opponent_character", "") + "__"):
        raise ValueError("opponent_move must belong to opponent_character")
    on_block = move["onBlock"]
    return {
        "name": move["name"], "on_block": on_block,
        "startup_ceiling": -on_block if type(on_block) is int and on_block < 0 else None,
        "input": move["input"]["numpad"],
    }


def build_drill(scene, finding, controls, frames):
    if finding == "excluded_launch":
        return None
    reference = None
    character = scene.get("player_character", "zangief")
    if finding in AIR_FINDINGS:
        title, focus, compare, reference = ANTI_AIR.get(character, DEFAULT_ANTI_AIR)
        steps = ["リプレイと同じ間合いに立ち、ダミーに前ジャンプ攻撃を録画する。", compare, MODE_CHECK[controls]]
        goal = "前ジャンプと地上待機を混ぜて各10回。飛びは8回以上止め、待機への空振りは2回以下を目安にする。"
        if finding == "ground_move_punished":
            title = "地上技の硬直と待った場合を比較する"
            focus = "ジャンプ攻撃が届く間合いで、その地上技を振ると次の行動が間に合うかを見る。"
            steps.insert(1, "同じ飛びに対し、リプレイと同じ地上技を振る場合と待つ場合を各5回試す。")
            goal = "各5回の被弾数と、待った側で通った対空を記録する。"
        elif finding in {"needs_confirmation", "no_anti_air_option"}:
            title = "対空が成立する条件を確かめる"
            goal = "同じ条件での迎撃とガードを各5回試し、成立した条件と判定保留の条件を記録する。"
        elif finding == "anti_air_attempt_failed":
            steps.insert(1, "入力表示で技が出た時点を見て、早めに出す条件と技を替える条件を別々に比較する。")
    elif finding in PRESSURE:
        title, focus, setup, compare = PRESSURE[finding]
        steps = [setup, compare]
        goal = "各録画を5回ずつ再生し、被弾、ガード、割り込み成功を分けて記録する。"
    elif finding.startswith("punish_"):
        title = "ガード後の反撃を間合い別に確認する"
        focus = "技の届く距離と、ガード硬直が解けて入力できる時点を確認する。"
        if finding == "punish_timing":
            focus = "ガード後に入力が遅れた理由を見て、最速で技が出る入力のタイミングをそろえる。"
        steps = ["ダミーに相手の技→ガードを録画し、リプレイと同じ間合いでガードする。"]
        if frames and frames["startup_ceiling"]:
            steps.append(f"発生{frames['startup_ceiling']}F以下の技から、同じ距離で届く候補を一つ選ぶ。")
        else:
            steps.append("フレームメーターで有利な時間があるか確認し、届く候補を一つ試す。")
        tool = PUNISH_MOVES.get(character)
        if tool and frames and frames["startup_ceiling"]:
            name, move_id = tool
            startup = move_index().get(move_id, {}).get("startup")
            if type(startup) is int and startup <= frames["startup_ceiling"]:
                reference = move_id
                steps.append(f"候補の{name}は資料上{startup}F。同じ操作タイプで出せるか、先端まで届くかを試す。")
        steps.append("フレームメーターと反撃表示を確認し、失敗したら入力時点と距離のどちらか一つだけ変える。")
        goal = "近めと先端から各5回。反撃が成立したかを表示で確認し、成立する間合いをメモする。"
    elif finding.startswith("wakeup_"):
        title = "起き上がり直後の選択を比較する"
        focus = WAKEUP_FOCUS.get(scene.get("response"), "相手の重ねと、入力が通る時間帯を確認する。")
        steps = [
            "同じダウンから、相手の打撃重ねと投げの2通りを録画する。",
            "リプレイで選んだ行動とガード継続を比較し、打撃・投げごとに何を受けたか数える。",
        ]
        goal = "それぞれ5回試し、被弾を避けられた条件と、選択を変える必要がある条件を記録する。"
    else:
        title = "ヒット確認から短いルートに切り替える"
        focus = "最初の攻撃が当たった時点と、次の入力を受け付ける時点を確認する。"
        steps = [
            "ダミーのガードをランダムにし、リプレイと同じ始動技を使う。",
            "ヒット時に出せる短いルートを1つ決める。ガード時は練習中の追撃を止める。",
        ]
        tool = CONVERSION_MOVES.get(character)
        if tool:
            name, reference = tool
            steps.append(f"元の始動が難しい場合の比較には{name}を使う。{MODE_CHECK[controls]}")
        goal = "ヒット10回中8回以上完走し、ガード時の追撃入力は10回中2回以下を目安にする。"

    spacing = scene.get("spacing")
    if spacing in {"close", "mid", "far"}:
        distance = {"close": "近め", "mid": "中間", "far": "遠め"}[spacing]
        steps.insert(1, f"{distance}の開始位置を固定し、立ち位置を変えた試行は結果を分けて記録する。")
    if scene.get("position") == "corner":
        steps.insert(1, "画面端を背負った位置で再現する。中央で試した結果と混ぜない。")

    return {"title": title, "focus": focus, "steps": steps, "goal": goal,
            "reference": reference}


def annotate_priorities(results):
    groups = {}
    for record in results:
        finding = record["finding"]
        if finding not in PRIORITY_FINDINGS:
            continue
        scene = record["observation"]
        groups_by_finding = groups.setdefault(record["player_character"], {})
        response = scene.get("response", "unknown") if finding == "wakeup_hit" else ""
        group = groups_by_finding.setdefault(
            (finding, response), {"finding": finding, "drill": record["drill"], "scene_ids": [], "matches": set()}
        )
        group["scene_ids"].append(scene["id"])
        if scene.get("match_id"):
            group["matches"].add(scene["match_id"])
    return {
        fighter: sorted(
            [{**group, "observations": len(group["scene_ids"]), "matches": len(group["matches"])}
             for group in findings.values()],
            key=lambda item: (-item["observations"], -item["matches"], item["finding"]),
        )
        for fighter, findings in groups.items()
    }
