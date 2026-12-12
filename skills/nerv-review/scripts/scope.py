"""Print the exact Git objects or workspace layers in a requested review."""
import argparse
import json
import os
import subprocess

from scope_details import add_details, outside_paths


def git(*args):
    proc = subprocess.run(
        ["git", "--no-optional-locks", *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if proc.returncode:
        raise ValueError(os.fsdecode(proc.stderr).strip() or "Git command failed")
    return proc.stdout


def changed(*revisions, details=False, attr_source=None):
    # All three reads must agree on attributes and submodule visibility.
    options = [f"--attr-source={attr_source}"] if attr_source and details else []
    diff = [*options, "-c", "core.quotePath=true", "diff"]
    diff_args = [
        "--no-ext-diff", "--no-textconv", "--no-relative", "--find-renames",
        "--ignore-submodules=none", "--submodule=short", *revisions, "--",
    ]
    # -z keeps paths containing tabs or newlines intact.
    raw = git(*diff, "--name-status", "-z", *diff_args)
    fields = iter(os.fsdecode(raw).split("\0")[:-1])
    entries = []
    for status in fields:
        path = next(fields)
        entry = {"status": status, "path": path}
        if status.startswith(("R", "C")):
            entry.update(old_path=path, path=next(fields))
        entries.append(entry)
    if details:
        add_details(entries, diff, diff_args, git)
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
        result.update(base=base, head=head, diff_start=start)
        result["changes"] = changed(start, head, details=args.details, attr_source=head)
    else:
        # With an unborn HEAD, --cached compares the index to an empty tree.
        try:
            result["head"] = commit("HEAD")
        except ValueError:
            head_ref = os.fsdecode(git("symbolic-ref", "HEAD")).rstrip("\n")
            if git("for-each-ref", "--format=%(refname)", head_ref).splitlines():
                raise
            result["head"] = None
        result["staged"] = changed("--cached", details=args.details)
        if args.mode == "worktree":
            result["unstaged"] = changed(details=args.details)
            raw = git("ls-files", "--others", "--exclude-standard", "-z")
            result["untracked"] = os.fsdecode(raw).split("\0")[:-1]
    if args.allow:
        result["outside"] = {layer: outside_paths(result[layer], args.allow)
                             for layer in ("changes", "staged", "unstaged", "untracked")
                             if layer in result}
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    for name in ("worktree", "staged", "branch", "endpoints"):
        mode = modes.add_parser(name)
        mode.add_argument("--details", action="store_true", help="Include Git line counts and hunk coordinates")
        mode.add_argument("--allow", action="append", metavar="GLOB", help="Approved root-relative path pattern (repeatable)")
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
