# Development branch workflow

`dev` is the working branch and should be the GitHub default branch. It contains tests, agent instructions, engineering logs, and the CI workflow. `master` is generated from `dev` after CI passes and is the only branch Render deploys.

## Branch lifecycle

The repository currently has a legacy `main` branch. Create `dev` from the current source, push it, and set `dev` as the GitHub default branch. The first successful push creates the production-only `master` branch. Keep `main` until `master` is live and collaborators and branch rules have been migrated.

1. Open pull requests against `dev`; the workflow runs Python 3.12 compilation and unit tests.
2. A successful push to `dev` runs the promotion script. `scripts/promote_master.py` copies only `.gitignore`, `Readme.md`, `app/`, `render.yaml`, `requirements.txt`, `run.py`, and `seed.py` to `master`.
3. The same workflow triggers Render and checks that `RENDER_SERVICE_URL/healthz` returns the exact promoted build ID and a successful PostgreSQL query. Until Render is provisioned and both GitHub settings are present, the workflow reports deployment as pending.
4. Do not edit `master` directly. Treat it as generated production output. Do not delete the legacy `main` branch until the deployment is live and repository settings and collaborators have been migrated.

The promotion commit uses `GITHUB_TOKEN`; deployment happens in the originating workflow because pushes made with that token do not start another workflow run.

## AI collaboration and logs

Use `.github/copilot-instructions.md` and the focused profiles in `.github/agents/` to coordinate implementation and review. Record concise, sanitized progress in `AI_PROGRESS.md` and durable engineering choices in `AI_DECISIONS.md`. Do not store prompts, transcripts, secrets, personal data, database contents, or raw user-submitted tasks.

The production promotion allowlist excludes this document, tests, scripts, agent profiles, and AI logs from `master`.

## Local validation

The production app does not have a local SQLite fallback or debug server. Unit tests inject an isolated in-memory SQLite database explicitly; production startup accepts only PostgreSQL. Run the same checks used by CI:

```bash
python -m pip install -r requirements.txt
python -m compileall -q app run.py seed.py scripts tests
python -m unittest discover -s tests -v
```
