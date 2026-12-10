# サブエージェントの進捗表示

Claude Codeでサブエージェントを使用したとき、進捗をエージェントパネルに日本語で表示します。[設定](../.claude/settings.json) の `subagentStatusLine` が [スクリプト](../.claude/statusline-subagent.sh) を呼び出します。Bashとjqを使用し、追加のモデル呼び出しは発生しません。

スクリプトは更新ごとに `tasks` 配列を含むJSONを受け取り、タスクごとの `id` と `content` を1行ずつJSONで返します。未知の種別は共通の説明を表示します。説明の抜粋はjqで処理し、UTF-8の文字が途中で切れないようにしています。

[Claude Codeの公式ドキュメント](https://code.claude.com/docs/en/statusline#subagent-status-lines)
