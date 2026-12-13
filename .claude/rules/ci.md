---
paths:
  - ".github/**"
  - "Dockerfile"
  - ".dockerignore"
  - ".pre-commit-config.yaml"
  - ".gitleaks.toml"
---

- Workflows set top-level `permissions: contents: read` and widen only per
  job, only as far as needed.
- Third-party actions are pinned to a full commit SHA with the version in
  a trailing comment (`uses: owner/action@<sha> # vX.Y.Z`). Container
  images are pinned by tag and digest. Dependabot keeps both current.
- `actions/checkout` uses `persist-credentials: false`.
- Python steps use `astral-sh/setup-uv` with a pinned uv version and
  `uv sync --locked`. Never `pip install`.
- Secrets reach workflows only as `${{ secrets.NAME }}` in a step's `env`,
  never in `run:` text or `with:` inputs that get logged. Non-secret
  settings use `${{ vars.NAME }}`.
- `digest.yml` keeps `concurrency: digest` with `cancel-in-progress: false`
  so two runs never send at once.
- Tool choices for scanning are decided (see `security.md`): Semgrep CE,
  Bandit, pip-audit, gitleaks. GitHub CodeQL is not used because code
  scanning on private repositories needs a paid plan.
- The Dockerfile copies uv from a pinned image, installs with
  `uv sync --locked --no-default-groups` (no dev tools, no vector store),
  runs as a non-root user and bakes in no secrets.
- pip-audit audits every dependency group, including `vector`.
