# Getting started with pravah-products

This repository holds company settings, one product file per application, the generated workflow for that product, and the stage records. Change the files below. Do not edit a generated workflow by hand.

Read [development.md](development.md) to change, test, and start a release from this checkout.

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

## Router

`route.yml` listens for `repository_dispatch` events of type `pravah-publication`. It selects every product whose repository entry uses `rebuild_on_merge: true` for the published repository, then dispatches that product workflow on `main` with `repository` and `commit` inputs.

Each product file must pin the same `pipeline_revision` while `route.yml` is in use. After you add router support in `pravah-pipeline`, push that commit, set every product pin to it, and push `route.yml` with this repository.

In each application repository that publishes on merge, add a repository secret named `PRAVAH_ROUTER_TOKEN`. Use a classic personal access token that can dispatch events to this repository. The publish workflow sends the event after it creates a new `sha-<commit>` tag.

A manual **Run workflow** on a product still works without a publication event. Leave `repository` and `commit` empty to freeze the newest published commits.

## Update a product to a new pravah-pipeline commit

Each product calls the `pravah-pipeline` commit named in its `pipeline_revision`. Pushing a new `pravah-pipeline` commit does not change any product. Update one product at a time.

If the `pravah-pipeline` commit you want is already on GitHub, skip step 1.

1. If you changed the `pravah-pipeline` library and that commit is still local, push it to GitHub.
2. Copy the full 40-character commit id.
3. Set `pipeline_revision` in `products/<product>.yml` to that commit id.
4. From this repository, regenerate the workflow.

   ```powershell
   python scripts\generate_workflow.py <product>
   ```

   For this service:

   ```powershell
   python scripts\generate_workflow.py pravah-demo-service
   ```

   The script installs `pravah-pipeline` at `pipeline_revision` from `https://github.com/<ghcr_organization>/pravah-pipeline.git`. It then writes `.github/workflows/<product>.yml`.

5. Confirm the generated file still starts with the line that says not to edit it.
6. Commit `products/<product>.yml` and `.github/workflows/<product>.yml` together.
7. Push `main`.

If you change `pipeline_revision` and skip the regenerate step, the validate job fails. Pushing `main` does not deploy. After the new workflow is on `main`, start a release with **Run workflow** on that product.

The same regenerate, commit, and push steps apply when you change repositories, programs, stages, or checks in the product file.

## Deployment runner

Register a self-hosted runner on this repository by following GitHub's instructions for adding a self-hosted runner. The build job and the stage job use `runs-on: self-hosted`. Create a Docker context whose name matches the stage `host`. The application publish workflow stays on `ubuntu-latest`.

## What still blocks a release

- `pipeline_revision` must name a `pravah-pipeline` commit that is already on GitHub.
- The committed workflow must be the file generated from that pin. The current `pravah-demo-service` workflow still pins `9b17cc4e41a66affef8ff4bab0fae3cc91ee06bd`, and that commit's build job exits 1.
- Each repository name in the product file must be the GitHub `owner/name`. Freeze clones that name.
- The self-hosted runner must be online. The build job and the stage job both use `runs-on: self-hosted`.
- Docker on the deployment runner must be able to pull the image.
