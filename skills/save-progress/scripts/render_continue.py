#!/usr/bin/env python3
"""Safely write CONTINUE.md while preserving existing manual notes exactly."""

from __future__ import annotations

import argparse
import os
import stat
import sys
import tempfile
from pathlib import Path

from validate_continue import marker_text, safe_checkpoint_path, validate_text


MANUAL_START = marker_text("manual-notes:start")
MANUAL_END = marker_text("manual-notes:end")


class RenderError(RuntimeError):
    """A safe checkpoint render could not be completed."""


def extract_manual_notes(text: str) -> str | None:
    start_count = text.count(MANUAL_START)
    end_count = text.count(MANUAL_END)
    if start_count == 0 and end_count == 0:
        return None
    if start_count != 1 or end_count != 1:
        raise RenderError("Manual-notes markers must each appear exactly once.")
    start = text.index(MANUAL_START) + len(MANUAL_START)
    end = text.index(MANUAL_END)
    if start > end:
        raise RenderError("Manual-notes markers are reversed.")
    return text[start:end]


def merge_manual_notes(existing_text: str | None, candidate_text: str) -> str:
    candidate_notes = extract_manual_notes(candidate_text)
    if candidate_notes is None:
        raise RenderError("Candidate checkpoint is missing the manual-notes block.")
    if existing_text is None:
        return candidate_text

    existing_notes = extract_manual_notes(existing_text)
    if existing_notes is None:
        return candidate_text

    start = candidate_text.index(MANUAL_START) + len(MANUAL_START)
    end = candidate_text.index(MANUAL_END)
    return candidate_text[:start] + existing_notes + candidate_text[end:]


def validation_error_message(errors: list[str]) -> str:
    return "Checkpoint validation failed:\n" + "\n".join(f"- {item}" for item in errors)


def read_utf8_exact(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as stream:
        return stream.read()


def render_checkpoint(candidate: Path, target: Path, project_root: Path) -> None:
    safe_target, path_errors = safe_checkpoint_path(target, project_root)
    if path_errors or safe_target is None:
        raise RenderError("Unsafe checkpoint target:\n" + "\n".join(f"- {item}" for item in path_errors))

    candidate_path = candidate.expanduser().resolve()
    if candidate_path == safe_target.resolve(strict=False):
        raise RenderError("Candidate must be a separate temporary file so existing notes remain recoverable.")
    if not candidate_path.is_file():
        raise RenderError("Candidate checkpoint file was not found.")

    try:
        candidate_text = read_utf8_exact(candidate_path)
        existing_text = read_utf8_exact(safe_target) if safe_target.exists() else None
    except UnicodeError as exc:
        raise RenderError("Checkpoint inputs must be valid UTF-8 text.") from exc
    except OSError as exc:
        raise RenderError("Checkpoint inputs could not be read safely.") from exc

    merged_text = merge_manual_notes(existing_text, candidate_text)
    validation = validate_text(merged_text)
    if validation.errors:
        raise RenderError(validation_error_message(validation.errors))

    existing_mode = stat.S_IMODE(safe_target.stat().st_mode) if safe_target.exists() else 0o644
    temporary_name: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="",
            dir=safe_target.parent,
            prefix=".CONTINUE.md.",
            delete=False,
        ) as temporary:
            temporary.write(merged_text)
            temporary.flush()
            os.fsync(temporary.fileno())
            temporary_name = temporary.name
        os.chmod(temporary_name, existing_mode)
        os.replace(temporary_name, safe_target)
        temporary_name = None
    finally:
        if temporary_name is not None:
            Path(temporary_name).unlink(missing_ok=True)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate and atomically write CONTINUE.md while preserving manual notes."
    )
    parser.add_argument("candidate", help="Path to a newly drafted checkpoint")
    parser.add_argument("target", help="Target CONTINUE.md path")
    parser.add_argument("--project-root", required=True, help="Expected repository or project root")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        render_checkpoint(Path(args.candidate), Path(args.target), Path(args.project_root))
    except RenderError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    print(f"Checkpoint written: {Path(args.target).expanduser().absolute()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
