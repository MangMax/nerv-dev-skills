import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "scope.py"


class ReviewScopeTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.git("init", "-q")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Scope Test")

    def git(self, *args):
        return subprocess.check_output(["git", *args], cwd=self.root, text=True).strip()

    def write(self, path, content):
        (self.root / path).write_text(content, encoding="utf-8")

    def scope(self, *args, cwd=None):
        raw = subprocess.check_output([sys.executable, SCRIPT, *args], cwd=cwd or self.root)
        return json.loads(raw)

    def test_unborn_index_and_untracked(self):
        self.write("added", "index")
        self.git("add", "added")
        self.write("added", "worktree")
        self.write("new file", "new")
        scope = self.scope("worktree")
        self.assertIsNone(scope["head"])
        self.assertEqual(scope["staged"], [{"status": "A", "path": "added"}])
        self.assertEqual(scope["unstaged"], [{"status": "M", "path": "added"}])
        self.assertEqual(scope["untracked"], ["new file"])
        self.assertNotIn("untracked", self.scope("staged"))

    def test_branch_and_endpoints_from_nested_directory(self):
        self.write("old", "rename me\n")
        self.git("add", ".")
        self.git("commit", "-qm", "common")
        common = self.git("rev-parse", "HEAD")
        self.git("checkout", "-qb", "topic")
        self.git("mv", "old", "new name")
        self.git("commit", "-qm", "rename")
        topic = self.git("rev-parse", "HEAD")
        self.git("checkout", "-qb", "target", common)
        self.write("base-only", "upstream")
        self.git("add", ".")
        self.git("commit", "-qm", "advance target")
        self.write("noise", "ignore local edits in branch review")
        (self.root / "nested").mkdir()
        branch = self.scope("branch", "target", "topic", cwd=self.root / "nested")
        self.assertEqual(branch["diff_start"], common)
        self.assertEqual(branch["head"], topic)
        self.assertEqual(branch["changes"], [
            {"status": "R100", "path": "new name", "old_path": "old"}])
        endpoints = self.scope("endpoints", "target", "topic")
        self.assertIn({"status": "D", "path": "base-only"}, endpoints["changes"])
        self.assertEqual(endpoints["diff_start"], self.git("rev-parse", "target"))

    def test_missing_ref_fails_without_fallback(self):
        result = subprocess.run([sys.executable, SCRIPT, "branch", "bad-ref", "HEAD"],
                                cwd=self.root, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
