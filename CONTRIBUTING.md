# Contributing to TaskMaster Pro

Thank you for your interest in contributing! This guide covers how branches work, how to run and verify TaskMaster Pro locally, and where to find well-scoped starter tasks.

## How Branches Work

| Branch | Purpose | Rules |
| --- | --- | --- |
| **`dev`** | Active integration branch | **All pull requests must target `dev`.** Requires passing CI (`Test production runtime`), 1 approval, `CODEOWNERS` review, and resolved review threads. |
| **`master`** | Production-only snapshot | Updated exclusively by CI/CD promotion from verified `dev` commits via [`scripts/promote_master.py`](scripts/promote_master.py). **Direct PRs to `master` are not accepted** and are automatically redirected to `dev`. |

## Getting Started

### Prerequisites

- **Python 3.12+**
- **Node.js 22+** (for running the sleep-aware form handling test)
- **Git**

### Local Setup

1. Fork this repository on GitHub and clone your fork:
   ```powershell
   git clone https://github.com/<your-username>/TaskMaster-Pro.git
   cd TaskMaster-Pro
   ```
2. Check out `dev` and create a feature or fix branch off `dev`:
   ```powershell
   git checkout dev
   git checkout -b feat/your-short-description
   ```
3. Create a virtual environment and install dependencies:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   python -m pip install -r requirements.txt
   ```
4. Set local environment variables and run the test suite to verify your setup (tests use an isolated in-memory/temp database and never require production credentials).

> **Note:** Production refuses to start without PostgreSQL (`DATABASE_URL`), `SECRET_KEY`, and initial superadmin credentials (`SUPERADMIN_USER`, `SUPERADMIN_PASS`). Never commit `.env` files, database URLs, or OAuth secrets.

## Project Structure

| Path | Description |
| --- | --- |
| `app/__init__.py` | App factory, CSRF, strict CSP, security headers, URL injection guard, `ensure_schema()`, and `/healthz` |
| `app/models.py` | SQLAlchemy models (`User`, `MessageFlare`, `Group`, `GroupMember`, `Todo`) |
| `app/decorators.py` | Role-level route protection decorators |
| `app/routes/` | Blueprints: `auth.py`, `tasks.py`, `groups.py`, `flares.py`, `admin.py` |
| `app/templates/` | Jinja2 templates (`login.html`, `index.html`, `group.html`) |
| `app/static/` | Styles (`css/app.css`) and CSP-safe scripts (`js/ui.js`, `js/service-warmup.js`) |
| `tests/` | Python `unittest` suites (`test_app.py`, `test_google_oauth.py`, `test_promote_master.py`, `test_render_health.py`) and Node test (`service-warmup.test.mjs`) |
| `scripts/` | Production promotion (`promote_master.py`), Render health check (`verify_render_health.py`), and safe push helper (`push-dev.ps1`) |
| `.github/` | CI/CD workflows, PR/issue templates, and `CODEOWNERS` |

## Checks Before Opening a PR

Run the exact same checks that CI runs on `Test production runtime`:

```powershell
python -m compileall -q app run.py seed.py scripts tests
python -m unittest discover -s tests -v
node --test tests/service-warmup.test.mjs
```

All three commands must pass before requesting review.

## Pull Request Rules

- Target **`dev`** (never `master`).
- Keep PRs small, focused, and easy to review.
- Keep JavaScript **CSP-safe** (no inline `<script>` tags or `onclick=` handlers — place logic in `app/static/js/`).
- Add or update regression tests for new logic or bug fixes.
- Do not commit secrets, credentials, or personal data.
- For larger changes or architectural refactors, open a **Feature Request** issue first to align on scope and trade-offs.

## Versioning & Releases

TaskMaster Pro follows **Semantic Versioning (`MAJOR.MINOR.PATCH`)**:

- `PATCH` (`1.0.x`): bug fixes, accessibility improvements, tests, and small polish.
- `MINOR` (`1.x.0`): backward-compatible new features and UX improvements.
- `MAJOR` (`x.0.0`): breaking schema, API, or architectural changes.

Changes are tracked under `[Unreleased]` in [`CHANGELOG.md`](CHANGELOG.md) as PRs merge into `dev`. On release, the version is bumped, `CHANGELOG.md` is finalized, and the verified promoted commit on `master` is tagged.

## Reporting Bugs & Suggesting Features

- **Bugs:** Use the [Bug Report template](.github/ISSUE_TEMPLATE/bug_report.yml).
- **Features:** Use the [Feature Request template](.github/ISSUE_TEMPLATE/feature_request.yml).
- **Security:** Use [GitHub Private Vulnerability Reporting](SECURITY.md) — never open a public issue.

## Starter Contribution Ideas

These ideas are grounded directly in the current codebase. Please comment on or open an issue before starting an intermediate item.

### Good First Issues (Small & Focused)

1. **Friendly redirects for missing tasks in `app/routes/tasks.py`**
   - Replace `db.get_or_404(Todo, ...)` in `edit_task`, `delete_task`, `complete_request`, `complete_approve`, and `complete_reject` with `db.session.get()` + info flash + redirect (matching the pattern already used for deleted groups in `app/routes/groups.py`). Add regression tests in `tests/test_app.py`.
2. **Keyboard & ARIA polish on modals and drawers**
   - Audit modals (`#editTaskModal`, `#reviewTaskModal`, `#deleteGroupModal`) and the Group Info drawer across `app/templates/index.html`, `app/templates/group.html`, and `app/static/js/ui.js` for consistent focus return, `aria-expanded` state, and Escape handling.
3. **Expand `tests/service-warmup.test.mjs` edge-case coverage**
   - Add tests for repeated clicks while `/healthz` is waking, error recovery wording, and form submissions without `data-warmup` attributes.
4. **Client-side task search / flare filter on the board**
   - Add a lightweight, CSP-safe filter bar in `app/templates/index.html` and `app/static/js/ui.js` to filter visible tasks by text or attached `MessageFlare`.
5. **Simplify repeated route guards in `app/routes/flares.py` and `app/routes/groups.py`**
   - Extract a shared `_review_user_flare(user_id, new_status, ...)` helper for `approve_user_flare` / `reject_user_flare` in `app/routes/flares.py`, and a tiny `_get_group_or_redirect()` helper for the repeated missing-group lookup/flash/redirect block in `app/routes/groups.py` (no behavior change; keep existing tests green).

### Intermediate Ideas

1. **Split `tests/test_app.py` into focused test modules**
   - Break the 1,200+ line `tests/test_app.py` into domain modules (`test_auth.py`, `test_tasks.py`, `test_groups.py`, `test_flares.py`, `test_admin.py`) with shared helpers and zero behavior change.
2. **Pagination for the History stash**
   - `app/routes/tasks.py` currently queries completed public and group tasks unbounded. Add clean pagination (keeping shared group task rules intact).
3. **Export completed History tasks (CSV / JSON)**
   - Add a role-scoped download route for completed tasks the signed-in user is allowed to view (L1/L2/L3).
4. **Schema migration tooling (Flask-Migrate / Alembic)**
   - Evaluate replacing the ad-hoc `ensure_schema()` helpers in `app/__init__.py` with versioned migrations once schema complexity grows.

## More Docs

- [Roadmap](ROADMAP.md) — planned milestones and explicit **Non-Goals**
- [Changelog](CHANGELOG.md) — release history and `[Unreleased]` work
- [Security Policy](SECURITY.md) — private vulnerability reporting and security scope
- [Code of Conduct](CODE_OF_CONDUCT.md) — community expectations (Contributor Covenant v2.1)
- [Support](SUPPORT.md) — where to ask questions, report bugs, or request features
- [License](LICENSE) — MIT License
- [GitHub Wiki](https://github.com/Omkar-Pawar-dev/TaskMaster-Pro/wiki) — quick onboarding, architecture overview, and FAQ
