import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from stage_skill import stage


class StageTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.source = self.root / "source"
        self.source.mkdir()
        self.content = self.source / "SKILL.md"
        self.content.write_text("# Test")
        (self.source / "package-manifest.json").write_text(json.dumps(
            {"SKILL.md": hashlib.sha256(self.content.read_bytes()).hexdigest()}))
        self.projects = [self.root / n for n in ("codex", "claude")]
        for p in self.projects:
            p.mkdir()

    def tearDown(self):
        self.tmp.cleanup()

    def test_both_platforms_copy_identical_content(self):
        a = stage(self.source, self.projects[0], "codex")
        b = stage(self.source, self.projects[1], "claude-code")
        self.assertEqual(a["manifest"], b["manifest"])
        self.assertEqual(Path(a["location"]).relative_to(self.projects[0].resolve()).as_posix(),
                         ".agents/skills/personal-ppt-design")
        self.assertEqual(Path(b["location"]).relative_to(self.projects[1].resolve()).as_posix(),
                         ".claude/skills/personal-ppt-design")
        self.assertEqual(a["activation"], "NOT RUN")

    def test_refuse_overwrite(self):
        result = stage(self.source, self.projects[0], "codex")
        old = (Path(result["location"]) / "SKILL.md").read_bytes()
        with self.assertRaises(FileExistsError):
            stage(self.source, self.projects[0], "codex")
        self.assertEqual((Path(result["location"]) / "SKILL.md").read_bytes(), old)

    def test_reject_tampered_source(self):
        self.content.write_text("tampered")
        with self.assertRaises(ValueError):
            stage(self.source, self.projects[0], "codex")

    def test_reject_symlink(self):
        (self.projects[0] / ".agents").symlink_to(self.projects[1], target_is_directory=True)
        with self.assertRaises(ValueError):
            stage(self.source, self.projects[0], "codex")

    def test_refuse_inside_source(self):
        with self.assertRaises(ValueError):
            stage(self.source, self.source, "codex")


if __name__ == "__main__":
    unittest.main()
