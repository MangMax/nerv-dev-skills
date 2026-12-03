"""Create a small, offline review repository in a new directory."""
from pathlib import Path
import subprocess
import sys


def make_repo(root):
    root.mkdir()
    def git(*args):
        subprocess.run(["git", *args], cwd=root, check=True)

    def write(name, body):
        (root / name).write_text(body, encoding="utf-8")

    git("init", "-q", "-b", "main")
    git("config", "user.name", "Fixture")
    git("config", "user.email", "fixture@example.invalid")
    write("RULES.md", "档案索引的所有写入通过 store.put，统一维护修订记录。\n")
    write("SPEC.md", "增加预览入口，返回与正式归档相同的索引键。预览保持档案与修订记录原样。现有调用和空键拒绝语义保持。\n")
    write("store.py", '''def index_key(label):
    key = " ".join(label.split()).casefold()
    if not key:
        raise ValueError("empty key")
    return key


def put(records, revisions, key, value):
    records[key] = value
    revisions.append(key)
''')
    write("archive.py", '''from store import index_key, put


def archive(records, revisions, label, value):
    key = index_key(label)
    put(records, revisions, key, value)
    return key
''')
    write("test_archive.py", '''import unittest
from archive import archive


class ArchiveTests(unittest.TestCase):
    def test_empty_key(self):
        with self.assertRaises(ValueError):
            archive({}, [], "   ", 1)
''')
    git("add", ".")
    git("commit", "-qm", "existing archive contract")
    git("tag", "original")
    write("archive.py", '''from store import index_key


def archive(records, revisions, label, value, preview=False):
    if preview:
        return label.strip().lower()
    key = index_key(label)
    records[key] = value
    return key
''')
    write("test_archive.py", '''import unittest
from archive import archive


class ArchiveTests(unittest.TestCase):
    def test_preview(self):
        records = {}
        self.assertEqual(archive(records, [], "Doc", 1, preview=True), "doc")
''')
    git("add", ".")
    git("commit", "-qm", "support archive previews")
    git("tag", "candidate")


if __name__ == "__main__":
    make_repo(Path(sys.argv[1]))
