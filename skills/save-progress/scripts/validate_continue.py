#!/usr/bin/env python3
"""Validate the structure and basic safety of a CONTINUE.md checkpoint."""

from __future__ import annotations

import argparse
import re
import sys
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

PLACEHOLDER_PATTERNS = [
    re.compile(r"\bTBD\b", re.IGNORECASE),
    re.compile(r"\bTODO\b", re.IGNORECASE),
    re.compile(r"<fill(?:[- ]?me)?[^>]*>", re.IGNORECASE),
]

SECRET_PATTERNS = {
    "OpenAI-style key": re.compile(r"\bsk-[A-Za-z0-9_-]{16,}\b"),
    "GitHub token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "AWS access key": re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    "Bearer token": re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{12,}\b", re.IGNORECASE),
    "Private key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "Assigned secret": re.compile(
        r"(?im)^\s*(?:password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key)\s*[:=]\s*(?!<redacted>|redacted|unknown|none)[^\s#]{6,}"
    ),
    "Credential URL": re.compile(r"https?://[^\s/@:]+:[^\s/@]+@", re.IGNORECASE),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Validate required markers and scan CONTINUE.md for common secret patterns."
    )
    parser.add_argument("path", nargs="?", default="CONTINUE.md", help="Path to CONTINUE.md")
    return parser.parse_args()


def marker_position(text: str, marker: str) -> int:
    return text.find(f"<!-- continue:{marker} -->")


def main() -> int:
    args = parse_args()
    path = Path(args.path).expanduser().resolve()

    errors: list[str] = []
    warnings: list[str] = []

    if not path.is_file():
        print(f"ERROR: file not found: {path}", file=sys.stderr)
        return 2

    text = path.read_text(encoding="utf-8")

    if len(text.strip()) < 500:
        warnings.append("The checkpoint is unusually short; verify that it contains enough context.")

    positions: list[tuple[str, int]] = []
    for marker in REQUIRED_MARKERS:
        needle = f"<!-- continue:{marker} -->"
        count = text.count(needle)
        if count == 0:
            errors.append(f"Missing required marker: {needle}")
        elif count > 1:
            errors.append(f"Marker appears {count} times: {needle}")
        else:
            positions.append((marker, marker_position(text, marker)))

    if len(positions) == len(REQUIRED_MARKERS):
        actual_order = [marker for marker, _ in sorted(positions, key=lambda item: item[1])]
        if actual_order != REQUIRED_MARKERS:
            errors.append("Required markers are not in the expected order.")

    manual_start = marker_position(text, "manual-notes:start")
    manual_end = marker_position(text, "manual-notes:end")
    if manual_start >= 0 and manual_end >= 0 and manual_start >= manual_end:
        errors.append("Manual-notes markers are reversed.")

    for pattern in PLACEHOLDER_PATTERNS:
        if pattern.search(text):
            warnings.append(f"Possible unfinished placeholder matched: {pattern.pattern}")

    for label, pattern in SECRET_PATTERNS.items():
        match = pattern.search(text)
        if match:
            excerpt = match.group(0)
            if len(excerpt) > 32:
                excerpt = excerpt[:12] + "…" + excerpt[-8:]
            errors.append(f"Possible {label} detected: {excerpt!r}")

    if "git status" not in text.lower() and "git metadata is unavailable" not in text.lower():
        warnings.append("No explicit `git status` reference found; confirm workspace state is documented.")

    if errors:
        print(f"Validation failed: {path}", file=sys.stderr)
        for item in errors:
            print(f"ERROR: {item}", file=sys.stderr)
        for item in warnings:
            print(f"WARNING: {item}", file=sys.stderr)
        return 1

    print(f"Validation passed: {path}")
    for item in warnings:
        print(f"WARNING: {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
