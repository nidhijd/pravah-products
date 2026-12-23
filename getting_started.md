# Getting started with pravah-products

This repository holds company settings, one product file per application, and the generated workflow for that product on `main`. Deployment stage records live on the `deployments` branch. Edit the YAML and regenerate workflows. Do not edit a generated workflow by hand.

For day-to-day development on this repo, see [development.md](development.md).

## How the workflows connect

Pravah uses three workflow layers. Layers **1** and **3** scale with your apps and products. Layer **2** is a single shared workflow.

```mermaid
flowchart TB
  subgraph one["1. Per-repo publish — many"]
    pubA["app repo A · publish.yml"]
    pubB["app repo B · publish.yml"]
    pubMore["more app repos …"]
  end

  event["pravah-publication event"]

  subgraph two["2. Common router — one"]
    route["pravah-products · route.yml"]
  end

  subgraph three["3. Per-product deployment — many"]
    prodA["product A · workflows/A.yml"]
    prodB["product B · workflows/B.yml"]
    prodMore["more products …"]
  end

  pubA --> event
  pubB --> event
  pubMore -.-> event
  event --> route
  route --> prodA
  route --> prodB
  route -.-> prodMore
```

- **Publish (many)** — one `publish.yml` per application repository. Tags `sha-<commit>` and may send a publication event.
- **Router (one)** — only `route.yml` on `pravah-products`. Routes each publication to the right product workflows.
- **Product pipeline (many)** — one generated workflow per `products/<product>.yml`. Build, deploy, and checks.

## Company settings

Edit `company.yml`.

| Field | What to set |
| --- | --- |
| `ghcr_organization` | GitHub owner for `pravah-pipeline` and container images. |
| `allowed_targets` | Deploy types you allow (for example `docker`). |
| `notification_channel` | Logical channel name for deploy alerts (maps to webhook config below). |
| `default_deadline_seconds` | Company default when a job needs a deadline. |

Each product pins its own `pipeline_revision`. That is not set in `company.yml`.

**Slack or Teams:** add repository secret **`PRAVAH_NOTIFICATION_WEBHOOK`** on `pravah-products` (incoming webhook URL). Failures and a successful run end use it. Runner env vars still work as a fallback; see `pravah-pipeline` notify docs in code.

## Add a product

Create `products/<product>.yml`. The file name must match `product:`.

| Field | What to set |
| --- | --- |
| `pipeline_revision` | Full 40-character `pravah-pipeline` commit id. |
| `repositories` | Each app repo, `rebuild_on_merge`, and optional `pin`. |
| `programs` | What runs, which repo, Dockerfile, and `deploy/...` settings path. |
| `stages` | Ordered list. Each stage deploys and checks; the next stage runs only after the previous one passes in the same workflow run. For Docker, `host` is the Docker context name on your runner. Optional `program_settings` points a program at another `deploy/*.yml` in that program's repository for this stage only. |
| `checks` | How you prove the stage is healthy after deploy (per stage). |

Each application repo needs its own Dockerfile, `deploy/<program>.yml`, tests, and `.github/workflows/publish.yml`.

## Self-hosted runner

Pravah requires a [self-hosted runner](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/about-self-hosted-runners) for this repository. Generated product workflows run **build** and **stage** jobs on `runs-on: self-hosted`. Validate, freeze, assemble, and route jobs still use GitHub-hosted runners.

Register the runner on **pravah-products** (not on each application repo). Follow GitHub’s guide to [add a self-hosted runner](https://docs.github.com/en/actions/hosting-your-own-runners/managing-self-hosted-runners/adding-self-hosted-runners) to this repository. Keep the runner online when you release.

On the same machine:

- Install Docker and ensure the runner user can run `docker`.
- Create a Docker context per stage `host` in the product file (for example `pravah-demo-pre-prod` and `pravah-demo-prod`). Stage deploy uses `docker --context <host>`. Context names are labels only: if two contexts point at the **same** Docker daemon, they share one host port space. Use alternate `deploy/*.yml` files and `program_settings` when both stacks run on one machine at once.

Application **Publish** workflows stay on `ubuntu-latest` and do not use this runner.

## First release

1. Set `pipeline_revision` to a `pravah-pipeline` commit that is already on GitHub.
2. Regenerate the workflow and commit it with the product file:

   ```powershell
   python scripts\generate_workflow.py <product>
   ```

3. Set up the [self-hosted runner](#self-hosted-runner).
4. Push `main` and start the product workflow from GitHub **Actions** (empty `repository` and `commit` inputs use the latest published commits).

## Merge-to-main releases (router)

Optional. See [How the workflows connect](#how-the-workflows-connect). When the router is on, merge to an app’s `main` starts the product pipeline.

Setup:

1. Push `route.yml` on `main` here. Use a `pravah-pipeline` commit that includes `route_job.py`.
2. Use the same `pipeline_revision` in every product file while the router is enabled (`scripts/pipeline_pin.py` enforces this).
3. On each app repo, add Actions secret **`PRAVAH_ROUTER_TOKEN`**: a PAT that can dispatch events to this repository (classic token with **`repo`** scope is the usual choice for private repos).

Helpers:

- `gh secret set PRAVAH_ROUTER_TOKEN --repo <owner>/<app> --body <token>`
- `python scripts\set_router_secrets.py` — sets the token on every `rebuild_on_merge` repo from product files (`ROUTER_PAT` or `GITHUB_TOKEN` with admin access; use `--dry-run` to list repos)

## Change the pipeline version for one product

Pushing `pravah-pipeline` does not update products. Per product:

1. Push the new `pravah-pipeline` commit to GitHub if needed.
2. Set `pipeline_revision` in `products/<product>.yml`.
3. Run `python scripts\generate_workflow.py <product>`.
4. Commit the product file and `.github/workflows/<product>.yml` together and push `main`.

If you change the pin and skip regenerate, the validate job fails. The same regenerate step applies when you change programs, stages, or checks.

## Before a release will work

- `pipeline_revision` points at a real commit on GitHub.
- The workflow on `main` was generated from that pin.
- Repository names in the product file match GitHub `owner/name`.
- The self-hosted runner is online and Docker can pull from GHCR.