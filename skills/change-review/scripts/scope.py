"""Print the exact Git objects or workspace layers in a requested review."""
import argparse
import json
import os
import subprocess


def git(*args):
    proc = subprocess.run(
        ["git", "--no-optional-locks", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode:
        raise ValueError(os.fsdecode(proc.stderr).strip() or "Git command failed")
    return proc.stdout


def changed(*revisions):
    # -z keeps paths containing tabs or newlines intact.
    raw = git("diff", "--no-ext-diff", "--no-textconv", "--name-status", "-z",
              "--find-renames", *revisions, "--")
    fields = iter(os.fsdecode(raw).split("\0")[:-1])
    entries = []
    for status in fields:
        path = next(fields)
        entry = {"status": status, "path": path}
        if status.startswith(("R", "C")):
            entry.update(old_path=path, path=next(fields))
        entries.append(entry)
    return entries


def commit(ref):
    return git("rev-parse", "--verify", "--end-of-options", ref + "^{commit}").decode().strip()


def collect(args):
    # Always report repository-root-relative paths, even when called from a package.
    root = os.fsdecode(git("rev-parse", "--show-toplevel")).removesuffix("\n")
    os.chdir(root)
    result = {"mode": args.mode, "root": root}
    if args.mode in ("branch", "endpoints"):
        base, head = commit(args.base), commit(args.head)
        start = base
        if args.mode == "branch":
            bases = git("merge-base", "--all", base, head).decode().splitlines()
            if len(bases) != 1:
                raise ValueError("Multiple merge bases. Supply the intended endpoints.")
            start = bases[0]
        result.update(base=base, head=head, diff_start=start, changes=changed(start, head))
    else:
        # With an unborn HEAD, --cached compares the index to an empty tree.
        try:
            result["head"] = commit("HEAD")
        except ValueError:
            head_ref = os.fsdecode(git("symbolic-ref", "HEAD")).rstrip("\n")
            if git("for-each-ref", "--format=%(refname)", head_ref).splitlines():
                raise
            result["head"] = None
        result["staged"] = changed("--cached")
        if args.mode == "worktree":
            result["unstaged"] = changed()
            raw = git("ls-files", "--others", "--exclude-standard", "-z")
            result["untracked"] = os.fsdecode(raw).split("\0")[:-1]
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for name in ("worktree", "staged", "branch", "endpoints"):
        mode = modes.add_parser(name)
        if name in ("branch", "endpoints"):
            mode.add_argument("base")
            mode.add_argument("head")
    args = parser.parse_args()
    try:
        print(json.dumps(collect(args), ensure_ascii=True, indent=2))
    except (ValueError, OSError) as error:
        parser.exit(1, f"Cannot read review scope: {error}\n")


if __name__ == "__main__":
    main()
