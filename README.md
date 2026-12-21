# Customize pravah-products

This repository holds company settings, one product file per application, the generated workflow for that product, and the stage records. Change the files below. Do not edit a generated workflow by hand.

## Company settings

Edit `company.yml`.

| Field | What to set |
| --- | --- |
| `ghcr_organization` | The GitHub owner that holds `pravah-pipeline` and the container images. `company` is a placeholder. |
| `allowed_targets` | Targets this company allows. The demo uses `docker`. |
| `notification_channel` | The chat channel name for failure notices. |
| `default_deadline_seconds` | Company default used when a later step asks for a deadline. Each stage still sets its own `timeout_seconds`. |

`pipeline_revision` is not a company setting. Each product pins its own `pravah-pipeline` commit.

## One product

Add `products/<product>.yml`. The file name must match `product:`.

| Field | What to set |
| --- | --- |
| `pipeline_revision` | Full commit id of `pravah-pipeline` that this product calls. Forty zeros means that commit is not chosen yet. Changing this value changes only this product. |
| `repositories` | Each code repository, `rebuild_on_merge`, and an optional full commit `pin`. |
| `programs` | Each running program, its repository, dependencies, Dockerfile, and settings path. |
| `stages` | Ordered stages. A Docker stage sets `host` to the Docker context name on the deployment runner. |
| `checks` | Health address, expected status, and `retry_seconds` for that stage. |

The application repository keeps its own Dockerfile, `deploy/<program>.yml`, tests, and `.github/workflows/publish.yml`.

## Generate and commit

Generate from this repository. The `pravah-pipeline` `scripts` folder holds the freeze, assemble, stage, and verify job entries.

From this repository:

```powershell
python scripts\generate_workflow.py <product>
```

For this service:

```powershell
python scripts\generate_workflow.py pravah-demo-service
```

The script reads `pipeline_revision` from the product file and `ghcr_organization` from `company.yml`. It installs that `pravah-pipeline` commit, then writes the workflow.

Commit `products/<product>.yml` and `.github/workflows/<product>.yml` together. Push `main`. Pushing does not deploy.

## Deployment runner

Register a self-hosted runner on this repository by following GitHub's instructions for adding a self-hosted runner. The stage job uses `runs-on: self-hosted`. Create a Docker context whose name matches the stage `host`. The application publish workflow stays on `ubuntu-latest`.

## What still blocks a release

- `pipeline_revision` must be a real `pravah-pipeline` commit that contains `freeze.yml`, `assemble.yml`, and `stage.yml`.
- The build job still exits 1. It must build each program image, push it to GHCR, and upload the digest.
- The deployment runner must be online, and Docker must be able to pull the image.
