# Changelog

All notable changes to TaskMaster Pro are documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Planned
- None queued currently — see [`ROADMAP.md`](ROADMAP.md) for `1.0.x` and `1.1.0` items.

### Added
- **"Working on it" task claiming (`1.0.0`):** `TaskWorker` model and `Todo.max_workers` (`1` default, `2`, `3`, `5`, or `All`/unlimited), global 3-task cap per user across Public Board & Groups (counting `active` + `pending_approval`), compact global **Working on** box above the task list (`X/3` counter + quick **Stop**), per-task worker chips & manager force-remove, lowering-limit guard, and unchecked-by-default **free workers on reject** checkbox in `#reviewTaskModal`.
- Contributor governance & onboarding files: `SECURITY.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `CHANGELOG.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`, and `.github/workflows/block-master-prs.yml`.
- Optional `.deslop/` ignore entry in `.gitignore`.

### Changed
- Updated stale 48-hour auto-expiry copy in `Readme.md` to reflect optional deadlines, urgency pills, groups, flares, and completion/History workflows.
- Aligned `.github/workflows/ci-cd.yml` branch triggers to `[master, dev]`.

## [1.0.0-rc1] - 2026-12-27

Baseline feature-complete release prior to the `1.0.0` "Working on it" task button update.

### Added
- Shared task board with quick-add composer, inline editing, and light/dark theme toggle.
- Optional task deadlines (`due_at`) with countdown presets, **Nearing Deadline** sort view, and accessible urgency pill ramp.
- Groups CRUD (`L2+` management, member management, optional **Also show on Public Board** sharing) and atomic type-to-confirm safe group deletion.
- Message flares (up to 3 per task) and moderated user role flares with an approval queue.
- Task completion request/approve/reject workflow with a dedicated **History** stash (Public vs. Groups).
- Self-service `L1` signup and optional Google OAuth (OIDC with state/nonce/S256 PKCE, verified email, explicit `L1`/`L2` account linking).
- Synchronizer CSRF protection, strict CSP, security headers, global URL injection guard, timing-safe password checks, and 12-hour HTTPS-only sessions.
- Free-tier Render deployment blueprint (`render.yaml`), `/healthz` build/DB check, and sleep-aware form preflight (`service-warmup.js`).

### Removed
- Stale 48-hour automatic task expiry (replaced by optional deadlines and completion/History workflow).
- Privileged `POST /create_user` endpoint (public account creation goes through password or Google sign-up).
