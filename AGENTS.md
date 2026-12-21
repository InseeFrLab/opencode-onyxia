# Project context — Data science on Onyxia

This repository is worked on from an interactive service (VSCode, Jupyter or RStudio)
launched on **Onyxia** — the data science platform developed by Insee,
deployed here on the **SSP Cloud** (`datalab.sspcloud.fr`). All agents
must know and leverage this environment rather than proposing
"generic cloud" solutions.

## Guiding principles
- **Reproducibility first**: everything must be replayable identically
  (lockfiles, containers, declarative pipelines, data on S3, code under Git).
- **Open source**: R, Python, Quarto, Git; no proprietary dependency.
- **Confidentiality**: on the public instance, only public / non-sensitive
  data is allowed. Never write a secret in plain text in the code.
  The LLMs used here are **self-hosted on the platform**: data sent
  to the agents stays within the sspcloud perimeter.
- **From prototype to production**: we target the full MLOps cycle
  (experimentation → packaging → deployment → monitoring).

## Platform: what is already provided and preconfigured
- **Kubernetes** underneath; each service is a *Helm chart* from the catalog
  (`inseefrlab/...`). Two URL conventions coexist:
  - `https://user-<namespace>-<id>.user.lab.sspcloud.fr`: **auto-generated** URL
    of a service launched from the catalog (MLflow, VSCode, Jupyter…);
  - `https://<chosen-name>.lab.sspcloud.fr`: hostname **declared yourself** in
    a custom `Ingress` (e.g. prediction API deployed via GitOps with ArgoCD).
- **S3 storage = MinIO** (compatible with Amazon's S3 API). The personal bucket
  is named after the username. The `diffusion/` folder at the root of a bucket
  is **readable by all** users (sharing mechanism).
- **Vault** for secrets (tokens, passwords), injected as environment
  variables into services (details in the `vault-secrets-onyxia` skill).
- **MLflow**: shared instance for experiment tracking and the model
  registry (metadata in PostgreSQL, artifacts on MinIO).
- **Argo Workflows** (orchestration of parallel tasks on K8s) and **ArgoCD**
  (continuous deployment via GitOps) for industrialization.
- **duckdb** available in all interactive services; prefer it for
  processing large data (Parquet, lazy reading).

## Automatically injected environment variables
READ from the environment, NEVER hard-code:

| Variable | Role |
|---|---|
| `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN` | temporary S3/MinIO token |
| `AWS_DEFAULT_REGION` | region (often `us-east-1` on the MinIO side) |
| `AWS_S3_ENDPOINT` | MinIO host (e.g. `minio.lab.sspcloud.fr`) |
| `MLFLOW_TRACKING_URI` | set when an MLflow service is running |
| `MLFLOW_S3_ENDPOINT_URL` | S3 endpoint for MLflow artifacts |
| `VAULT_ADDR`, `VAULT_TOKEN` | access to the Vault server (secrets) |
| `VAULT_MOUNT`, `VAULT_TOP_DIR` | mount point and root folder of your secrets (`vault-secrets-onyxia` skill) |

> **S3 token expiration (7 days)**: an expired token causes a **403** error
> on MinIO and the service shows up in red in "My services". Remedies:
> relaunch a service (new token) or re-inject fresh tokens. If an agent
> sees a 403 on S3, suspect expiration before any other diagnosis.

## Data access

SSP Cloud MinIO endpoint: `https://minio.lab.sspcloud.fr` (= `$AWS_S3_ENDPOINT`).
**Onyxia rule**: do not download files into the container, **ingest the
data directly into memory** from S3; only copy locally if necessary.
Recipes (Python `s3fs`/`duckdb`, R `duckdb`/`aws.s3`, `aws s3` CLI): the
`onyxia-storage-s3` skill.

## Expected working conventions
- Python: project managed with **`uv`** (`pyproject.toml` + `uv.lock`), formatted/linted
  with **`ruff`**, tested with **`pytest`**. Prefer `polars`/`duckdb` for large data volumes.
- R: environment pinned with **`renv`**, pipelines with **`targets`** only if strictly necessary, tests with
  **`testthat`**, `tidyverse`/`styler` style.
- Data: no large files in Git → everything on S3; parameterized paths.
- Documentation and reporting: **Quarto**.
- No secret committed. No data in the repository.

## Git workflow (all agents)

Small, regular, reviewable commits on a branch; nothing leaves the pod without the user.

- **Work on a topic branch.** If the repository is on its default branch (`main`/`master`), create
  `feat/<topic>` or `fix/<topic>` before the first commit. Never commit directly on the default branch.
- **Commit regularly**: one atomic commit per verified, coherent step — not one big commit at the end.
  Imperative message with a `feat:` / `fix:` / `docs:` / `refactor:` / `test:` / `chore:` prefix, first
  line ≤ 72 characters.
- **Name the model as co-author.** The last line of every commit message is
  `Co-Authored-By: <model id> (opencode) <noreply@opencode.ai>`, with the model id stated in your system
  prompt (`Model ID: ...`), e.g. `Co-Authored-By: qwen3-8-27b (opencode) <noreply@opencode.ai>`.
- Before any commit, branch, PR/MR or `.gitignore` change, load the `git-workflow-ds` skill.
- **Never push, force-push or rewrite history** (`rebase`, `commit --amend`, `reset --hard`,
  `filter-repo`) without asking the user first — the permissions make these commands ask.
- Run only the checks the change needs (the targeted test, lint or render), not the whole suite each time.

## Rendering reports (Quarto)

Rendering is where projects most often break on Onyxia: render inside the
project environment (`uv run quarto render report.qmd`, never bare
`quarto render`), and follow the `quarto-publication` skill — it holds the
toolchain requirements, the Jupyter cell-option dialect, the figure and
inline-value patterns, and a known-good template.

## Data integrity — non-negotiable

- **Every number, table and value in a report is computed from the data at
  render time.** Never transcribe, guess, or hard-code figures into the
  document or a `params`/YAML file. A precomputed value must come from a
  reproducible pipeline artifact, not be typed by the agent.
- Before reporting a statistic, sanity-check unit and range (a monthly median
  disposable income is in €, not thousands; a rate is in %). Encode these as
  `pandera`/`pointblank` checks (skill `data-validation`).
- If two computations disagree, STOP and reconcile — report neither number
  until the discrepancy is understood.
- **Stream from S3 first, copy locally last** (see `onyxia-storage-s3`).

## Internal references (authoritative)
- SSP Cloud platform docs: https://docs.sspcloud.fr
- Onyxia user guide: https://docs.onyxia.sh/user-doc/user-guide
- **R** — utilitR (Insee best practices): https://book.utilitr.org
- **Python** — "Python pour la data science" (Python for data science, L. Galiana): https://pythonds.linogaliana.fr
- MLOps: https://github.com/InseeFrLab/formation-mlops
- Production deployment / reproducibility: https://ensae-reproductibilite.github.io/website
- Data science Docker images: https://github.com/inseefrlab/images-datascience

When a task falls within a tooled domain, **load the corresponding skill**
(`onyxia-storage-s3`, `duckdb`, `mlflow-tracking`, `argo-mlops`, `r-datascience`,
`python-datascience`, `quarto-publication`, `data-validation`, `geodata`,
`vault-secrets-onyxia`, `git-workflow-ds`, `onyxia-diagnostics`,
`onyxia-security-audit`, `insee-public-data`) before producing code.
