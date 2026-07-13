from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import valid_checkpoint


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/save-progress/scripts/validate_continue.py"
TEMPLATE = ROOT / "skills/save-progress/assets/CONTINUE.template.md"


def load_validator():
    spec = importlib.util.spec_from_file_location("validate_continue", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


validator = load_validator()


class ValidateContinueTests(unittest.TestCase):
    def test_valid_checkpoint_passes(self) -> None:
        result = validator.validate_text(valid_checkpoint())
        self.assertEqual([], result.errors)

    def test_unfilled_bundled_template_fails(self) -> None:
        result = validator.validate_text(TEMPLATE.read_text(encoding="utf-8"))
        self.assertTrue(result.errors)
        self.assertTrue(any("Generated" in item for item in result.errors))
        self.assertTrue(any("Current mission" in item for item in result.errors))

    def test_vendor_prefixed_secret_assignment_is_detected(self) -> None:
        secret = "anthropic_secret_1234567890"
        result = validator.validate_text(
            valid_checkpoint(extra=f"\nANTHROPIC_API_KEY={secret}\n")
        )
        self.assertTrue(any("assigned secret" in item.lower() for item in result.errors))
        self.assertNotIn(secret, "\n".join(result.errors))

    def test_cli_never_echoes_secret_value(self) -> None:
        secret = "hunter2-secret"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkpoint = root / "CONTINUE.md"
            checkpoint.write_text(
                valid_checkpoint(extra=f"\npassword={secret}\n"), encoding="utf-8"
            )
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    str(checkpoint),
                    "--project-root",
                    str(root),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
        output = completed.stdout + completed.stderr
        self.assertEqual(1, completed.returncode)
        self.assertNotIn(secret, output)
        self.assertIn("assigned secret", output.lower())

    def test_git_status_text_outside_workspace_does_not_satisfy_check(self) -> None:
        text = valid_checkpoint().replace("- git status: clean", "- Workspace is clean.")
        result = validator.validate_text(text)
        self.assertTrue(any("git status" in item for item in result.errors))

    def test_second_action_cannot_fill_missing_first_action_fields(self) -> None:
        text = valid_checkpoint().replace(
            "   - Acceptance criterion: Exit status is zero.",
            "   - Acceptance criterion:\n\n"
            "2. **Later action**\n"
            "   - Open/change: README.md\n"
            "   - Command: true\n"
            "   - Expected result: Later work succeeds.\n"
            "   - Acceptance criterion: Later work is accepted.",
        )
        result = validator.validate_text(text)
        self.assertTrue(any("Acceptance criterion" in item for item in result.errors))

    def test_symlink_target_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outside = root / "outside.md"
            outside.write_text(valid_checkpoint(), encoding="utf-8")
            checkpoint = root / "CONTINUE.md"
            checkpoint.symlink_to(outside)
            result = validator.validate_file(checkpoint, root)
        self.assertTrue(any("symbolic link" in item.lower() for item in result.errors))

    def test_target_outside_project_root_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            root = base / "project"
            root.mkdir()
            checkpoint = base / "CONTINUE.md"
            checkpoint.write_text(valid_checkpoint(), encoding="utf-8")
            result = validator.validate_file(checkpoint, root)
        self.assertTrue(any("project root" in item.lower() for item in result.errors))

    def test_chinese_and_japanese_content_is_accepted(self) -> None:
        text = valid_checkpoint(manual_notes="中文备注。\n日本語のメモ。\n")
        result = validator.validate_text(text)
        self.assertEqual([], result.errors)

    def test_invalid_utf8_returns_a_validation_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            checkpoint = root / "CONTINUE.md"
            checkpoint.write_bytes(b"\xff\xfe")
            result = validator.validate_file(checkpoint, root)
        self.assertTrue(any("UTF-8" in item for item in result.errors))


if __name__ == "__main__":
    unittest.main()
