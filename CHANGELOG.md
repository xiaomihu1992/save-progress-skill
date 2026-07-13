# Changelog

## 1.2.0 - 2026-07-13

- Added strict content validation so the unfilled template no longer passes.
- Stopped all secret values from appearing in validator output and expanded vendor-prefixed secret detection.
- Added a deterministic, atomic renderer that preserves manual notes exactly.
- Rejected symlinked and out-of-root `CONTINUE.md` targets.
- Added English and Japanese public descriptions and translated READMEs.
- Added standard-library unit tests and GitHub Actions CI.
- Documented `PLUGIN_ROOT` and `CLAUDE_PLUGIN_ROOT` script resolution.

## 1.1.0 - 2026-07-13

- Added native Claude Code standalone Skill support through `~/.claude/skills/` and `.claude/skills/`.
- Added Claude Code plugin manifest and marketplace catalog under `.claude-plugin/`.
- Added `/save-progress` and `/save-progress:save-progress` usage documentation.
- Generalized `SKILL.md` and `CONTINUE.md` for both Codex and Claude Code.
- Added a `CLAUDE.md` session-continuity snippet.
- Kept explicit-only invocation on both platforms.

## 1.0.0 - 2026-07-13

- Initial Codex-compatible `save-progress` Skill.
- Added `CONTINUE.md` template, manual-note preservation, and validation script.
