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

    def test_rename_checks_source_and_destination_separately(self):
        for folder in ("allowed", "other"):
            (self.root / folder).mkdir()
        self.write("allowed/file", "original\n")
        self.git("add", ".")
        self.git("commit", "-qm", "original")
        self.git("mv", "allowed/file", "other/file")
        for allowed, outside in [("allowed/**", "other/file"), ("other/", "allowed/file")]:
            scope = self.scope("staged", "--allow", allowed)
            self.assertEqual(scope["outside"]["staged"], [outside])
        self.assertEqual(self.scope("staged", "--allow", "allowed/**", "--allow", "other/**")
                         ["outside"]["staged"], [])

    def test_details_report_two_sides_of_committed_hunks(self):
        name = 'x\t文.txt'
        self.write(name, "old\nsecond\n")
        self.write("image", "before\0binary")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.write(name, "new\nmore\nsecond\n")
        self.write("image", "after\0binary")
        self.git("add", ".")
        self.git("commit", "-qm", "head")
        self.write(name, "unrelated worktree text\n")
        rows = self.scope("endpoints", "HEAD~1", "HEAD", "--details")["changes"]
        changed = next(row for row in rows if row["path"] == name)
        self.assertEqual((changed["added"], changed["deleted"]), (2, 1))
        self.assertEqual(changed["hunks"], [{"old": [1, 1], "new": [1, 2]}])
        binary = next(row for row in rows if row["path"] == "image")
        self.assertIsNone(binary["added"])
        self.assertEqual(binary["hunks"], [])

    def test_worktree_layers_globs_and_untracked(self):
        (self.root / "pkg/sub").mkdir(parents=True)
        self.write("pkg/file", "initial\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.write("pkg/file", "index\n")
        self.git("add", ".")
        self.write("pkg/file", "")
        self.write("pkg/sub/extra", "untouched")
        scope = self.scope("worktree", "--details", "--allow", "pkg/*")
        self.assertEqual(scope["outside"], {"staged": [], "unstaged": [], "untracked": ["pkg/sub/extra"]})
        self.assertEqual(scope["staged"][0]["added"], 1)
        self.assertEqual(scope["unstaged"][0]["hunks"], [{"old": [1, 1], "new": [0, 0]}])
        self.assertEqual(self.scope("worktree", "--allow", "pkg/**/extra")["outside"]["untracked"], [])

    def test_directory_allowlist_excludes_a_file_replacing_the_directory(self):
        (self.root / "src").mkdir()
        self.write("src/file", "original\n")
        self.git("add", ".")
        self.git("commit", "-qm", "directory")
        self.git("mv", "src/file", "moved")
        (self.root / "src").rmdir()
        self.git("mv", "moved", "src")
        for pattern in ("src/", "src/**"):
            with self.subTest(pattern=pattern):
                result = self.scope("staged", "--allow", pattern)
                self.assertEqual(result["outside"]["staged"], ["src"])

    def test_submodule_pointer_visible_even_when_local_git_hides_it(self):
        # Two real commits suffice as gitlink targets. No clone or network required.
        self.write("version", "old\n")
        self.git("add", ".")
        self.git("commit", "-qm", "first")
        first = self.git("rev-parse", "HEAD")
        self.write("version", "new\n")
        self.git("commit", "-qam", "second")
        second = self.git("rev-parse", "HEAD")
        self.git("update-index", "--add", "--cacheinfo", f"160000,{first},vendor/lib")
        self.git("commit", "-qm", "add dependency")
        self.git("config", "diff.ignoreSubmodules", "all")
        self.git("update-index", "--cacheinfo", f"160000,{second},vendor/lib")
        staged = self.scope("staged", "--allow", "src/")
        self.assertEqual(staged["outside"]["staged"], ["vendor/lib"])
        self.git("commit", "-qm", "upgrade dependency")
        for mode in ("branch", "endpoints"):
            with self.subTest(mode=mode):
                result = self.scope(mode, "HEAD^", "HEAD", "--details", "--allow", "src/")
                self.assertEqual(result["outside"]["changes"], ["vendor/lib"])
                self.assertEqual([row["path"] for row in result["changes"]], ["vendor/lib"])
                row = result["changes"][0]
                self.assertEqual((row["added"], row["deleted"]), (1, 1))
                self.assertEqual(row["hunks"], [{"old": [1, 1], "new": [1, 1]}])

    def test_committed_details_use_candidate_attributes_with_a_different_checkout(self):
        self.write("item.txt", "old\n")
        self.write("data.bin", "old\n")
        self.git("add", ".")
        self.git("commit", "-qm", "base")
        self.write(".gitattributes", "*.bin -diff\n")
        self.write("item.txt", "new\n")
        self.write("data.bin", "new\n")
        self.git("add", ".")
        self.git("commit", "-qm", "candidate")
        self.git("tag", "candidate")
        self.git("checkout", "-q", "HEAD^")
        self.write(".gitattributes", "*.txt -diff\n")
        for mode in ("branch", "endpoints"):
            with self.subTest(mode=mode):
                result = self.scope(mode, "HEAD", "candidate", "--details")
                rows = {row["path"]: row for row in result["changes"]}
                self.assertEqual((rows["item.txt"]["added"], rows["item.txt"]["deleted"]), (1, 1))
                self.assertEqual(rows["item.txt"]["hunks"], [{"old": [1, 1], "new": [1, 1]}])
                self.assertIsNone(rows["data.bin"]["added"])
                self.assertEqual(rows["data.bin"]["hunks"], [])
