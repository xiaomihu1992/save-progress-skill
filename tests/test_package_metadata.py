from __future__ import annotations

import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
VERSION = "1.2.0"


class PackageMetadataTests(unittest.TestCase):
    def test_manifest_versions_stay_in_sync(self) -> None:
        codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads(
            (ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        versions = {codex["version"], claude["version"], marketplace["plugins"][0]["version"]}
        self.assertEqual({VERSION}, versions)

    def test_public_descriptions_include_english_and_japanese(self) -> None:
        codex = json.loads((ROOT / ".codex-plugin/plugin.json").read_text(encoding="utf-8"))
        claude = json.loads((ROOT / ".claude-plugin/plugin.json").read_text(encoding="utf-8"))
        marketplace = json.loads(
            (ROOT / ".claude-plugin/marketplace.json").read_text(encoding="utf-8")
        )
        for description in (
            codex["description"],
            claude["description"],
            marketplace["description"],
        ):
            self.assertIn("引き継ぎ", description)
        self.assertIn("CONTINUE.md", codex["description"])
        self.assertIn("CONTINUE.md", claude["description"])

    def test_translated_readmes_exist(self) -> None:
        self.assertTrue((ROOT / "README.en.md").is_file())
        self.assertTrue((ROOT / "README.ja.md").is_file())

    def test_codex_metadata_keeps_explicit_invocation_policy(self) -> None:
        metadata = (ROOT / "skills/save-progress/agents/openai.yaml").read_text(
            encoding="utf-8"
        )
        self.assertIn("$save-progress", metadata)
        self.assertIn("allow_implicit_invocation: false", metadata)
        self.assertIn("引き継ぎ", metadata)


if __name__ == "__main__":
    unittest.main()
