#!/usr/bin/env python3
"""Validate the structure, content, path safety, and secrets in CONTINUE.md."""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path


REQUIRED_MARKERS = [
    "metadata",
    "mission",
    "state",
    "completed",
    "in-progress",
    "blockers",
    "next-actions",
    "decisions",
    "pitfalls",
    "workspace",
    "verification",
    "important-files",
    "environment",
    "manual-notes:start",
    "manual-notes:end",
    "resume-prompt",
]

CONTENT_MARKERS = [
    "metadata",
    "mission",
    "state",
    "completed",
    "in-progress",
    "blockers",
    "next-actions",
    "decisions",
    "pitfalls",
    "workspace",
    "verification",
    "important-files",
    "environment",
    "resume-prompt",
]

SECTION_NAMES = {
    "metadata": "Snapshot metadata",
    "mission": "Current mission",
    "state": "Current state",
    "completed": "Completed work",
    "in-progress": "Work in progress",
    "blockers": "Blockers and unknowns",
    "next-actions": "Next actions",
    "decisions": "Key decisions and rationale",
    "pitfalls": "Failed approaches and pitfalls",
    "workspace": "Workspace and Git state",
    "verification": "Verification evidence",
    "important-files": "Important files to read first",
    "environment": "Environment and setup assumptions",
    "resume-prompt": "Prompt for the next coding-agent session",
}

REQUIRED_METADATA_FIELDS = [
    "Generated",
    "Created by",
    "Repository/project root",
    "Working directory",
    "Git branch or HEAD state",
    "Current commit",
    "Worktree",
]

REQUIRED_SUBSECTIONS = {
    "mission": ["Goal", "Deliverable", "Success condition"],
    "state": [
        "Implemented and verified",
        "Implemented but not verified",
        "Partially completed",
        "Not started or deferred",
    ],
    "verification": ["Passed", "Failed", "Not run"],
    "environment": [
        "Required environment variable names",
        "Setup/start commands",
        "Running services or processes",
    ],
}

REQUIRED_NEXT_ACTION_FIELDS = [
    "Open/change",
    "Command",
    "Expected result",
    "Acceptance criterion",
]

PLACEHOLDER_PATTERNS = [
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"<fill(?:[- ]?me)?[^>]*>", re.IGNORECASE),
]

SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    "Anthropic-style key": re.compile(r"\bsk-ant-[A-Za-z0-9_-]{12,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "AWS access key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "Slack token": re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
    "npm token": re.compile(r"\bnpm_[A-Za-z0-9]{20,}\b"),
    "Google API key": re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"),
    "JWT": re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"),
    "Bearer token": re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}\b", re.IGNORECASE),
    "Private key": re.compile(
        r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |ENCRYPTED )?PRIVATE KEY-----"
    ),
    "assigned secret": re.compile(
        r"(?im)^\s*(?:export\s+)?"
        r"[A-Z0-9_]*(?:PASSWORD|PASSWD|PWD|TOKEN|SECRET|API[_-]?KEY|APIKEY|ACCESS[_-]?KEY|PRIVATE[_-]?KEY)"
        r"[A-Z0-9_]*\s*[:=]\s*"
        r"(?![\"']?(?:<redacted>|redacted|unknown|none|null)[\"']?\s*$)"
        r"[^\s#]{6,}"
    ),
    "credential URL": re.compile(r"https?://[^\s/@:]+:[^\s/@]+@", re.IGNORECASE),
}


@dataclass
class ValidationResult:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate a CONTINUE.md checkpoint without echoing detected secrets."
    )
    parser.add_argument("path", nargs="?", default="CONTINUE.md", help="Path to CONTINUE.md")
    parser.add_argument(
        "--project-root",
        help="Expected project root. Defaults to the checkpoint's parent directory.",
    )
    return parser.parse_args()


def marker_text(marker: str) -> str:
    return f"<!-- continue:{marker} -->"


def marker_position(text: str, marker: str) -> int:
    return text.find(marker_text(marker))


def line_number(text: str, position: int) -> int:
    return text.count("\n", 0, position) + 1


def section_blocks(text: str) -> dict[str, str]:
    positions = [(marker, marker_position(text, marker)) for marker in REQUIRED_MARKERS]
    if any(position < 0 for _, position in positions):
        return {}
    ordered = sorted(positions, key=lambda item: item[1])
    blocks: dict[str, str] = {}
    for index, (marker, position) in enumerate(ordered):
        start = position + len(marker_text(marker))
        end = ordered[index + 1][1] if index + 1 < len(ordered) else len(text)
        blocks[marker] = text[start:end]
    return blocks


def is_meaningful_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or stripped.startswith(("#", "<!--", "```")):
        return False
    if re.fullmatch(r"[-*]\s+[^:]+:\s*", stripped):
        return False
    if re.fullmatch(r"\d+\.\s+\*\*[^*]+\*\*\s*", stripped):
        return False
    return True


def has_meaningful_content(block: str) -> bool:
    return any(is_meaningful_line(line) for line in block.splitlines())


def subsection_content(block: str, heading: str) -> str | None:
    match = re.search(
        rf"(?ms)^###\s+{re.escape(heading)}\s*$\n(.*?)(?=^###\s+|\Z)", block
    )
    return match.group(1) if match else None


def field_value(block: str, field_name: str) -> str | None:
    match = re.search(
        rf"(?im)^\s*[-*]\s+{re.escape(field_name)}:\s*(.*?)\s*$", block
    )
    if not match:
        return None
    value = match.group(1).strip()
    return value or None


def first_action_block(block: str) -> str | None:
    match = re.search(r"(?ms)^\s*1\.\s+.*?(?=^\s*2\.\s+|\Z)", block)
    return match.group(0) if match else None


def validate_structure(text: str, result: ValidationResult) -> dict[str, str]:
    positions: list[tuple[str, int]] = []
    for marker in REQUIRED_MARKERS:
        needle = marker_text(marker)
        count = text.count(needle)
        if count == 0:
            result.errors.append(f"Missing required marker: {needle}")
        elif count > 1:
            result.errors.append(f"Marker appears {count} times: {needle}")
        else:
            positions.append((marker, marker_position(text, marker)))

    if len(positions) != len(REQUIRED_MARKERS):
        return {}

    actual_order = [marker for marker, _ in sorted(positions, key=lambda item: item[1])]
    if actual_order != REQUIRED_MARKERS:
        result.errors.append("Required markers are not in the expected order.")
        return {}

    return section_blocks(text)


def validate_required_content(blocks: dict[str, str], result: ValidationResult) -> None:
    if not blocks:
        return

    for marker in CONTENT_MARKERS:
        if not has_meaningful_content(blocks[marker]):
            result.errors.append(f"Section has no meaningful content: {SECTION_NAMES[marker]}")

    metadata = blocks["metadata"]
    for field_name in REQUIRED_METADATA_FIELDS:
        if field_value(metadata, field_name) is None:
            result.errors.append(f"Snapshot metadata field is missing or empty: {field_name}")

    generated = field_value(metadata, "Generated")
    if generated and not re.search(r"(?:Z|UTC|[+-]\d{2}:?\d{2})\b", generated, re.IGNORECASE):
        result.errors.append("Generated timestamp must include an explicit timezone.")

    for marker, headings in REQUIRED_SUBSECTIONS.items():
        for heading in headings:
            content = subsection_content(blocks[marker], heading)
            if content is None or not has_meaningful_content(content):
                result.errors.append(
                    f"Subsection is missing or empty in {SECTION_NAMES[marker]}: {heading}"
                )

    action = first_action_block(blocks["next-actions"])
    if action is None:
        result.errors.append("Next actions must contain a numbered first action.")
        action = ""
    for field_name in REQUIRED_NEXT_ACTION_FIELDS:
        if field_value(action, field_name) is None:
            result.errors.append(f"First next action field is missing or empty: {field_name}")

    workspace = blocks["workspace"].lower()
    if "git status" not in workspace and "git metadata is unavailable" not in workspace:
        result.errors.append(
            "Workspace section must include `git status` evidence or state that Git metadata is unavailable."
        )


def validate_placeholders(text: str, result: ValidationResult) -> None:
    for pattern in PLACEHOLDER_PATTERNS:
        match = pattern.search(text)
        if match:
            result.warnings.append(
                f"Possible unfinished placeholder on line {line_number(text, match.start())}."
            )


def validate_secrets(text: str, result: ValidationResult) -> None:
    seen: set[tuple[str, int]] = set()
    for label, pattern in SECRET_PATTERNS.items():
        for match in pattern.finditer(text):
            line = line_number(text, match.start())
            key = (label, line)
            if key not in seen:
                result.errors.append(f"Possible {label} detected on line {line}; value not displayed.")
                seen.add(key)


def validate_text(text: str) -> ValidationResult:
    result = ValidationResult()
    if len(text.strip()) < 500:
        result.warnings.append(
            "The checkpoint is unusually short; verify that it contains enough context."
        )
    blocks = validate_structure(text, result)
    validate_required_content(blocks, result)
    validate_placeholders(text, result)
    validate_secrets(text, result)
    return result


def safe_checkpoint_path(path: Path, project_root: Path | None = None) -> tuple[Path | None, list[str]]:
    errors: list[str] = []
    lexical_path = path.expanduser().absolute()
    root = (project_root or lexical_path.parent).expanduser().resolve()

    if lexical_path.name != "CONTINUE.md":
        errors.append("Checkpoint file must be named CONTINUE.md.")
    if lexical_path.is_symlink():
        errors.append("CONTINUE.md must not be a symbolic link.")

    resolved_path = lexical_path.resolve(strict=False)
    if resolved_path.parent != root:
        errors.append("CONTINUE.md must be located directly in the declared project root.")

    return (None if errors else lexical_path), errors


def validate_file(path: Path, project_root: Path | None = None) -> ValidationResult:
    safe_path, path_errors = safe_checkpoint_path(path, project_root)
    result = ValidationResult(errors=path_errors)
    if safe_path is None:
        return result
    if not safe_path.is_file():
        result.errors.append(f"Checkpoint file not found: {safe_path}")
        return result
    try:
        text = safe_path.read_text(encoding="utf-8")
    except UnicodeError:
        result.errors.append("CONTINUE.md must be valid UTF-8 text.")
        return result
    content_result = validate_text(text)
    result.errors.extend(content_result.errors)
    result.warnings.extend(content_result.warnings)
    return result


def print_result(path: Path, result: ValidationResult) -> int:
    if result.errors:
        print(f"Validation failed: {path}", file=sys.stderr)
        for item in result.errors:
            print(f"ERROR: {item}", file=sys.stderr)
        for item in result.warnings:
            print(f"WARNING: {item}", file=sys.stderr)
        return 1

    print(f"Validation passed: {path}")
    for item in result.warnings:
        print(f"WARNING: {item}")
    return 0


def main() -> int:
    args = parse_args()
    path = Path(args.path)
    project_root = Path(args.project_root) if args.project_root else None
    result = validate_file(path, project_root)
    return print_result(path.expanduser().absolute(), result)


if __name__ == "__main__":
    raise SystemExit(main())
