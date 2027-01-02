# AI-assisted engineering decisions

Record durable implementation and workflow decisions so future sessions can understand why the repository is structured as it is. Do not use this file as a transcript.

## 2026-12-26 — CI and agent collaboration

- Use GitHub Actions to run compile checks and the standard-library `unittest` suite on Python 3.10 and 3.12 for pull requests and pushes.
- Trigger Render deployments only from `main` or `master`, after CI passes, using the `RENDER_DEPLOY_HOOK_URL` repository secret. Missing configuration skips deployment with a notice.
- Use repository Copilot instructions and focused orchestrator, implementer, and reviewer profiles for in-repository agent collaboration; repository-hosted Copilot Automations are not enabled.
- Keep durable AI notes as sanitized progress and decision summaries. Keep transient CI diagnostics in GitHub Actions and never commit prompts, secrets, personal data, or raw user content.

## 2026-12-26 — Production branch and runtime

- Treat `dev` as the working branch and `master` as production output. After CI passes on `dev`, promote only the application, runtime dependencies, Render Blueprint, entrypoint, seed code, and production README.
- Render deploys `master` only after CI; automated deployment verifies `/healthz`, which checks the PostgreSQL connection.
- Production requires PostgreSQL, a configured session secret, and initial superadmin credentials. SQLite is permitted only through explicit test configuration; the production app has no SQLite or debug-server fallback.
- Use Render's free web tier with an external free-tier PostgreSQL provider as a no-cost best effort. Providers can change free-tier limits or availability; no lifetime-free guarantee is possible. Repository changes do not provision services.
- Normalize accepted PostgreSQL URL driver schemes to `postgresql+psycopg2`, matching the pinned installed driver and avoiding deployment failures when providers supply a psycopg 3 URL.
- Make deployment health verification fail immediately when a live service returns a stale build or lacks the health endpoint. Retry only transient network, startup, and database failures, bounded to three minutes.

## 2026-12-27 — Pin Authlib's requests client dependency

- Include `requests` as a direct runtime dependency because Authlib's Flask requests integration imports it during Google OAuth initialization; production startup must not rely on an undeclared optional dependency.

## 2026-12-26 — Project-local Neon agent setup

- Keep Neon MCP configuration project-local in `.vscode/mcp.json` and use OAuth so no Neon API key or credential is committed.
- Install Neon skills into `.agents/skills` with `skills-lock.json` for reproducible project-level agent guidance.
- Keep all Neon agent tooling on `dev`; the production promotion allowlist intentionally excludes it.

## 2026-12-26 — Coding with Omkar workflow alignment

- Keep the existing `AI_PROGRESS.md` and `AI_DECISIONS.md` filenames to preserve history and references, while adding a dev-only `USER_FLOWS.md` and expanding `AI_PROGRESS.md` with both a Build Progress summary table and a Details section (including standing policies and future evolution items).
- Enforce feature/fix/docs branches off `dev` merged with `--no-ff` instead of committing directly to `dev`, `master`, or `main`.
- Provide `scripts/push-dev.ps1` for explicit, one-step-at-a-time pushes to `origin/dev`, paired with local soft push guards (`pushRemote = no-push`) on `master` and `main`.
- Keep all workflow docs and `scripts/push-dev.ps1` strictly on `dev`; `scripts/promote_master.py` continues to exclude them from public `master`.

## 2026-12-26 — Exclusion-based promotion & deploy rollout verification

- Rewrite `scripts/promote_master.py` to use an exclusion-based incremental sync modeled on `quiz-platform/scripts/promote-master.mjs` (diff-only writes, stale file/empty dir pruning, dev/AI docs and caches excluded, deterministic `BUILD_ID` generated from promoted files).
- Export `build_id` from the `promote-master` job outputs in `.github/workflows/ci-cd.yml` so `deploy-render` receives `EXPECTED_BUILD_ID` on push-triggered deployments.
- Allow `scripts/verify_render_health.py` to retry when `/healthz` is still serving the previous build during a Render rollout (up to 300 seconds), while continuing to fail immediately on HTTP 404/non-5xx errors or invalid JSON responses.

## 2026-12-26 — Preserve PostgreSQL password when normalizing URLs

- Use `URL.render_as_string(hide_password=False)` instead of `str(url)` in `app/__init__.py`, because SQLAlchemy 2.0 masks passwords as `***` in `URL.__str__()`. Cover this with a regression test on `create_app()`.

## 2026-12-26 — Automatic role sign-in & cohesive design system

- Remove the mandatory role dropdown from `/login` and resolve `user.role_level` directly from the database (while retaining dedicated `role=0` Guest access and supporting optional legacy `role` POST values).
- Remove hardcoded credential hints from `login.html` and always render categorized flash alerts (`error`, `success`, `info`) with proper ARIA live roles.
- Replace inline browser `confirm()` dialogs and broken nested `<form>` tags in `index.html` with sibling forms and reusable Bootstrap confirmation / password-reset modals backed by a shared `app/static/css/app.css` token stylesheet.

## 2026-12-26 — Self-service L1 accounts & owner-scoped task CRUD

- Expose `POST /register` from the `/login` **Create Account** tab, hardcoding `role_level = 1` server-side so visitors cannot self-escalate privileges.
- Scope Level 1 edit/delete permissions via `_can_manage_task(task)` in `app/routes/tasks.py` (`task.user_id == session["user_id"]`), keeping other users' tasks read-only in both API and UI.

## 2026-12-26 — Zero-dependency CSRF, strict CSP, and SQLi hardening

- Implement synchronizer CSRF tokens directly in `app/__init__.py` using `secrets.token_urlsafe(32)` and `hmac.compare_digest` rather than adding extra runtime dependencies.
- Move template inline scripts into `app/static/js/ui.js` so `Content-Security-Policy` enforces `script-src 'self' https://cdn.jsdelivr.net` without `'unsafe-inline'`.
- Keep all queries strictly ORM-parameterized, strip null bytes, enforce schema-aligned length caps, run dummy password verification for unknown usernames on `/login`, and protect these guarantees with dedicated `SecurityTests`.

## 2026-12-26 — Revert WhatsApp chat pivot back to TaskMaster Pro

- Revert merge commit `24cce5e` (`feat/whatsapp-chat`) via a new `revert/whatsapp-chat` branch rather than force-pushing `origin/dev`, keeping the repository focused on the hardened TaskMaster Pro task board (`6b85444` baseline).

## 2026-12-26 — CSP-safe Light / Dark theme toggle & updated README

- Implement theme switching via Bootstrap's `data-bs-theme` attribute, semantic CSS tokens in `app/static/css/app.css`, and external event handling in `app/static/js/ui.js` (persisted in `localStorage` with `prefers-color-scheme` fallback) so no inline scripts violate the strict `Content-Security-Policy`.
- Document the live Render deployment URL (`https://taskmaster-pro-nkbe.onrender.com/`) and all shipped security/UX capabilities in `Readme.md` as well as inside the app's Account tab and sign-in help disclosure.

## 2026-12-26 — Optional deadlines, urgency ramp, and idempotent schema helper

- Replace 48-hour auto-deletion with optional `Todo.due_at` deadlines (exact UTC date/time or countdown presets) and a secondary `?sort=deadline` view so tasks never vanish unexpectedly.
- Use an accessible 5-tier urgency pill ramp (`neutral` grey → `upcoming` yellow → `soon` orange → `due` red → `long-overdue` deep brown/black) paired with icons and plain text labels in both Light and Dark themes.
- Add an idempotent `ensure_schema()` helper in `app/__init__.py` invoked right after `db.create_all()` so existing Neon PostgreSQL tables safely gain new columns without requiring Alembic.

## 2026-12-26 — Allowlisted Message & User Flares with approval gate

- Store message flares as reusable L2+-managed `MessageFlare` records attached via `todo_flare` (hard-capped at 3 per task server-side and client-side).
- Store a single role flare per `User` with `flare_status` (`none|pending|approved|rejected`) so editing a flare immediately resets it to `pending` and hides it publicly until L2+ re-approves.
- Restrict flare colors to a fixed allowlist (`indigo`, `emerald`, `amber`, `rose`, `sky`, `slate`) styled via CSS tokens so user input can never inject raw CSS.

## 2026-12-26 — Scoped Groups hidden from Guests with selective public sharing

- Gate all group routes with `@requires_level(1)` and hide the **Groups** tab completely from Guests (L0); enforce `can_view_group()` and `can_manage_group()` server-side so L1 only sees joined groups and L2 can only edit/manage groups they created (L3 can manage all).
- Store `Todo.group_id` (nullable) and `Todo.is_public` (default `True`) so group tasks remain private unless the publisher opts into **"Also show on Public Board"**. Keep safe group deletion for Phase 5.

## 2026-12-26 — Two-step task completion & separated History stash

- Keep `completed` tasks on `Todo` with `status` (`active | pending_approval | completed`), requester/approver IDs, timestamps, and optional `review_note` so completed history retains full metadata (flares, deadline, group, author) without duplicating tables.
- Require L2+ confirmation for public tasks and strictly **group creator L2** (or L3) confirmation for group tasks. Archive completed tasks in the **History** tab keeping **Public** (`group_id IS NULL`) and **Groups** (`group_id IN visible_group_ids`, even when shared publicly) strictly separated.

## 2026-12-27 — High-friction atomic group deletion

- Require both client-side (button unlock in `ui.js`) and server-side exact match of `group.name` before deleting a group, paired with explicit routing choices for pending tasks (`public`, `delete`, or `move` to a group where the creator belongs with `is_public` reset to `False`) and completed tasks (`public_history` or `delete`).
- Perform all reassignments, deletions, and group removal inside one atomic SQLAlchemy transaction with rollback on failure.

## 2026-12-27 — Progressive disclosure & clutter-free UX

- Prioritize **showing tasks, adding tasks, and task counts** on primary screens; stow rare-use workflows (deadline/flare/public editing, completion review, group creation, member management, user creation, flare moderation, and message flare management) behind compact single-button modals, dropdown menus, and the **Group Info** slide-over drawer.
- Remove stale 48-hour auto-expiry copy from `/login` so new visitors understand TaskMaster Pro's actual features within seconds.
- Keep all modal binding strictly in `app/static/js/ui.js` to preserve the strict `Content-Security-Policy`.

## 2026-12-27 — Google OIDC sign-in and explicit account linking

- Enable Google sign-in/linking only when both `GOOGLE_CLIENT_ID` and `GOOGLE_CLIENT_SECRET` are configured; use Authlib's server-side OIDC authorization-code flow with state and S256 PKCE, and reject unverified email claims.
- Identify linked accounts by Google's unique `sub`, never by email matching. Linking is initiated only by the already authenticated L1/L2 account through a CSRF-protected Account action; never replace an existing Google identity.
- New Google identities require a user-chosen unique username and always create L1 accounts. Do not expose Google sign-in/linking for L3 accounts; retain password access for Superadmins.
- Keep live provider verification opt-in via `GOOGLE_OAUTH_LIVE_URL` against the deployed app, with credentials stored only in Render; the smoke test validates the real authorization redirect, while complete sign-in remains a browser check.

## 2026-12-27 — Self-service-only account creation

- New user accounts can be created only through the public username/password or Google sign-up flows, and both always create L1 accounts. Google signup requires a user-chosen username.
- Only L3 may promote an existing L1 account to L2; L2 cannot grant Manager permissions, and L2/L3 accounts cannot create users from the Users tab or an administrative endpoint.
- Keep the initial Superadmin seed as a production bootstrap exception; role changes, account removal, and password resets remain separate user-administration actions.

## 2026-12-27 — Google tester access and safe account removal

- Rely on Google Cloud consent-screen settings for OAuth tester access; do not duplicate that list as an application email allowlist. The Cloud Test users list is not a record of accounts created in TaskMaster Pro.
- Let an authenticated L3 see and review their own pending role flare while keeping other L3 accounts hidden from the user list and approval queue.
- Preserve user-owned tasks and groups by blocking account deletion while either exists and explaining the dependency. On allowed deletion, clear nullable references and memberships; deleting the account also releases its Google subject and email for reuse.

## 2027-01-02 — "Working on it" claiming, per-task limits & reviewer-controlled rejection

- Track active task claiming in a `TaskWorker` join table (`unique (todo_id, user_id)`) plus `Todo.max_workers` (`NULL` = unlimited `"All"`, default `1`), added idempotently via `ensure_schema()`.
- Enforce a global cap of **3 tasks per user** across the Public Board and all Groups combined; both `active` and `pending_approval` tasks occupy a slot until approved, removed, or freed on rejection.
- Reject lowering `max_workers` below the current active worker count so existing workers are never silently evicted; L2/L3 managers (respecting group ownership and L3 visibility) can force-remove workers.
- On completion approval, clear all workers' slots. On completion rejection, give the reviewer an explicit checkbox (`free_workers`) **defaulting to unchecked ("keep workers assigned")** so rejected tasks stay with their assignees unless the reviewer chooses to release them.

## 2027-01-02 — Higher-level edit & remove moderation for user flares

- Add `POST /flares/user/<user_id>/edit` and `POST /flares/user/<user_id>/remove` (`@requires_level(2)`), checking the actor's current DB role level so only a **strictly higher-level** user (`actor_level > target_user.role_level`) can set, edit, or clear another user's role flare.
- Moderator edits validate length/color allowlist and apply immediately as `approved` (recording `flare_reviewed_by_id` and `flare_reviewed_at`); blank label clears the flare cleanly.

## 2027-01-02 — Higher-level edit & remove moderation for user flares

- Add `POST /flares/user/<user_id>/edit` and `POST /flares/user/<user_id>/remove` (`@requires_level(2)`), checking the actor's current DB role level so only a **strictly higher-level** user (`actor_level > target_user.role_level`) can set, edit, or clear another user's role flare.
- Moderator edits validate length/color allowlist and apply immediately as `approved` (recording `flare_reviewed_by_id` and `flare_reviewed_at`); blank label clears the flare cleanly.
