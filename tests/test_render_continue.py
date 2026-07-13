from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests.helpers import valid_checkpoint


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/save-progress/scripts/render_continue.py"


def load_renderer():
    scripts_dir = str(SCRIPT.parent)
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    spec = importlib.util.spec_from_file_location("render_continue", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


renderer = load_renderer()


class RenderContinueTests(unittest.TestCase):
    def test_existing_manual_notes_are_preserved_exactly(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            candidate = root / "candidate.md"
            original_notes = "  Keep whitespace.  \n中文。\n日本語。\n"
            original = valid_checkpoint(manual_notes=original_notes)
            expected_notes = renderer.extract_manual_notes(original)
            target.write_text(original, encoding="utf-8")
            candidate.write_text(valid_checkpoint(manual_notes="Replace me.\n"), encoding="utf-8")

            renderer.render_checkpoint(candidate, target, root)

            written = target.read_text(encoding="utf-8")
            self.assertEqual(expected_notes, renderer.extract_manual_notes(written))

    def test_invalid_candidate_does_not_modify_target(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            candidate = root / "candidate.md"
            original = valid_checkpoint(manual_notes="Original.\n")
            target.write_text(original, encoding="utf-8")
            candidate.write_text("invalid", encoding="utf-8")

            with self.assertRaises(renderer.RenderError):
                renderer.render_checkpoint(candidate, target, root)

            self.assertEqual(original, target.read_text(encoding="utf-8"))

    def test_secret_in_existing_manual_notes_aborts_without_changing_target(self) -> None:
        secret = "manual-secret-value"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            candidate = root / "candidate.md"
            original = valid_checkpoint(manual_notes=f"password={secret}\n")
            target.write_text(original, encoding="utf-8")
            candidate.write_text(valid_checkpoint(), encoding="utf-8")

            with self.assertRaises(renderer.RenderError) as raised:
                renderer.render_checkpoint(candidate, target, root)

            self.assertNotIn(secret, str(raised.exception))
            self.assertEqual(original, target.read_text(encoding="utf-8"))

    def test_symlink_target_is_rejected_without_touching_destination(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            destination = root / "destination.md"
            destination.write_text("do not change", encoding="utf-8")
            target = root / "CONTINUE.md"
            target.symlink_to(destination)
            candidate = root / "candidate.md"
            candidate.write_text(valid_checkpoint(), encoding="utf-8")

            with self.assertRaises(renderer.RenderError):
                renderer.render_checkpoint(candidate, target, root)

            self.assertEqual("do not change", destination.read_text(encoding="utf-8"))

    def test_target_must_be_named_continue_md_at_project_root(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            candidate = root / "candidate.md"
            candidate.write_text(valid_checkpoint(), encoding="utf-8")

            with self.assertRaises(renderer.RenderError):
                renderer.render_checkpoint(candidate, root / "nested/CONTINUE.md", root)
            with self.assertRaises(renderer.RenderError):
                renderer.render_checkpoint(candidate, root / "OTHER.md", root)

    def test_crlf_manual_notes_are_preserved(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            candidate = root / "candidate.md"
            original = valid_checkpoint(manual_notes="line one\r\nline two\r\n")
            with target.open("w", encoding="utf-8", newline="") as stream:
                stream.write(original)
            candidate.write_text(valid_checkpoint(manual_notes="new notes\n"), encoding="utf-8")

            renderer.render_checkpoint(candidate, target, root)

            with target.open("r", encoding="utf-8", newline="") as stream:
                written = stream.read()
            self.assertIn("line one\r\nline two\r\n", renderer.extract_manual_notes(written))

    def test_candidate_cannot_be_the_target(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            target.write_text(valid_checkpoint(), encoding="utf-8")
            with self.assertRaises(renderer.RenderError):
                renderer.render_checkpoint(target, target, root)

    def test_cli_renders_and_validates_checkpoint(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "CONTINUE.md"
            candidate = root / "candidate.md"
            candidate.write_text(valid_checkpoint(), encoding="utf-8")
            completed = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT),
                    str(candidate),
                    str(target),
                    "--project-root",
                    str(root),
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            validation = renderer.validate_text(target.read_text(encoding="utf-8"))
        self.assertEqual(0, completed.returncode, completed.stderr)
        self.assertEqual([], validation.errors)


if __name__ == "__main__":
    unittest.main()
