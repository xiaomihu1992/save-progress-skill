from __future__ import annotations


def valid_checkpoint(*, manual_notes: str = "Keep this note exactly.\n", extra: str = "") -> str:
    return f"""# Project Continuation

<!-- continue:metadata -->
## Snapshot metadata

- Generated: 2026-07-13T22:30:00+08:00
- Created by: Codex
- Repository/project root: /tmp/example
- Working directory: /tmp/example
- Git branch or HEAD state: main
- Current commit: abc1234
- Worktree: primary

<!-- continue:mission -->
## Current mission

### Goal
Finish the checkpoint workflow.

### Deliverable
A validated CONTINUE.md file.

### Success condition
All focused tests pass.

<!-- continue:state -->
## Current state

### Implemented and verified
Validator behavior is covered by tests.

### Implemented but not verified
None.

### Partially completed
None.

### Not started or deferred
None.

<!-- continue:completed -->
## Completed work

- Added deterministic checkpoint validation.

<!-- continue:in-progress -->
## Work in progress

- None.

<!-- continue:blockers -->
## Blockers and unknowns

- None.

<!-- continue:next-actions -->
## Next actions

1. **Run the focused tests**
   - Open/change: tests/
   - Command: python3 -m unittest discover -s tests -v
   - Expected result: All tests pass.
   - Acceptance criterion: Exit status is zero.

<!-- continue:decisions -->
## Key decisions and rationale

- Use only the Python standard library for portability.

<!-- continue:pitfalls -->
## Failed approaches and pitfalls

- None.

<!-- continue:workspace -->
## Workspace and Git state

- git status: clean
- Operations in progress: None.

<!-- continue:verification -->
## Verification evidence

### Passed
- `python3 -m unittest discover -s tests -v`: passed.

### Failed
- None.

### Not run
- Full deployment verification was not run.

<!-- continue:important-files -->
## Important files to read first

- skills/save-progress/SKILL.md

<!-- continue:environment -->
## Environment and setup assumptions

### Required environment variable names
- None.

### Setup/start commands
- None.

### Running services or processes
- None.

<!-- continue:manual-notes:start -->
{manual_notes}<!-- continue:manual-notes:end -->

<!-- continue:resume-prompt -->
## Prompt for the next coding-agent session

> Read CONTINUE.md, re-check the repository state, and start with the first next action.
{extra}"""
