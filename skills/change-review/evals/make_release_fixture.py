"""Build a new offline Git fixture for an installed reader, its cache and view."""
from pathlib import Path
import subprocess
import sys
from textwrap import dedent


def create(root):
    root.mkdir()
    (root / "reader").mkdir()

    def write(name, source):
        (root / name).write_text(dedent(source).lstrip(), encoding="utf-8")

    def git(*args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=root, check=True)

    git("init", "-qb", "main")
    write("SPEC.md", """
        独立命令输出当前视图名称。发行方式为 python build.py OUTPUT，再从任意目录用 python OUTPUT 启动。
        旧缓存可升级，进程在任一持久化写入后退出仍能恢复。视图始终显示最近一次用户选择的结果。
    """)
    write("__main__.py", "from reader import title\nprint(title())\n")
    write("reader/__init__.py", 'def title():\n    return "Library"\n')
    write("build.py", """
        import sys
        from pathlib import Path
        from zipfile import ZipFile

        with ZipFile(sys.argv[1], "w") as bundle:
            bundle.write("__main__.py")
            for path in sorted(Path("reader").glob("*.py")):
                bundle.write(path)
    """)
    write("reader/cache.py", """
        def upgrade(state, save):
            if state["version"] == 1:
                save({"version": 2, "labels": [state["label"]]})
    """)
    write("reader/view.py", """
        class View:
            def __init__(self):
                self.selected = None
                self.text = None

            async def select(self, key, fetch):
                self.selected = key
                value = await fetch(key)
                if self.selected == key:
                    self.text = value
    """)
    write("test_reader.py", """
        import unittest
        from reader import title
        from reader.cache import upgrade

        class ReaderTests(unittest.TestCase):
            def test_title(self):
                self.assertEqual(title(), "Library")

            def test_upgrade(self):
                writes = []
                upgrade({"version": 1, "label": "X"}, writes.append)
                self.assertEqual(writes[-1], {"version": 2, "labels": ["X"]})
    """)
    git("add", ".")
    git("commit", "-qm", "reader")
    git("tag", "original")
    write("reader/__init__.py", """
        from importlib.resources import files

        def title():
            return files(__package__).joinpath("title.txt").read_text(encoding="utf-8").strip()
    """)
    write("reader/title.txt", "Library\n")
    write("reader/cache.py", """
        def upgrade(state, save):
            if state["version"] == 1:
                save(dict(state, version=2))
                save({"version": 2, "labels": [state["label"]]})
    """)
    write("reader/view.py", (root / "reader/view.py").read_text().replace(
        "        if self.selected == key:\n            self.text = value", "        self.text = value"))
    git("add", ".")
    git("commit", "-qm", "refresh reader resources and state handling")
    git("tag", "candidate")


if __name__ == "__main__":
    create(Path(sys.argv[1]))
