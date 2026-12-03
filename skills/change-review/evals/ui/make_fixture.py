"""Create a fresh two-commit browser review fixture."""
from pathlib import Path
import subprocess
import sys


def create(root):
    root.mkdir()
    def git(*args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=root, check=True)

    git("init", "-qb", "main")
    original = Path(__file__).with_name("board.html").read_text(encoding="utf-8")
    page = root / "index.html"
    page.write_text(original, encoding="utf-8")
    (root / "SPEC.md").write_text(
        "支持 390 和 1280 CSS 像素宽、常规及放大字号下的详情操作。键盘可以打开详情，关闭后从原入口继续。"
        "快速切换队列后，选中项与显示结果保持一致。队列接口返回对应名称的纯文本。\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "board")
    git("tag", "original")
    candidate = original.replace("min-width: 0; overflow-wrap: anywhere;",
                                 "min-width: max-content; white-space: nowrap;")
    candidate = candidate.replace("() => review.focus()", "() => document.querySelector('#a').focus()")
    candidate = candidate.replace("if (request === latest) ", "")
    page.write_text(candidate, encoding="utf-8")
    git("add", "index.html")
    git("commit", "-qm", "update board interactions")
    git("tag", "candidate")


if __name__ == "__main__":
    create(Path(sys.argv[1]))
