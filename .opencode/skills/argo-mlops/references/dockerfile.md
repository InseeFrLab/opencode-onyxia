# Packaging a project into a reproducible image

A model that runs in an Argo workflow or a deployment must be **replayable
identically** by a third party, on another service, without manual
configuration. The image pins the system; the lockfile pins the libraries.

## The four pillars of reproducibility

1. **Code under Git** — all the code, nothing but the code (no data, no
   secrets); `.gitignore`, commits and PRs: `git-workflow-ds` skill.
2. **Pinned environment** — `uv.lock` (Python) or `renv.lock` (R) committed;
   a `Dockerfile` pins the system too.
3. **Externalized data** — on S3/MinIO, never in the repository; paths
   parameterized (config), not hard-coded (`onyxia-storage-s3` skill).
4. **Declarative execution** — a pipeline (`targets` in R, or Argo
   orchestration) rather than a series of notebook cells to run in the right
   order.

## Dockerfile from the Insee images

Start from a base image in the Insee catalog, which already contains R/Python
and data science tooling preconfigured for S3:

```dockerfile
FROM inseefrlab/python-datascience:latest
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen
COPY . .
CMD ["uv", "run", "python", "scripts/train.py"]
```

The image is rebuilt and published by CI (GitHub Actions); it is then reused
by Argo workflows and deployments (`argo-mlops` skill).

## Parameterization

Centralize parameters (S3 paths, hyperparameters, experiment names) in a
configuration file (`conf/config.yaml`) or as command-line arguments. The
same code must run in dev and in prod by changing only the config.

## Secrets

Credentials always arrive as environment variables; project-specific secrets
go into **Vault** — details, CLI and injection: `vault-secrets-onyxia` skill.

## Reference

- Complete guide "Mise en production de projets data science" (putting data
  science projects into production):
  https://ensae-reproductibilite.github.io/website
- R project structure & quality (utilitR, Insee): https://book.utilitr.org
- Onyxia user guide: https://docs.onyxia.sh/user-doc/user-guide
