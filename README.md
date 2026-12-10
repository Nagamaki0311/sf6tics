# sf6tics

Street Fighter 6のリプレイで観察した場面から、改善の根拠と練習案を返すツールです。初版はモダンのザンギエフを対象に、手入力した場面をローカルで分析します。

## Webアプリを開く

Python 3.9以降で次を実行し、同じPCのブラウザで http://127.0.0.1:8765 を開きます。Windowsで `python3` が使えない場合は `py -3 web_app.py` を実行してください。

```sh
python3 web_app.py
```

- **対戦分析**では、場面をフォームで追加し、判定・根拠・練習案を確認できます。記録はブラウザに残り、JSONで書き出し・追記できます。
- **技データ**では、キャラクター・技名・入力・種類・発生で検索できます。技名を押すと、ダメージ、全体フレーム、無敵、アーマー、距離など収録済みの項目を表示します。ガード時がマイナスの技は、発生だけで絞ったザンギエフの反撃検討候補を表示できます。間合い、キャンセル、モダンでの使用可否は別途確認してください。

同じPCで分析し、入力内容や技の検索を外部サービスへ送信しません。データは2026年11月1日生成の上流スナップショットで、技ごとの元資料の取得日は異なります。適用されるゲームの版番号は未特定です。[技データの出典とライセンス](data/NOTICE.md)

### コマンドで分析する

```sh
python3 sf6tics.py examples/scenes.json
```

[サンプル](examples/scenes.json)の時刻は例示用です。集計は入力した場面が対象なので、対戦全体の発生率を求める場合は成功やガードも含めて対象場面を記録してください。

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

## 技データの更新

公開されている [SF6 Sensei](https://github.com/RyoSogawa/sf6-sensei) をローカルにチェックアウトし、確認したリビジョンを選んでからルートで実行します。

```sh
python3 scripts/import_frames.py /path/to/sf6-sensei
```

取り込み直後に件数、元コミット、生成日、主要な技の値を比較し、テストを実行します。更新した収録元の表記は [NOTICE](data/NOTICE.md) と本READMEにも反映してください。

## 検証

```sh
python3 scripts/verify_template.py
python3 -m unittest discover -s tests
```

同じコマンドを [GitHub Actions](.github/workflows/verify.yml) でも実行します。作業方針は [AGENTS.md](AGENTS.md) を参照してください。
