# sf6tics

Street Fighter 6のリプレイで観察した場面から、改善の根拠と練習案を返すツールです。初版はモダンのザンギエフを対象に、手入力した場面をローカルで分析します。

## 実行

Python 3の標準ライブラリだけで実行できます。[匿名のサンプル](examples/scenes.json)には、地上技への飛び込み、打ち上げ、地上弾からのラッシュ、空中弾からの地上攻撃を入れています。時刻はサンプル用の値です。

```sh
python3 sf6tics.py examples/scenes.json
```

結果はJSONです。場面ごとに観測内容、判定、根拠、次に試す行動を返します。集計は入力した場面が対象です。対戦全体の発生率を求める場合は、成功やガードも含めて対象場面をすべて記録してください。

## 場面の入力

サンプルをコピーし、観察した場面をJSON配列に記録します。各場面の `id` は重複させず、`round` は1から始まるラウンド番号、`video_second` は動画先頭からの整数秒です。

| `sequence` | 記録する場面 |
| --- | --- |
| `jump_in` | 相手が自分で跳んで攻めてきた |
| `launch` | 相手がザンギエフの攻撃で浮いた |
| `blocked_ground_fireball_to_rush` | 地上弾をガードし、相手がドライブラッシュで接近した |
| `blocked_air_fireball_to_ground_attack` | 空中弾をガードし、相手が着地後に地上攻撃を出した |

`outcome` には、ジャンプ攻撃や弾の後に続いた攻撃の結果を記録します。値は `hit`（通常ヒット）、`counter_hit`、`punish_counter`、`blocked`（ガード）、`no_hit`（ヒットなし）、`unknown`（不明）です。打ち上げでは `unknown` を使えます。

`jump_in` には次の観察項目も指定できます。

| 項目 | 値 |
| --- | --- |
| `prior_ground_attack` | 直前に出した地上技を確認した場合に `true` |
| `anti_air_available` | 当時の行動可能な時間、間合い、軌道で成立する対空を確認できたら `true`、成立する対空がなければ `false`、未確認は `null` または省略 |
| `anti_air_result` | 対空で迎撃し被弾を防いだ場合は `stopped`、対空したが空振り・相打ちなどで止められなかった場合は `failed`、対空行動が出なかったと確認した場合は `none`、入力を確認できない場合は `unknown` または省略 |

対空ミスは、成立する対空が確認でき、対空行動が出ずに被弾した場合に数えます。地上技直後の飛び込みがパニッシュカウンターになった場合は、その地上技の選択を優先して見直します。

## 検証

```sh
python3 scripts/verify_template.py
python3 -m unittest discover -s tests
```

同じコマンドを [GitHub Actions](.github/workflows/verify.yml) でも実行します。作業方針は [AGENTS.md](AGENTS.md) を参照してください。
