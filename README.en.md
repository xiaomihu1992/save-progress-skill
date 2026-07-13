# Save Progress Skill

[简体中文](README.md) | [English](README.en.md) | [日本語](README.ja.md)

`save-progress` creates a verified `CONTINUE.md` checkpoint that lets a fresh Codex or Claude Code session resume work from repository evidence instead of chat memory.

> Save the project state, not the chat transcript.

## What it records

- The active mission, deliverable, and success condition.
- Implemented and verified, implemented but unverified, partial, and deferred work.
- Blockers, unknowns, attempted approaches, and evidence.
- Ordered next actions with commands, expected results, and acceptance criteria.
- Decisions, pitfalls, Git/worktree state, and verification results.
- Important files, environment variable names, setup assumptions, and a copy-ready resume prompt.

Text inside the manual-notes block is preserved exactly across refreshes:

```markdown
<!-- continue:manual-notes:start -->
Human-maintained notes
<!-- continue:manual-notes:end -->
```

If preserved notes appear to contain a secret, the renderer refuses to overwrite the file and asks for manual redaction.

## Invocation

- Codex: `$save-progress`
- Claude Code standalone skill: `/save-progress`
- Claude Code plugin: `/save-progress:save-progress`

Codex disables implicit invocation through `agents/openai.yaml`. Claude Code users should explicitly run the standalone or plugin command; the skill description also excludes ordinary summaries and status questions.

## Codex installation

Standalone user skill:

```bash
git clone https://github.com/xiaomihu1992/save-progress-skill.git
mkdir -p ~/.agents/skills
ln -s "$(pwd)/save-progress-skill/skills/save-progress" ~/.agents/skills/save-progress
```

Plugin marketplace:

```bash
codex plugin marketplace add xiaomihu1992/save-progress-skill
```

Install and enable `save-progress` from `save-progress-marketplace`, then start a new session.

## Claude Code installation

Standalone user skill:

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

## Safety model

The workflow:

1. Resolves the exact repository or project root and rejects nested/sibling confusion.
2. Inspects real Git, worktree, diff, instruction, and verification evidence with read-only commands.
3. Drafts a candidate checkpoint in the operating-system temporary directory.
4. Uses `render_continue.py` to reject symlinked or out-of-root targets, preserve manual notes, validate the candidate, and atomically replace `CONTINUE.md`.
5. Runs `validate_continue.py` independently on the final file.

Secret findings report only the category and line number. Matched values are never printed.

For Codex plugins, scripts are under `${PLUGIN_ROOT}/skills/save-progress`. For Claude Code plugins, use `${CLAUDE_PLUGIN_ROOT}/skills/save-progress`.

## Manual rendering and validation

```bash
python3 /path/to/save-progress/scripts/render_continue.py \
  /tmp/temporary-candidate.md \
  /path/to/project/CONTINUE.md \
  --project-root /path/to/project

python3 /path/to/save-progress/scripts/validate_continue.py \
  /path/to/project/CONTINUE.md \
  --project-root /path/to/project
```

## Tests

```bash
python3 -m unittest discover -s tests -v
```

The standard-library test suite covers valid and empty checkpoints, secret detection and non-disclosure, multilingual content, exact manual-note preservation, invalid candidates, symlinks, root-boundary enforcement, and cross-platform version metadata. GitHub Actions runs the same suite on pushes and pull requests.

## Repository structure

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

License: MIT
