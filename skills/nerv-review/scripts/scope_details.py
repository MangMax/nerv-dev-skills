"""Optional details for the same Git comparison that produced the path list."""
import ast
from fnmatch import fnmatchcase
from functools import lru_cache
import os
import re
import subprocess


def path_matches(path, pattern):
    parts = path.split("/")
    tokens = (pattern + "**" if pattern.endswith("/") else pattern).split("/")
    # A directory rule requires a descendant, even when ** consumes zero folders.
    if len(tokens) > 1 and tokens[-1] == "**":
        tokens.append("*")

    @lru_cache(None)
    def match(i, j):
        if j == len(tokens):
            return i == len(parts)
        if tokens[j] == "**":
            return match(i, j + 1) or (i < len(parts) and match(i + 1, j))
        return i < len(parts) and fnmatchcase(parts[i], tokens[j]) and match(i + 1, j + 1)

    return match(0, 0)


def outside_paths(rows, patterns):
    paths = set()
    for row in rows:
        if isinstance(row, str):
            paths.add(row)
        else:
            paths.add(row["path"])
            if "old_path" in row:
                paths.add(row["old_path"])
    return sorted(path for path in paths if not any(path_matches(path, p) for p in patterns))


HUNK = re.compile(rb"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def patch_path(header):
    quoted = header[4:].rstrip(b"\n").removesuffix(b"\t")
    if quoted.startswith(b'"'):
        quoted = ast.literal_eval("b" + quoted.decode("ascii"))
    if quoted == b"/dev/null":
        return None
    return os.fsdecode(quoted[2:])  # Fixed a/ and b/ prefixes.


def add_details(entries, diff, diff_args, git):
    if not entries:
        return
    # Combined merge hunks have multiple parents. Keep conflicts visible and
    # avoid presenting two-sided line coordinates for them.
    conflicts = {row["path"] for row in entries if row["status"] == "U"}
    by_path = {}
    for row in entries:
        if row["path"] in conflicts:
            row["detail_status"] = "unmerged"
        else:
            row["hunks"] = []
            by_path[row["path"]] = row

    fields = iter(git(*diff, "--numstat", "-z", *diff_args).split(b"\0")[:-1])
    for field in fields:
        added, deleted, path = field.split(b"\t", 2)
        if not path:  # Rename: next two fields are the source and destination.
            next(fields)
            path = next(fields)
        row = by_path.get(os.fsdecode(path))
        if row is not None:
            row["added"] = None if added == b"-" else int(added)
            row["deleted"] = None if deleted == b"-" else int(deleted)

    # Stream patch bodies without retaining or emitting source text.
    cmd = ["git", "--no-optional-locks", *diff,
           "--no-color", "--src-prefix=a/", "--dst-prefix=b/", "--unified=0",
           "--inter-hunk-context=0", *diff_args]
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as process:
        header = False
        current = None
        old_path = None
        for line in process.stdout:
            if line.startswith(b"diff "):
                header = line.startswith(b"diff --git ")
                current = old_path = None
            elif header and line.startswith(b"--- "):
                old_path = patch_path(line)
            elif header and line.startswith(b"+++ "):
                current = by_path.get(patch_path(line) or old_path)
                header = False
            elif current is not None and line.startswith(b"@@ "):
                match = HUNK.match(line)
                if match:
                    old, removed, new, added = match.groups()
                    current["hunks"].append({"old": [int(old), int(removed or 1)],
                                             "new": [int(new), int(added or 1)]})
        if process.wait():
            raise ValueError("Cannot read Git patch for the requested scope")
