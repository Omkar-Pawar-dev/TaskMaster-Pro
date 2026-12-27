# Development branch workflow

`dev` is the working branch and should be the GitHub default branch. It contains tests, agent instructions, engineering logs, and the CI workflow. `master` is generated from `dev` after CI passes and is the only branch Render deploys.

## Branch lifecycle

The repository currently has a legacy `main` branch. Create `dev` from the current source, push it, and set `dev` as the GitHub default branch in **Settings → General → Default branch**. The first successful push creates the production-only `master` branch. Keep `main` until `master` is live and collaborators and branch rules have been migrated.

1. **Plan & align first:** For `/plan`, `/grill-me`, or cross-cutting discussions, do not edit source files until approved. Break work into small, independent, verifiable steps.
2. **Branch off `dev`:** Create a `feat/...`, `fix/...`, `docs/...`, or `chore/...` branch off `dev` — never commit directly to `dev`, `master`, or `main`. Run full local checks, commit on the branch, and merge `--no-ff` back into `dev`.
3. **Push one step at a time:** Never push to `origin` without explicit user permission. After merging into local `dev`, use `.\scripts\push-dev.ps1` (interactively with `[y/N]`, or `.\scripts\push-dev.ps1 -TargetRef <commit-sha> -AutoConfirm` after explicit chat approval). Local soft push guards (`pushRemote = no-push`) protect `master` and `main`.
4. **Pull requests & CI:** Open pull requests against `dev`; the workflow runs Python 3.12 compilation, unit tests, and Node sleep-aware form tests.
5. **Promotion:** A successful push to `dev` runs `scripts/promote_master.py`, which performs an exclusion-based incremental sync (modeled on `quiz-platform`) from `dev` to `master`, excluding dev-only files, logs, tests, scripts, IDE/agent configs, and caches, and generating a deterministic `BUILD_ID`.
6. **Deploy verification:** The same workflow triggers Render and checks that `RENDER_SERVICE_URL/healthz` returns the exact promoted build ID and a successful PostgreSQL query. While Render builds and rolls over from a previous build, temporary startup/sleep/DB errors, or stale `build_id` responses, verification retries for up to five minutes; missing endpoints (HTTP 404) or invalid JSON fail immediately.
7. **Do not edit `master` directly.** Treat it as generated production output. Do not delete the legacy `main` branch until the deployment is live and repository settings and collaborators have been migrated.

The promotion commit uses `GITHUB_TOKEN`; deployment happens in the originating workflow because pushes made with that token do not start another workflow run.

## AI collaboration and logs

Use `.github/copilot-instructions.md` and the focused profiles in `.github/agents/` to coordinate implementation and review.

- **`AI_PROGRESS.md`:** Update **both** the top-level Build Progress table and the Details section on every completed step (include branch, commit SHA, exact test counts, push/promotion status, and any Future Evolution Agenda items).
- **Post-feature & post-cutoff audit:** Every time a feature is finished or a chat resumes after a model/token-limit cutoff, inspect `git status`, `git diff`, and `git log --oneline -n 15`. Verify that every recent commit is reflected in `AI_PROGRESS.md` (table + details), `AI_DECISIONS.md`, and `USER_FLOWS.md` (backfill any missing entries), and check for and fix any rough patches/half-written code left by a restart before running the full test suite.
- **Context-switch preservation & stale-idea tags:** Before switching direction to another task, log discussed points, trade-offs, and open questions under **Future Evolution Agenda** in `AI_PROGRESS.md`. Tag paused or affected ideas (`[ACTIVE]`, `[PAUSED]`, `[STALE — review before building]`, `[SEMI-IMPLEMENTABLE — check impact]`) with a 1-line reason, and ask what should change before implementing them later.
- **`AI_DECISIONS.md`:** Record durable engineering and UX choices concisely.
- **`USER_FLOWS.md`:** Update on every code change that adds, removes, or changes any user-facing screen, control, navigation path, or interaction flow.

Do not store prompts, transcripts, secrets, personal data, database contents, or raw user-submitted tasks. The production promotion allowlist excludes this document, `USER_FLOWS.md`, tests, scripts (including `scripts/push-dev.ps1`), agent profiles, and AI logs from `master`.

## No-cost hosting setup

The Render Blueprint uses the free web-service tier and requires an external PostgreSQL URL. Create a database on a free-tier PostgreSQL provider such as Neon, then provide its TLS-enabled connection URL as the Blueprint's `DATABASE_URL` value. Configure the Render deploy hook and public service URL in GitHub Actions as documented in `Readme.md`.

This is a best-effort no-cost configuration, not a lifetime price guarantee. Free plans have quotas, can sleep or pause, and may change or be discontinued. The Render free service cold-starts after inactivity; a continuously available production SLA is not available at guaranteed zero cost.

## Local validation

The production app does not have a local SQLite fallback or debug server. Unit tests inject an isolated in-memory SQLite database explicitly; production startup accepts only PostgreSQL. Run the same checks used by CI (PowerShell 5.1-compatible — avoid `&&`/`||`):

```powershell
python -m pip install -r requirements.txt
python -m compileall -q app run.py seed.py scripts tests
python -m unittest discover -s tests -v
node --test tests/service-warmup.test.mjs
```

The Google OAuth live smoke test is opt-in and targets the deployed app, whose
client credentials stay in Render. Set `GOOGLE_OAUTH_LIVE_URL` to the service
origin to verify that `/login/google` redirects to Google's authorization
endpoint with state and S256 PKCE, then run:

```powershell
$env:GOOGLE_OAUTH_LIVE_URL = "https://<your-service-host>"
python -m unittest discover -s tests -p test_google_oauth.py -v
Remove-Item Env:GOOGLE_OAUTH_LIVE_URL
```

This smoke test does not complete interactive consent or verify a token
exchange; finish a real sign-in in the browser to validate the full flow.
