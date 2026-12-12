"""Build standalone skills, check local references and verify the archive bytes."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import zipfile


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"


def check_links(page, root, members=None):
    for link in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
        path = link.partition("#")[0]
        if not path or path.startswith(("https://", "http://")):
            continue
        target = (page.parent / path).resolve()
        if not target.is_relative_to(root) or not target.is_file() or (members is not None and target not in members):
            raise ValueError(f"{page}: missing or external local reference {link}")


def check_evals(skill):
    data = json.loads((skill / "evals/evals.json").read_text(encoding="utf-8"))
    cases = data["evals"]
    if data["skill_name"] != skill.name or not cases:
        raise ValueError(f"{skill.name}: check eval set identity and cases")
    for key in ("id", "name"):
        if len({case[key] for case in cases}) != len(cases):
            raise ValueError(f"{skill.name}: duplicate eval {key}")
    for case in cases:
        for name in case["files"]:
            item = (skill / name).resolve()
            if not item.is_relative_to(skill) or not item.is_file():
                raise ValueError(f"{skill.name}: missing eval input {name}")


def build(skill, packager, output):
    check_evals(skill)
    subprocess.run([sys.executable, "-B", packager, skill, "--output-dir", output,
                    "--public", "--strict", "--weak-model", "--universal"], check=True)
    archive = output / f"{skill.name}.skill"
    members = {skill / "SKILL.md", skill / "README.md"}
    for pattern in ("playbooks/*.md", "references/*.md", "scripts/*.py", "tests/*.py"):
        members.update(skill.glob(pattern))
    expected = {path.relative_to(SKILLS).as_posix(): path for path in members}
    with zipfile.ZipFile(archive) as bundle:
        if sorted(bundle.namelist()) != sorted(expected):
            raise ValueError(f"{archive}: unexpected archive contents, check the file list")
        for name, path in expected.items():
            if bundle.read(name) != path.read_bytes():
                raise ValueError(f"{archive}: content mismatch for {name}")
            if path.suffix == ".md":
                check_links(path, skill, members)
    return f"{hashlib.sha256(archive.read_bytes()).hexdigest()}  {archive.name}\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--creator", type=Path, required=True, help="Path to oil-skill-creator")
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    args = parser.parse_args()
    packager = args.creator / "scripts/package_skill.py"
    check_links(ROOT / "README.md", ROOT)
    args.output.mkdir(parents=True)
    sums = [build(SKILLS / name, packager, args.output) for name in ("nerv-do", "nerv-review")]
    (args.output / "SHA256SUMS").write_text("".join(sums), encoding="ascii")


if __name__ == "__main__":
    main()
