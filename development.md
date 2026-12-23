# Develop pravah-products

`main` in this repository holds configuration. Stage records live on the `deployments` branch. It has no unit tests.

## Change

Follow [getting_started.md](getting_started.md) to edit the files and regenerate the workflow.

## Test locally

`.github/workflows/validate.yml` runs on every pull request. It checks `company.yml` and `products/*.yml`, and confirms each committed release workflow matches the generator at the pinned `pipeline_revision`. To run the same check locally against a `pravah-pipeline` checkout at that pin:

```powershell
python scripts\validate.py ..\pravah-pipeline
```

The check reads `HEAD`, so commit the product file and the generated workflow before running it.

## Deploy

Commit the product file and the generated workflow together. Push `main`. On GitHub, open **Actions**, select the product workflow, and choose **Run workflow**.
