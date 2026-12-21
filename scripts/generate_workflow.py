"""Generate this product's workflow with pravah-pipeline at the product pin."""

import os
import re
import subprocess
import sys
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


def main(argv: list[str]) -> None:
    if len(argv) != 1:
        raise SystemExit("usage: generate_workflow.py <product>")
    os.chdir(ROOT)
    product = argv[0]
    revision = _scalar(Path("products", f"{product}.yml"), "pipeline_revision")
    organization = _scalar(Path("company.yml"), "ghcr_organization")
    if revision == "0" * 40 or _COMMIT.fullmatch(revision) is None:
        raise SystemExit(f"products/{product}.yml must name a real pravah-pipeline commit in pipeline_revision.")
    if _OWNER.fullmatch(organization) is None:
        raise SystemExit(f"company.yml ghcr_organization {organization!r} is not a GitHub owner name.")
    spec = f"git+https://github.com/{organization}/pravah-pipeline.git@{revision}"
    subprocess.run([sys.executable, "-m", "pip", "install", "--force-reinstall", spec], check=True)
    from pravah.pipeline.generate import write

    print(write(product))


if __name__ == "__main__":
    main(sys.argv[1:])
