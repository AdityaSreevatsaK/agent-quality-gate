"""Check tracked files for media files and published contact emails."""
from __future__ import annotations

from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
MEDIA_SUFFIXES = (".webm", ".mp4", ".mov")
NOREPLY_SUFFIX = "@users.noreply.github.com"


def contact_email_findings(name: str, text: str) -> list[str]:
    """Report author or maintainer emails that would be published in package metadata."""
    project = tomllib.loads(text).get("project", {})
    # Omit the address: this output appears in public CI logs.
    return [
        f"{name}: project.{field} entry {index} has an email that is not a GitHub noreply address"
        for field in ("authors", "maintainers")
        for index, person in enumerate(project.get(field, []), start=1)
        if "email" in person and not person["email"].lower().endswith(NOREPLY_SUFFIX)
    ]


def main() -> int:
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    names = [item.decode("utf-8") for item in tracked.split(b"\0") if item]
    bad: list[str] = []
    for name in names:
        if name.lower().endswith(MEDIA_SUFFIXES):
            bad.append(f"{name}: media file")
        path = ROOT / name
        if not path.is_file():
            bad.append(f"{name}: missing")
            continue
        if path.name == "pyproject.toml":
            bad.extend(contact_email_findings(name, path.read_text(encoding="utf-8")))
    if bad:
        print("Repository hygiene problems in tracked files:", file=sys.stderr)
        for finding in bad:
            print("  " + finding, file=sys.stderr)
        return 1
    print(f"PASS: {len(names)} tracked files have no media files, and package contacts are clean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
