"""Validate company and product configuration and the committed release workflows.

Run from a pravah-products checkout whose pinned pravah-pipeline is checked out at pipeline/.
Reads git HEAD, not uncommitted edits. Never deploys and needs no credentials.
"""

import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_COMMIT = re.compile(r"[0-9a-f]{40}")
_SHARED_WORKFLOWS = {
    ".github/workflows/.gitkeep",
    ".github/workflows/route.yml",
    ".github/workflows/validate.yml",
    ".github/workflows/rollback.yml",
}
_TARGET_NAMES = {
    "DockerStage": "docker",
    "VmStage": "vm",
    "KubernetesStage": "kubernetes",
}


def main(argv: list[str]) -> None:
    if len(argv) > 1:
        raise SystemExit("usage: validate.py [pipeline-checkout]")
    os.chdir(ROOT)
    pipeline = Path(argv[0]).resolve() if argv else ROOT / "pipeline"
    if not (pipeline / "src" / "pravah").is_dir():
        raise SystemExit(f"{pipeline} is not a pravah-pipeline checkout. Check out the pinned pravah-pipeline at pipeline/.")
    sys.path.insert(0, str(pipeline / "src"))

    from pravah.adapters import git, product_file
    from pravah.pipeline.generator import verify, workflow_path

    errors: list[str] = []
    tracked = git.text(["ls-tree", "-r", "--name-only", "HEAD"]).splitlines()

    company = None
    try:
        company = product_file.load_company("HEAD")
    except Exception as error:
        errors.append(f"company.yml: {error}")

    products: dict[str, object] = {}
    declared_workflows: set[str] = set()
    for path in tracked:
        if not path.startswith("products/") or path == "products/.gitkeep":
            continue
        name = path.removeprefix("products/").removesuffix(".yml")
        if path != f"products/{name}.yml" or "/" in name:
            errors.append(f"{path}: expected products/<product>.yml")
            continue
        declared_workflows.add(f".github/workflows/{name}.yml")
        try:
            products[name] = product_file.load(name, "HEAD")
        except Exception as error:
            errors.append(f"{path}: {error}")

    if not products and not any(error.startswith("products/") for error in errors):
        errors.append("products/ has no product files")

    revisions = {spec.pipeline_revision for spec in products.values()}
    for name, spec in products.items():
        if spec.pipeline_revision == "0" * 40 or _COMMIT.fullmatch(spec.pipeline_revision) is None:
            errors.append(f"products/{name}.yml must name a real pravah-pipeline commit in pipeline_revision")
    if len(revisions) > 1:
        pins = ", ".join(f"{name}={spec.pipeline_revision}" for name, spec in sorted(products.items()))
        errors.append(f"every product must pin the same pipeline_revision: {pins}")
    elif len(revisions) == 1:
        pinned = next(iter(revisions))
        try:
            checked_out = git.text(["rev-parse", "HEAD"], cwd=pipeline)
        except git.GitError as error:
            errors.append(f"cannot read the pravah-pipeline checkout at {pipeline}: {error}")
        else:
            if checked_out != pinned:
                errors.append(f"pravah-pipeline checkout is {checked_out}, but products pin {pinned}")

    hosts: dict[str, str] = {}
    for name, spec in products.items():
        for stage in spec.stages:
            kind = _TARGET_NAMES.get(type(stage).__name__)
            where = f"products/{name}.yml stage {stage.name}"
            if company is not None and kind not in company.allowed_targets:
                errors.append(f"{where}: deploy {kind} is not in company.yml allowed_targets {list(company.allowed_targets)}")
            host = getattr(stage.target, "host", None)
            if host is not None:
                if host in hosts:
                    errors.append(f"{where}: host {host} is already used by {hosts[host]}")
                else:
                    hosts[host] = where

    expected_workflows = set(_SHARED_WORKFLOWS) | declared_workflows
    for name, spec in products.items():
        path = workflow_path(spec.name)
        if company is None:
            continue
        try:
            committed = git.run(["show", f"HEAD:{path}"]).decode("utf-8")
        except git.GitError:
            errors.append(f"{path} is not in HEAD. Commit the product file and the generated workflow together.")
            continue
        try:
            verify(spec, spec.pipeline_revision, company.ghcr_organization, committed)
        except Exception as error:
            errors.append(str(error))

    for path in tracked:
        if path.startswith("deployments/"):
            errors.append(f"{path}: stage records belong on the deployments branch, not on this branch")

    for path in tracked:
        if path.startswith(".github/workflows/") and path not in expected_workflows:
            errors.append(f"{path}: no products/{Path(path).stem}.yml declares this workflow")

    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        raise SystemExit(f"{len(errors)} validation error(s)")

    for name in sorted(products):
        print(f"products/{name}.yml is valid and matches {workflow_path(products[name].name)}")
    print(f"validated {len(products)} product(s)")


if __name__ == "__main__":
    main(sys.argv[1:])
