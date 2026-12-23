"""Resolve the pipeline commit route.yml and validate.yml should checkout.

Run from the pravah-products root. Writes revision= and organization= to GITHUB_OUTPUT when set.
"""

import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_COMMIT = re.compile(r"[0-9a-f]{40}")
_OWNER = re.compile(r"[A-Za-z0-9-]+")


def _scalar(path: Path, key: str) -> str:
    prefix = f"{key}:"
    if not path.is_file():
        raise SystemExit(f"{path.relative_to(ROOT)} does not exist.")
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(prefix):
            return line.split(":", 1)[1].strip().strip("\"'")
    raise SystemExit(f"{path.relative_to(ROOT)} has no {key}.")


def main() -> None:
    os.chdir(ROOT)
    revisions: set[str] = set()
    for path in sorted((ROOT / "products").glob("*.yml")):
        revision = _scalar(path, "pipeline_revision")
        if revision == "0" * 40 or _COMMIT.fullmatch(revision) is None:
            raise SystemExit(f"{path.relative_to(ROOT)} must name a real pravah-pipeline commit in pipeline_revision.")
        revisions.add(revision)
    if len(revisions) != 1:
        raise SystemExit("route needs every product file to pin the same pipeline_revision")
    revision = next(iter(revisions))
    organization = _scalar(Path("company.yml"), "ghcr_organization")
    if _OWNER.fullmatch(organization) is None:
        raise SystemExit(f"company.yml ghcr_organization {organization!r} is not a GitHub owner name.")
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as handle:
            handle.write(f"revision={revision}\n")
            handle.write(f"organization={organization}\n")
    print(revision)


if __name__ == "__main__":
    main()