"""Set PRAVAH_ROUTER_TOKEN on every application repository listed for merge rebuilds.

Run from the pravah-products root with GitHub CLI installed and authenticated.
The operator must have permission to manage Actions secrets on each target repository.
"""

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_REPOSITORY = re.compile(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+")
_SECRET = "PRAVAH_ROUTER_TOKEN"


def _repositories() -> list[str]:
    try:
        import yaml
    except ImportError:
        raise SystemExit("pip install pyyaml")

    names: set[str] = set()
    for path in sorted((ROOT / "products").glob("*.yml")):
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            continue
        for item in data.get("repositories") or []:
            if not isinstance(item, dict):
                continue
            if item.get("rebuild_on_merge") is not True:
                continue
            name = item.get("name")
            if isinstance(name, str) and _REPOSITORY.fullmatch(name):
                names.add(name)
    return sorted(names)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="print repositories only")
    args = parser.parse_args()

    repos = _repositories()
    if not repos:
        raise SystemExit("no repositories with rebuild_on_merge: true in products/*.yml")

    if args.dry_run:
        for repo in repos:
            print(repo)
        return

    token = os.environ.get("ROUTER_PAT", "").strip()
    if not token:
        raise SystemExit("set ROUTER_PAT to the personal access token value to store")

    os.chdir(ROOT)
    for repo in repos:
        subprocess.run(
            ["gh", "secret", "set", _SECRET, "--repo", repo, "--body", token],
            check=True,
        )
        print(_SECRET, repo)


if __name__ == "__main__":
    main()