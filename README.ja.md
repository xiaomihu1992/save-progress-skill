# Save Progress Skill

[简体中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

`save-progress` は、チャットの記憶ではなく実際のリポジトリ情報に基づいて、新しい Codex または Claude Code セッションが作業を再開できる検証済み `CONTINUE.md` を作成します。

> チャット履歴ではなく、プロジェクトの状態を保存します。

## 記録する内容

- 現在の目的、成果物、完了条件。
- 実装・検証済み、未検証、作業途中、未着手または延期した項目。
- ブロッカー、不明点、試した方法、その結果。
- コマンド、期待結果、受け入れ条件を含む順序付きの次の作業。
- 判断と理由、失敗例、Git/worktree 状態、検証結果。
- 最初に読むファイル、環境変数名、セットアップ前提、再開用プロンプト。

次の手動メモ領域は更新時も完全に保持されます。

```markdown
<!-- continue:manual-notes:start -->
人が管理するメモ
<!-- continue:manual-notes:end -->
```

保持対象のメモに機密情報の疑いがある場合、レンダラーはファイルを変更せず停止し、手動でのマスキングを求めます。

## 呼び出し方法

- Codex: `$save-progress`
- Claude Code の単独 Skill: `/save-progress`
- Claude Code Plugin: `/save-progress:save-progress`

Codex では `agents/openai.yaml` により自動呼び出しを無効化しています。Claude Code では単独 Skill または Plugin のコマンドを明示的に実行してください。Skill の description でも通常の要約や進捗質問を対象外としています。

## Codex へのインストール

ユーザー単位の Skill:

```bash
git clone https://github.com/xiaomihu1992/save-progress-skill.git
mkdir -p ~/.agents/skills
ln -s "$(pwd)/save-progress-skill/skills/save-progress" ~/.agents/skills/save-progress
```

Plugin marketplace:

```bash
codex plugin marketplace add xiaomihu1992/save-progress-skill
```

`save-progress-marketplace` から `save-progress` をインストールして有効化し、新しいセッションを開始します。

## Claude Code へのインストール

ユーザー単位の Skill:

```bash
git clone https://github.com/xiaomihu1992/save-progress-skill.git
mkdir -p ~/.claude/skills
ln -s "$(pwd)/save-progress-skill/skills/save-progress" ~/.claude/skills/save-progress
```

Plugin marketplace:

```bash
claude plugin marketplace add xiaomihu1992/save-progress-skill
claude plugin install save-progress@save-progress-marketplace
```

## 安全設計

このワークフローは次の処理を行います。

1. 正しいリポジトリまたはプロジェクトルートを確定します。
2. 読み取り専用コマンドで Git、worktree、差分、指示ファイル、検証結果を確認します。
3. OS の一時ディレクトリに候補ファイルを作成します。
4. `render_continue.py` でシンボリックリンクとルート外の出力先を拒否し、手動メモを保持してから `CONTINUE.md` をアトミックに置き換えます。
5. 最終ファイルに対して `validate_continue.py` を独立して実行します。

機密情報の検出結果には種類と行番号だけを表示し、検出した値そのものは一切出力しません。

Codex Plugin では `${PLUGIN_ROOT}/skills/save-progress`、Claude Code Plugin では `${CLAUDE_PLUGIN_ROOT}/skills/save-progress` にスクリプトがあります。

## 手動でのレンダリングと検証

```bash
python3 /path/to/save-progress/scripts/render_continue.py \
  /tmp/temporary-candidate.md \
  /path/to/project/CONTINUE.md \
  --project-root /path/to/project

python3 /path/to/save-progress/scripts/validate_continue.py \
  /path/to/project/CONTINUE.md \
  --project-root /path/to/project
```

## テスト

```bash
python3 -m unittest discover -s tests -v
```

標準ライブラリだけで構成されたテストは、有効なチェックポイント、空テンプレートの拒否、機密情報の検出と非表示、多言語テキスト、手動メモの完全保持、無効な候補、シンボリックリンク、ルート境界、各プラットフォームのバージョン同期を検証します。GitHub Actions でも同じテストを実行します。

## リポジトリ構成

```text
skills/save-progress/
├── SKILL.md
├── agents/openai.yaml
├── assets/CONTINUE.template.md
└── scripts/
    ├── render_continue.py
    └── validate_continue.py
tests/
.codex-plugin/plugin.json
.claude-plugin/plugin.json
```

ライセンス: MIT
