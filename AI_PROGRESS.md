# AI-assisted development progress

Use this log to resume multi-step engineering work across agent sessions. Keep entries short and sanitized; link to an issue or pull request instead of copying its contents.

Always update **both** the Build Progress table below **and** the Details section on every completed step.

## Build Progress

| Date | Task / reference | Branch / SHA | Status | Push / Promotion | Changes and verification |
| --- | --- | --- | --- | --- | --- |
| 2027-01-02 | Patch all 19 Dependabot alerts | `fix/dependabot-alerts` (merged `--no-ff` to `dev`) | Complete | Local only; awaiting push confirmation | Bumped `Flask==3.1.3`, `Authlib==1.9.1`, and `requests==2.33.0` in `requirements.txt` (resolves all 19 open Dependabot alerts: 2 critical, 6 high, 9 medium, 2 low). Compileall OK; Python 4 files / 45 tests (44 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 46 cases (45 passed, 1 skipped). |
| 2027-01-02 | Add README header banner image | `chore/readme-header-banner` (`5ff21aa`, merged `58eda7c`) | Complete | Pushed to `origin/dev`, promoted to `master` (CI `53282862349` succeeded) | Copied `1280×640` PNG (`0.89 MB`) to `.github/assets/readme-header.png` and embedded it at the top of `Readme.md`. Updated `protect-master` (`31086333`) to remove `update` rule (Option A) so `github-actions[bot]` promotes cleanly. |
| 2027-01-02 | Repository contributor & guardrail setup | `chore/contributor-setup` (`508b0a9`, merged `1d844c2`) | Complete | Pushed to `origin/dev`; rulesets, metadata, Wiki, PVR & social preview live | Added `SECURITY.md`, `CONTRIBUTING.md`, `ROADMAP.md`, `CHANGELOG.md`, `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/{bug_report,feature_request}.yml`, and `.github/workflows/block-master-prs.yml`; aligned `ci-cd.yml` triggers to `[master, dev]`; removed stale 48h auto-expiry copy from `Readme.md`; committed `.deslop/` ignore in `.gitignore`. Applied `protect-master` (`31086333`) & `protect-dev` (`31086334`), updated description/homepage/15 topics, pushed 7 Wiki pages (`77381d6`), user enabled PVR & uploaded social preview. JSON/YAML/links OK; compileall OK; Python 4 files / 45 tests (44 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 46 cases (45 passed, 1 skipped). |
| 2026-12-27 | Fix Google account deletion and L3 visibility/flare review | `omgp9308-merge-unmerged-branches` (`13b87a4ad4f46f4d18819466c74db36430fb22ed`) | Complete | Local only; not pushed or promoted | Google tester list is not a signup history; no app-side allowlist added. Deletion is blocked when an account owns tasks/groups; allowed deletion clears nullable references and memberships, releasing Google identity/email. Signed-in L3 can see their own row and approve their pending flare; other L3 accounts stay hidden. Compileall OK; Python unittest 4 files / 45 tests (44 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 46 cases (45 passed, 1 skipped). |
| 2026-12-27 | Explain Google OAuth tester-list denials | `omgp9308-merge-unmerged-branches` (`c596b3f7c709164dc86f68044b3266d176b38e46`) | Complete | Local only; not pushed or promoted | Added a small test-mode note beneath Google sign-in and a clearer `access_denied` callback message; updated user-flow docs and regression coverage. No Google Cloud tester-list change. Compileall OK; Python unittest 4 files / 42 tests (41 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 43 discovered cases (42 passed, 1 skipped). |
| 2026-12-27 | Fix Authlib startup dependency on Render | `omgp9308-merge-unmerged-branches` (`5cff3629b0241159866f1cfdc0bd2838acb84f04`) | Complete | Local only; not pushed or promoted | Pinned `requests==2.32.5`, required when Authlib initializes its Flask requests client, and added an OAuth-enabled app initialization regression test. Compileall OK; Python unittest 4 files / 42 tests (41 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 43 discovered cases (42 passed, 1 skipped). |
| 2026-12-27 | Replace Google OAuth mocks with opt-in live smoke test | `omgp9308-merge-unmerged-branches` (`d1071bab6cbc346436721cc2a0cf1241c723793f`) | Complete | Local only; not pushed or promoted | Removed the fake Google provider and mocked Authlib exchanges. Added an opt-in smoke test against the deployed app, checking its real Google authorization redirect, state, S256 PKCE, and callback URI; Render retains provider credentials. Compileall OK; Python unittest 4 files / 41 tests (40 passed, 1 skipped); Node 1 file / 1 test; total 5 files / 42 discovered cases (41 passed, 1 skipped). Live smoke was skipped because `GOOGLE_OAUTH_LIVE_URL` was not set. |
| 2026-12-27 | Restrict L1 → L2 promotion to L3 | `omgp9308-merge-unmerged-branches` (`0459e5fb758e9bc72703de70768ba48ef9bd8e2f`) | Complete | Local only; not pushed or promoted | Require the acting account's current database role to be L3 before promoting L1 to L2. Password and Google signup remain L1-only; OAuth signup requires a chosen username. Added L2-denial, L3-success, and stale-session regression coverage; clarified role docs. Compileall OK; Python unittest 4 files / 54 tests; Node 1 file / 1 test; total 5 files / 55 tests. |
| 2026-12-27 | Restrict account creation to sign-up | `omgp9308-merge-unmerged-branches` (`076c0797c366f9b2db73ffcc94dff2ea43d51387`) | Complete | Local only; not pushed or promoted | Removed the L2+ account-creation endpoint and Users-tab **Add User** action. Public password and Google sign-up remain; initial Superadmin seeding remains a production bootstrap. Updated role docs and added L2/L3 denial coverage. Compileall OK; Python unittest 4 files / 53 tests; Node 1 file / 1 test; total 5 files / 54 tests. |
| 2026-12-27 | Google OAuth sign-in & explicit account linking | `omgp9308-merge-unmerged-branches` (feature `d3342c378a5ea1abcf27f2001b9241b7ce7ab2e6`; follow-up `03f964a8603070da74e4a04b663d3d2266b0b0fe`) | Complete | Local only; not pushed or promoted | Added Authlib OIDC sign-in/signup, CSRF-protected L1/L2 Account linking, verified-email and state/S256 PKCE checks, L1-only username-chosen signup, identity collision protections, schema changes, UI, manager-flow regression tests, and optional provider setup docs. Compileall OK; Python unittest 4 files / 52 tests; Node 1 file / 1 test; total 5 files / 53 tests. |
| 2026-12-27 | Context-switch logging rule & agenda backfill | `docs/context-switch-and-backfill` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Added standing rule to global `coding-with-omkar` skill, `DEVELOPMENT.md`, `.github/copilot-instructions.md`, and `AI_PROGRESS.md` to preserve discussions before switching direction and tag stale/impacted ideas. Removed raw `// user addons` comment, backfilled Google OAuth and No-reload/AJAX into **Future Evolution Agenda** with status tags & impact notes, and marked completed items. |
| 2026-12-27 | Revert to `feat/ux-declutter` (`7c91a2a`) | `revert/to-ux-declutter` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Cleanly reverted `066ba57` (`feat/ajax-no-reload`), `3fd3436` (`fix/group-delete-404`), and `79b8d7f` back to exact `7c91a2a` application state without rewriting `origin/dev` history. Removed `app/static/js/ajax.js`, `app/templates/_task_panel.html`, and `scripts/local_test.py`. Compileall OK, 4 files / 36 tests passed (3 Python / 35 tests, 1 Node / 1 test). |
| 2026-12-27 | Trim Account tab to security details only | `chore/account-tab-security-only` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Replaced the **Security & Workspace Features** card on the **Account** tab (`app/templates/index.html`) with a concise **Security** card (CSRF, strict CSP, HTTPS-only cookies, 12h session lifetime, salted password hashing, parameterized ORM SQLi protection). Updated `tests/test_app.py` and `USER_FLOWS.md`. |
| 2026-12-27 | Add post-feature & post-cutoff git/log audit policy | `docs/git-log-audit-policy` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Added standing rule to global `coding-with-omkar` skill, `DEVELOPMENT.md`, `.github/copilot-instructions.md`, and `AI_PROGRESS.md` requiring a `git status`/`git diff`/`git log` audit after every feature or token-limit cutoff to sync missing logs and clean up rough patches. |
| 2026-12-27 | Role upgrade/downgrade, hide L3 & URL injection guard | `feat/role-levels-and-url-hardening` (`68f0da3`, merged `4b31903`) | Complete | Local only (awaiting push confirmation) | Added `POST /users/<id>/role` allowing L1↔L2 by higher level and self-downgrade (L2→L1), strictly blocking L1→L0, upgrades to L3 (only 1 Superadmin), and sole-L3 self-downgrade. Hid L3 from the **Users** table DOM, `pending_flare_users`, and Group **Add Member** dropdowns, and blocked L3 URL probing across admin/groups/flares routes. Added global `before_request` URL injection guard in `app/__init__.py` (control chars, null bytes, CRLF, backslashes, `//` paths) and unauthenticated redirect in `requires_level`. |
| 2026-12-27 | Fix 404 after deleting a group | `fix/group-delete-redirect` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Replaced `db.get_or_404(Group, group_id)` across `app/routes/groups.py` (`view_group`, `edit_group`, `add_member`, `remove_member`, `delete_group`) with `db.session.get()` + friendly info flash + redirect to `/`; kept submit buttons disabled in `app/static/js/service-warmup.js` after `/healthz` resolves to prevent double-submits. Updated `tests/service-warmup.test.mjs` and added regression test in `tests/test_app.py`. |
| 2026-12-27 | UX declutter & landing page clarity | `feat/ux-declutter` (merged `--no-ff` to `dev`) | Complete | Local only (awaiting push confirmation) | Removed stale 48h auto-expiry copy from `login.html` and rewrote landing hero to clearly explain deadlines, groups, completion/history, and flares. Redesigned `index.html` and `group.html` with WhatsApp-style progressive disclosure: compact metric chips, 1-line composer with collapsible options, clean read-first task rows with quick **✓** + `⋮` overflow menu backed by `#editTaskModal`/`#reviewTaskModal`, **New Group**/**Add User**/**Flare Approvals**/**Message Flares** modals, and a slide-over **Group Info** drawer on `group.html`. Compileall OK, 4 files / 36 tests passed (3 Python / 35 tests, 1 Node / 1 test). |
| 2026-12-27 | Phase 5: Safe group deletion workflow | `feat/safe-group-deletion` (`3f6567d`, merged `3d6b07b`) | Complete | Pushed to `origin/dev` | Added high-friction **Danger Zone** + `#deleteGroupModal` on `group.html` with exact group name type-to-confirm gate (CSP-safe JS in `ui.js`), atomic `POST /groups/<id>/delete` routing pending tasks (`public` / `delete` / `move` resetting `is_public=False` only to groups the creator belongs to) and completed tasks (`public_history` / `delete`) with rollback on error. Compileall OK, 4 files / 36 tests passed (3 Python / 35 tests, 1 Node / 1 test). |
| 2026-12-26 | Phase 4: Task completion & History stash | `feat/task-completion-history` (`1c9e868`, merged `231969d`) | Complete | User pushing / reviewing | Added `Todo` completion columns (`status`, requester, approver, timestamps, `review_note`) with idempotent `ensure_schema()`, explicit `foreign_keys='Todo.user_id'` on `User.tasks`, `/tasks/<id>/complete-{request,approve,reject}` (L2+ public, group creator L2 / L3 for groups), **Mark Complete / Approve / Reject** UI controls on both boards, and dedicated **History** tab separating **Public** vs. **Groups** stashes (shared group tasks stay in origin Group History with `"Shared publicly"` badge). Compileall OK, 4 files / 35 tests passed (3 Python / 34 tests, 1 Node / 1 test). |
| 2026-12-26 | Phase 3: Groups CRUD & public sharing | `feat/groups-crud` (`03f5d62`, merged `338f377`) | Complete | User pushing | Added `Group` & `GroupMember` models, `Todo.group_id` & `Todo.is_public` (with idempotent `ensure_schema()` additions), `groups_bp` (hidden from Guests L0; L1 sees joined groups only; L2 manages own groups; L3 manages all), **Groups** top-nav tab, dedicated `/groups/<id>` page (`group.html`) with about section, member add/remove, deadlines/flares, and optional **"Also show on Public Board"** toggle. Compileall OK, 4 files / 34 tests passed (3 Python / 33 tests, 1 Node / 1 test). |
| 2026-12-26 | Phase 2: Message & User flares system | `feat/flares-system` (`c522e42`, merged `213e21b`) | Complete | Pushed to `origin/dev` | Added `MessageFlare` CRUD (L2+, allowlisted color palette, max 3/task attachable by L1+), `User` role flare (1 per user, L1+ requestable in **Account** tab, hidden publicly until L2+ approved; edits reset to `pending`), dedicated **Flare Approvals Queue** with badge in **Users** tab, idempotent `ensure_schema()` for new `user` columns, and CSP-safe max-3 picker in `ui.js`. Compileall OK, 4 files / 32 tests passed (3 Python / 31 tests, 1 Node / 1 test). |
| 2026-12-26 | Phase 1: Task deadlines & urgency view | `feat/task-deadlines` (`c12350f`, merged `f5cc040`) | Complete | Pushed to `origin/dev` | Removed 48h auto-delete; added optional `Todo.due_at` (exact UTC date/time or countdown presets `1h/6h/24h/3d/7d/custom`), secondary **Nearing Deadline** sort view (`?sort=deadline`), accessible urgency pill ramp (grey → yellow → orange → red → brown/black in Light & Dark modes), idempotent `ensure_schema()` startup helper, and replaced deprecated `datetime.utcnow`. Compileall OK, 4 files / 29 tests passed (3 Python / 28 tests, 1 Node / 1 test). |
| 2026-12-26 | Live URL in README, feature notes & theme toggle | `feat/theme-and-readme` (`fc6fcd4`, merged `473b7bd`) | Complete | Pushed to `origin/dev` | Added live Render URL (`https://taskmaster-pro-nkbe.onrender.com/`) and full feature/security summary to `Readme.md`. Added CSP-safe Light / Dark theme toggle (`app.css`, `ui.js`, `login.html`, `index.html`) persisted in `localStorage`, plus a concise Security & Workspace Features note in Account tab and login help disclosure. Compileall OK, 4 files / 25 tests passed (3 Python / 24 tests, 1 Node / 1 test). |
| 2026-12-26 | Revert WhatsApp chat pivot | `revert/whatsapp-chat` (`7a846e3`, merged `193b0da`) | Complete | Local only (awaiting push confirmation) | Reverted `24cce5e` (`feat/whatsapp-chat`) cleanly back to TaskMaster Pro (`6b85444` state: CSRF/CSP/SQLi hardening, L1 signup & own-task CRUD, UI/UX overhaul, SQLAlchemy URL password fix, exclusion-based `promote_master.py`). Removed `Flask-SocketIO`/`simple-websocket`, `app/realtime.py`, `app/routes/chat.py`, `chat.html`, `chat.css`, `chat.js`, and restored `render.yaml` Gunicorn command. Compileall OK, 4 files / 24 tests passed (3 Python / 23 tests, 1 Node / 1 test). |
| 2026-12-26 | Security & SQLi hardening | `feat/security-hardening` (`2433c98`, merged `6b85444`) | Complete | Pushed to `origin/dev` | Added zero-dependency synchronizer CSRF protection on all mutating POST forms, strict CSP (moved inline JS to `app/static/js/ui.js`) and HTTP security headers, timing-safe dummy password check on unknown usernames, 12h permanent session lifetime, null-byte stripping & DB-aligned length caps, and SQLi/CSRF regression tests. Compileall OK, 4 files / 24 tests passed (3 Python / 23 tests, 1 Node / 1 test). |
| 2026-12-26 | Self-service L1 signup & own-task CRUD | `feat/l1-signup-and-task-crud` (`d8bfa7f`, merged `db1310e`) | Complete | Local only (awaiting push confirmation) | Added `POST /register` (strictly Level 1, auto sign-in) and **Sign In / Create Account** tabs on `/login` with live password match feedback. Enabled L1 users to edit/delete their own tasks while viewing others' tasks read-only (enforced server-side and in UI). Compileall OK, 4 files / 20 tests passed (3 Python / 19 tests, 1 Node / 1 test). |
| 2026-12-26 | Auth logic fixes & full UI/UX overhaul | `feat/auth-and-ui-overhaul` (`0f29227`, merged `70b70ff`) | Complete | Pushed to `origin/dev` (or local pending) | Fixed sign-in bugs (auto role lookup from DB, rendered flash errors on `/login`, removed hardcoded `l1`/`l2` hints, guarded `int(role)` parsing, trimmed username, redirected signed-in users from `/login`, fixed broken nested `<form>` HTML in `index.html`, SQLAlchemy 2.0 `db.session.get`/`db.get_or_404`). Complete UI/UX rehaul with `app/static/css/app.css`, split sign-in screen, accessible password toggles, confirmation/reset modals, live task expiry pills, empty states, and inline desktop tabs. Compileall OK, 4 files / 17 tests passed (3 Python / 16 tests, 1 Node / 1 test). |
| 2026-12-26 | Fix SQLAlchemy password masking bug | `fix/sqlalchemy-url-password` (`ea3e30f`, merged `51074a9`) | Complete | Pushed to `origin/dev` (or local pending) | Root-caused Neon `password authentication failed` on Render: `str(URL)` in SQLAlchemy 2.0 masks passwords as literal `***`. Switched `app/__init__.py` to `.render_as_string(hide_password=False)` and added regression test in `tests/test_app.py`. Compileall OK, 4 files / 13 tests passed (3 Python / 12 tests, 1 Node / 1 test). |
| 2026-12-26 | Fix promote & deploy pipeline | `fix/promote-and-deploy` (`bd2b4ca`, merged `5d180fd`) | Complete | Local only (awaiting push confirmation) | Rewrote `scripts/promote_master.py` to exclusion-based incremental sync modeled on `quiz-platform`; exported `build_id` output in `.github/workflows/ci-cd.yml` + worktree cleanup + 8m timeout; updated `scripts/verify_render_health.py` to retry while Render rolls over from the previous build (300s max). Compileall OK, 4 files / 12 tests passed (3 Python / 11 tests, 1 Node / 1 test). |
| 2026-12-26 | Coding with Omkar workflow alignment | `chore/coding-with-omkar-alignment` (`46c4f38`, merged `59ae01d`) | Complete | Local only (awaiting push confirmation) | Moved `02f3388`/`fcbfde5` off `dev` via `docs/progress-sync` (`de720a7`); added `USER_FLOWS.md`, `scripts/push-dev.ps1`, soft push guards on `master`/`main`, expanded `AI_PROGRESS.md`, and aligned `DEVELOPMENT.md` + `.github/copilot-instructions.md`. `push-dev.ps1` syntax OK, compileall OK, 4 files / 12 tests passed (3 Python / 11 tests, 1 Node / 1 test). |
| 2026-12-26 | Render-Neon production recovery | `docs/progress-sync` (`fcbfde5`, merged `de720a7`) | Blocked: restore `SECRET_KEY` and correct `DATABASE_URL` | Local only | Reviewed production startup, routes, templates, dependencies, promotion workflow, and `render.yaml`. Compile, 11 Python tests, and 1 Node test pass. No application code change. |
| 2026-12-26 | Project-local Neon agent setup | `dev` (`e55fccd`) | Complete | Pushed to `origin/dev` | Added VS Code project MCP OAuth config and all seven Neon skills; Neon CLI 9.25.0, OAuth sign-in, VS Code plugin, and skill status verified. |
| 2026-12-26 | Bounded Render deployment verification | `dev` (`0043b1e`) | Complete | Pushed to `origin/dev` | Stale-build and missing-endpoint responses fail immediately; transient failures retry up to 3 minutes. Health-check unit tests pass. |
| 2026-12-26 | PostgreSQL driver startup fix | `dev` (`9884e78`) | Complete | Pushed to `origin/dev` | Normalize PostgreSQL URL dialects to `postgresql+psycopg2`; regression test passes with all 7 app tests. |
| 2026-12-26 | Free-tier hosting & sleep-aware forms | `dev` (`9c7b4eb`, `bf5c7b8`) | Complete; Render pending | Pushed to `origin/dev` | Free-tier Render blueprint, `/healthz` check, and sleep-aware form preflight (`service-warmup.js`); Python and Node tests pass. |
| 2026-12-26 | Production-only deployment and branch split | `dev` (`a1a204c`) | Complete | Pushed to `origin/dev` | PostgreSQL-only startup, `scripts/promote_master.py` allowlist, CI/CD workflow, and initial tests. |
| 2026-12-26 | README clarity and detail | `dev` (`16e32cd`, PR #1 `9620e0c`) | Complete | Pushed to `origin/dev` | Revised `Readme.md` for improved clarity and detail. |

## Standing User Policies

- **Plan & align first:** Do not edit source files when asked to `/plan`, `/grill-me`, or discuss changes until explicitly approved. Break work into small verifiable steps and ask 2–3 targeted multiple-choice questions for genuine ambiguities.
- **Branching:** Never commit feature/fix/docs work directly to `dev`, `master`, or `main`. Branch off `dev`, verify, commit, and merge `--no-ff` back into `dev`.
- **Push safety:** Never push to `origin` without explicit user permission. Push one step at a time using `.\scripts\push-dev.ps1` (with `-TargetRef <sha> -AutoConfirm` after chat approval, or run interactively).
- **Protected production branches:** Never push `master` or `main` directly; CI/CD promotes allowlisted files from `dev` → `master`. Local soft push guards (`pushRemote = no-push`) are set on `master` and `main`.
- **Handover docs:** Keep both the Build Progress table and Details section synced in `AI_PROGRESS.md`, record durable trade-offs in `AI_DECISIONS.md`, and update `USER_FLOWS.md` on every user-facing UI/flow change. All three remain dev-only (excluded by `scripts/promote_master.py`).
- **Post-feature & post-cutoff audit:** Every time a feature is finished or a chat resumes after a model/token-limit cutoff, run `git status`, `git diff`, and `git log --oneline -n 15` to confirm all recent commits are accurately logged in `AI_PROGRESS.md` (table + details), `AI_DECISIONS.md`, and `USER_FLOWS.md` (update if missing), and inspect/clean up any rough patches left by a restart before re-running the full verification suite.
- **Context-switch preservation & stale-idea tags:** Never leave discussed ideas only in chat memory when pivoting to another task. Log agreed points, trade-offs, and open questions in **Future Evolution Agenda** with a status tag (`[ACTIVE]`, `[PAUSED]`, `[STALE — review before building]`, `[SEMI-IMPLEMENTABLE — check impact]`) and a 1-line reason. Ask the user what needs changing before implementing any `[STALE]` or `[SEMI-IMPLEMENTABLE]` item.
- **Environment:** Provide Windows PowerShell 5.1-compatible commands (no `&&`/`||` chaining or assumed POSIX utilities).

## Future Evolution Agenda

- **`[PAUSED]` `[SEMI-IMPLEMENTABLE — check impact]` No-reload / AJAX UX:**
  - *Discussed goal:* Avoid full-page reloads on button clicks and prevent accidental double-submits on slow connections.
  - *Impact note (since discussion):* Slow-internet double-submits are already mitigated for standard POST forms by `service-warmup.js` (`f701e1c` keeps submit buttons disabled after `/healthz` resolves). If we revisit AJAX later, avoid the reverted `ajax.js` bugs (use `textContent` for toasts, respect `event.submitter`/`formaction`, and refresh metric chips/tab counts/History together) — ask what scope the user wants before building.
- **`[ACTIVE]` Legacy `main` branch retirement:** Keep `main` until `master` is live and repository settings/collaborators are migrated, then archive/remove `main`.
- **Completed / Resolved (moved out of pending):**
  - *Free Google OAuth:* Complete on `omgp9308-merge-unmerged-branches` (feature commit `d3342c378a5ea1abcf27f2001b9241b7ce7ab2e6`; based on `dev` at `c567f1c`): Authlib OIDC with state/S256 PKCE and verified email; new accounts choose a username and are L1; existing accounts link only through authenticated Account POST; Google identity is unique and never auto-linked by email; L3 sign-in/linking is blocked. See the Details entry and AI decision for durable design.
  - *UX cleanup — Trim Account tab to security details only:* Complete (`chore/account-tab-security-only`, merged `23af069`).
  - *Bug fix — 404 after deleting a group:* Complete (`fix/group-delete-redirect`, merged `f701e1c`).
  - *5-phase feature expansion (deadlines, flares, groups, completion/history, safe deletion):* All 5 phases complete (merged on `dev`).
  - *Render-Neon production recovery:* Resolved (2026-12-26) — live site online at `https://taskmaster-pro-nkbe.onrender.com/`. Keep monitoring `/healthz` after each promotion.

## Details

### 2027-01-02 — Patch all 19 Dependabot alerts
- **Branch:** `fix/dependabot-alerts` (branched off `dev` at `58eda7c`).
- **Change:** Updated `requirements.txt` pins: `Flask==3.1.2 → 3.1.3`, `Authlib==1.6.5 → 1.9.1` (transitive `joserfc==1.8.0`), and `requests==2.32.5 → 2.33.0`, addressing all 19 open Dependabot alerts (0 code scanning / secret scanning alerts).
- **Also logged:** `protect-master` ruleset (`31086333`) updated to `["deletion", "non_fast_forward"]` (Option A) so `github-actions[bot]` can promote verified `dev` builds to `master`; CI run `53282862349` succeeded for `58eda7c`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -q` — 4 files / 45 tests (44 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 files / 46 cases (45 passed, 1 skipped).
- **Push / promotion:** Local only until user pushes via `.\scripts\push-dev.ps1`. Once pushed and promoted, GitHub Dependabot should auto-close all 19 alerts.

### 2027-01-02 — Add README header banner image
- **Branch:** `chore/readme-header-banner` (branched off `dev` at `1d844c2`).
- **Change:** Copied `C:\Users\omkar\Desktop\Gemini_Generated_Image_208a0892d82b1997.png` (`1280×640` PNG, `932,524` bytes / `0.89 MB`) to `.github/assets/readme-header.png` and embedded it above `# TaskMaster Pro` in `Readme.md`. Note: `.github/` is excluded from `master` by `scripts/promote_master.py`, so the banner renders on the default `dev` branch.
- **Push / promotion:** Local only until user confirms pushing via `.\scripts\push-dev.ps1`.

### 2027-01-02 — Repository contributor & guardrail setup
- **Branch:** `chore/contributor-setup` (branched off `dev` at `9fda22b`).
- **Governance & docs added:** `SECURITY.md` (GitHub Private Vulnerability Reporting only, 5 business days best-effort SLA), `CONTRIBUTING.md` (with repo-grounded starter contribution ideas), `ROADMAP.md` (`1.0.0` targets the upcoming "Working on it" task button; explicit Non-Goals), `CHANGELOG.md`, `.github/CODEOWNERS` (`* @Omkar-Pawar-dev`), `.github/PULL_REQUEST_TEMPLATE.md`, `.github/ISSUE_TEMPLATE/bug_report.yml`, `.github/ISSUE_TEMPLATE/feature_request.yml`, and `.github/workflows/block-master-prs.yml`.
- **Stale doc & config fixes:** Replaced stale 48-hour auto-expiry copy in `Readme.md` with optional deadlines, urgency pills, groups, flares, and completion/History summary; added **Contributing & Security** section; aligned `.github/workflows/ci-cd.yml` triggers to `[master, dev]`; included the unstaged `.gitignore` (`.deslop/`) entry in the commit.
- **Prepared outside repo (scratch):** `master-ruleset.json`, `dev-ruleset.json` (with `Test production runtime` required check), and 7 Wiki pages cloned from `TaskMaster-Pro.wiki.git` (`Home.md`, `_Sidebar.md`, `Getting-Started.md`, `Architecture.md`, `Contributing-Guide.md`, `Security-and-Privacy.md`, `FAQ-and-Troubleshooting.md`).
- **Verification:** JSON/YAML/relative-link checks OK; `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -q` — 4 files / 45 tests (44 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 files / 46 cases (45 passed, 1 skipped).
- **Pending manual / auth step:** `gh.exe` is installed globally (`C:\Program Files\GitHub CLI\gh.exe`, v2.108.0, in Machine PATH) but not logged in (`gh auth login`). Rulesets, description/topics, Wiki push, and branch push await user login/confirmation.

### 2026-12-27 — Google account deletion and L3 visibility/flare review
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `13b87a4ad4f46f4d18819466c74db36430fb22ed`.
- **Confirmed policy:** Rely on Google Cloud's consent-screen Testing status for tester restrictions; the Test users list is not a signup log and the app does not duplicate it with an email allowlist. Show the signed-in L3's own Users row and pending flare for self-review while keeping other L3 accounts hidden. Block deletion when an account owns tasks or groups; on allowed deletion, clear nullable references and memberships so its Google subject/email can be reused.
- **Tests / verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 45 tests (44 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 test files / 46 discovered cases (45 passed, 1 skipped).
- **Push / promotion:** Local only; not pushed to `origin/dev`, promoted to `master`, or deployed.

### 2026-12-27 — Explain Google OAuth tester-list denials
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `c596b3f7c709164dc86f68044b3266d176b38e46`.
- **Application:** Added a concise testing-mode notice beneath the Google sign-in control and a tailored flash message for an `access_denied` callback, explaining that the email may not be on the tester list and advising users to contact the developer. Updated `USER_FLOWS.md` and tested both messages. No Google Cloud tester-list change was made.
- **Tests / verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 42 tests (41 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 files / 43 discovered test cases (42 passed, 1 skipped).
- **Push / promotion:** Local only; not pushed to `origin/dev`, promoted to `master`, or deployed.

### 2026-12-27 — Fix Authlib startup dependency on Render
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `5cff3629b0241159866f1cfdc0bd2838acb84f04`.
- **Root cause / change:** Render installed Authlib but not its optional `requests`-based Flask client dependency. `create_app()` imports that client when both Google credentials are configured, causing startup to fail before Gunicorn serves requests. Pinned `requests==2.32.5` directly and added a regression test that initializes an OAuth-enabled app without contacting Google.
- **Tests / verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 42 tests (41 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 files / 43 discovered test cases (42 passed, 1 skipped).
- **Push / promotion:** Local only; not pushed to `origin/dev`, promoted to `master`, or deployed.

### 2026-12-27 — Replace Google OAuth mocks with opt-in live smoke test
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `d1071bab6cbc346436721cc2a0cf1241c723793f`.
- **Testing approach:** Removed the fake Google provider and mocked Authlib metadata/token-exchange tests. Added an opt-in smoke test that targets the deployed app via `GOOGLE_OAUTH_LIVE_URL` and checks the real redirect to Google's authorization endpoint, OIDC scope, state, S256 challenge, and callback URI. Provider credentials remain in Render. The smoke test does not complete consent or token exchange; the complete sign-in still requires a browser check.
- **Tests / verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 41 tests (40 passed, 1 skipped); `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 files / 42 discovered test cases (41 passed, 1 skipped). The live smoke test was skipped because `GOOGLE_OAUTH_LIVE_URL` was not set.
- **Push / promotion:** Local only; not pushed to `origin/dev`, promoted to `master`, or deployed.

### 2026-12-27 — Restrict L1 → L2 promotion to L3
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `0459e5fb758e9bc72703de70768ba48ef9bd8e2f`.
- **Policy:** Username/password and Google sign-up create L1 accounts; Google sign-up requires a user-chosen username. Only a currently L3 account may promote an existing L1 account to L2. Role-change authorization reads the actor's database role so a stale L3 session cannot grant Manager permissions.
- **Tests / verification:** Added coverage proving an L2 cannot promote an L1, an L3 can, and a downgraded L3's stale session cannot. `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 54 tests passed; `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 test files / 55 tests passed.
- **Push / promotion:** Local only; not pushed to `origin/dev`, promoted to `master`, or deployed.

### 2026-12-27 — Restrict account creation to sign-up
- **Branch / commit:** `omgp9308-merge-unmerged-branches`; `076c0797c366f9b2db73ffcc94dff2ea43d51387`.
- **Application:** Removed the privileged `POST /create_user` endpoint and Users-tab **Add User** button/modal. L2 and L3 can no longer create accounts. Password signup and the Google username-selection signup remain the public account-creation flows; initial Superadmin seeding remains only as the production bootstrap required by repository policy. Existing role management, deletion, and password-reset capabilities are unchanged.
- **Tests / verification:** Added `test_only_signup_flows_can_create_accounts` to verify both L2 and L3 requests receive 404, no accounts are created, and the Users tab no longer exposes the create control. `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 53 tests passed; `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 test files / 54 tests passed.
- **Push / promotion:** Local only; not pushed, promoted to `master`, or deployed.

### 2026-12-27 — Google OAuth sign-in & explicit account linking
- **Branch / commits:** `omgp9308-merge-unmerged-branches`; feature commit `d3342c378a5ea1abcf27f2001b9241b7ce7ab2e6` (based on `c567f1c`); manager-flow test and optional setup-doc follow-up `03f964a8603070da74e4a04b663d3d2266b0b0fe`.
- **Application:** Added Authlib OIDC authorization-code sign-in and account linking with per-flow state binding, S256 PKCE and Authlib-verified state/nonce handling; accepted only verified Google email claims. New Google identities require a user-selected unique username and always receive L1. Existing accounts link only through an authenticated, CSRF-protected Account action; email matches never link identities. L3 linking and Google sign-in are blocked. Added nullable `google_sub`/`email` fields and idempotent unique-subject schema support, config-gated controls, partial-config notices, and safe handling for identity collisions. Documented optional Google client setup in `Readme.md`.
- **Tests / verification:** Mocked-provider regression coverage for sign-in, signup, L1/L2 linking and sign-in, account collision, unverified email, CSRF, L3 restrictions, partial configuration, and state/PKCE; one test exercises the real Authlib client with mocked metadata/token transport and no network. `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` — 4 Python test files / 52 tests passed; `node --test tests/service-warmup.test.mjs` — 1 file / 1 test passed. Total: 5 test files / 53 tests passed.
- **Push / promotion:** Local only; not pushed, promoted to `master`, or deployed.

### 2026-12-27 — Context-switch logging rule & agenda backfill
- **Branch:** `docs/context-switch-and-backfill` (branched from `dev` at `e0703ed`).
- **Updated:** Global `coding-with-omkar` skill (`C:\Users\omkar\.gemini\config\skills\coding-with-omkar\SKILL.md`), `DEVELOPMENT.md`, `.github/copilot-instructions.md`, and `AI_PROGRESS.md`.
- **Backfilled / cleaned up in `AI_PROGRESS.md`:** Removed raw `// user addons` comment; logged **Free Google OAuth** and **No-reload / AJAX UX** under **Future Evolution Agenda** with `[PAUSED]` / `[SEMI-IMPLEMENTABLE — check impact]` tags, open questions, and impact notes from `f701e1c` and `4b31903`; marked completed items accurately (Account tab trim, group-delete redirect, 5-phase expansion, Render-Neon recovery).
- **Git audit check:** Confirmed `23af069`, `f701e1c`, `4b31903`, and `e0703ed` are all logged with a clean working tree. Docs-only change.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Add post-feature & post-cutoff git/log audit policy
- **Branch:** `docs/git-log-audit-policy` (branched from `dev` at `4b31903`).
- **Updated:** Global `coding-with-omkar` skill (`C:\Users\omkar\.gemini\config\skills\coding-with-omkar\SKILL.md`), `DEVELOPMENT.md`, `.github/copilot-instructions.md`, and `AI_PROGRESS.md` (table, Standing User Policies, and Details).
- **Rule:** After every feature or after resuming from a model/token-limit cutoff, check `git status`, `git diff`, and `git log --oneline -n 15` to verify recent commits are logged (backfill if missing) and ensure no rough patches or incomplete code remain after a restart.
- **Git audit check:** Confirmed `23af069`, `f701e1c`, and `4b31903` are all accurately logged in `AI_PROGRESS.md` and `USER_FLOWS.md` with clean working tree. Docs-only change.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Role upgrade/downgrade, hide L3 & URL injection guard
- **Branch:** `feat/role-levels-and-url-hardening` (branched from `dev` at `f701e1c`).
- **Role management (`app/routes/admin.py`, `app/templates/index.html`, `app/static/js/ui.js`):** Added `POST /users/<id>/role` (CSRF-protected, reads `new_level` strictly from POST form body):
  - Rejects `new_level == 0` (no L1→L0 downgrade) and `new_level >= 3` (only 1 Superadmin allowed).
  - Self changes are downgrade-only (L2→L1 updates `session['role_level'] = 1` immediately; sole L3 self-downgrade is blocked).
  - Cross-user changes require strictly higher level (L3 upgrades L1→L2 and downgrades L2→L1).
  - Added **Upgrade** / **Downgrade** buttons in **Users** tab (L3) and **Downgrade to L1** card in **Account** tab (L2) via `#confirmModal` (`confirmModalNewLevel`).
- **Hide L3 from frontend (`app/routes/tasks.py`, `app/routes/groups.py`, `app/routes/admin.py`, `app/routes/flares.py`):** Filtered L3 (`role_level < 3`) out of `all_users`, `pending_flare_users`, and Group `available_users`. Non-L3 requests targeting an L3 user ID on admin/groups/flares endpoints return a generic `"User not found."` redirect without leaking existence.
- **URL injection hardening (`app/__init__.py`, `app/decorators.py`):** Added `guard_url_injection()` `before_request` check rejecting control characters/null bytes/CRLF in raw path/query and `\\` or `//` in paths (HTTP 400). Updated `requires_level()` to redirect unauthenticated requests straight to `/login`.
- **Tests (`tests/test_app.py`):** Added `test_role_upgrade_downgrade_rules_and_l3_hidden` and `test_url_injection_guard_blocks_control_chars_and_bad_paths`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 38 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 39 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Fix 404 after deleting a group
- **Branch:** `fix/group-delete-redirect` (branched from `dev` after merging `chore/account-tab-security-only`).
- **Backend (`app/routes/groups.py`):** Replaced `db.get_or_404(Group, group_id)` in `view_group`, `edit_group`, `add_member`, `remove_member`, and `delete_group` with `db.session.get(Group, group_id)`, flashing `"That group no longer exists or was already deleted."` (`info`) and redirecting to `/` when missing.
- **Client double-submit guard (`app/static/js/service-warmup.js`):** Stopped calling `restoreButtons()` on the healthy `/healthz` path so submit buttons stay disabled during submission and redirect, preventing double-submit 404s on slow connections. Buttons are still restored if the service remains unavailable so the user can retry.
- **Tests (`tests/test_app.py`, `tests/service-warmup.test.mjs`):** Added `test_missing_or_deleted_group_redirects_instead_of_404` covering double-delete, stale `GET /groups/<id>`, and stale `POST /groups/<id>/edit`. Updated `service-warmup.test.mjs` to assert `button.disabled === true` after a healthy submit.
- **Docs (`USER_FLOWS.md`):** Documented friendly redirects on deleted/missing groups and the submit-button double-submit guard.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 36 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 37 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Trim Account tab to security details only
- **Branch:** `chore/account-tab-security-only` (branched from `dev` at `2f94291`).
- **UI (`app/templates/index.html`):** Replaced the **Security & Workspace Features** card on the **Account** tab with a concise **Security** card containing only security protections (CSRF tokens, strict CSP with no inline scripts, HTTPS-only `HttpOnly`/`SameSite=Lax` cookies with 12h lifetime, salted password hashing with timing-safe verification, and parameterized ORM queries with input length caps). Workspace feature explanations remain on `/login` and `Readme.md`.
- **Tests (`tests/test_app.py`):** Updated `test_theme_toggle_renders_on_login_and_dashboard_with_no_inline_scripts` to assert the **Security** heading and absence of `Security &amp; Workspace Features`.
- **Docs (`USER_FLOWS.md`):** Updated Account tab description.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 35 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 36 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Revert to `feat/ux-declutter` (`7c91a2a`)
- **Branch:** `revert/to-ux-declutter` (branched from `dev` at `79b8d7f`).
- **Action:** Restored exact repository tree of `7c91a2a` (`Merge feat/ux-declutter into dev`) via `git read-tree -u --reset 7c91a2a` without rewriting `origin/dev` history.
- **Reverted commits:** `066ba57` (`feat/ajax-no-reload`), `3fd3436` (`fix/group-delete-404`), and `79b8d7f` (direct commit on `dev`). Removed `app/static/js/ajax.js`, `app/templates/_task_panel.html`, and `scripts/local_test.py`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 35 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 36 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — UX declutter & landing page clarity
- **Branch:** `feat/ux-declutter` (branched from `dev` at `3d6b07b`).
- **Landing page (`app/templates/login.html`):** Removed all stale `"48-hour auto-expiry"` copy and rewrote the hero copy to explain TaskMaster Pro clearly in seconds (smart deadlines with zero silent deletions, private groups & selective public sharing, verified completion & History, and message/role flares).
- **Dashboard declutter (`app/templates/index.html`):** Replaced bulky 3-card stat grid with compact inline metric chips (`active`, `overdue`, `awaiting review`), collapsed deadline/flare composer controls behind a single options button (`#newTaskOptions`), converted heavy inline-edit task rows into clean scannable WhatsApp-style rows with right-aligned urgency pill + quick **✓** button + **`⋮`** menu opening `#editTaskModal` / `#reviewTaskModal`. Moved rare-use **New Group**, **Add User**, **Flare Approvals**, and **Message Flares** forms into modals so Groups and Users tabs stay full-width and calm.
- **Group workspace (`app/templates/group.html`):** Made the group task board full-width with a clickable WhatsApp-style header opening a slide-over **Group Info** offcanvas drawer containing the About section, Members list + Add/Remove, collapsible **Edit group name & about**, and **Delete Group…** trigger.
- **Styling & CSP-safe JS (`app/static/css/app.css`, `app/static/js/ui.js`):** Added responsive `.tm-main-wrap`, `.tm-chip`, `.tm-tab-count`, `.tm-composer`, `.tm-icon-btn`, `.tm-clean-row`, `.tm-task-title`, `.tm-clean-meta`, `.tm-status-pill`, dark-mode dropdown rules, and modal bindings for `#editTaskModal`, `#reviewTaskModal`, and `confirmModalReturnTo`. Zero inline scripts.
- **Note on `taste-skill`:** `npx skills add Leonxlnx/taste-skill` timed out after 300s cloning; reviewed `taste-skill` design-taste-frontend guidelines (3-second offer clarity, singular focus, anti-clutter, desktop/tablet/mobile polish) and applied them directly.
- **Verification:** Confirmed zero `48-hour`/`auto-expir` matches in `app/templates/*.html`; `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 35 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 36 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-27 — Phase 5: Safe group deletion workflow
- **Branch:** `feat/safe-group-deletion` (branched from `dev` at `231969d`).
- **Backend (`app/routes/groups.py`):** Added `POST /groups/<id>/delete` enforcing `can_manage_group()` (group creator L2 or L3), exact `confirm_group_name == group.name`, valid `pending_action` (`public` / `delete` / `move` to another group where `group.created_by_id` is creator or member, resetting `is_public = False`), and valid `completed_action` (`public_history` / `delete`). Executes all task routing, membership removal, and group deletion atomically with rollback on error. Added `pending_count`, `completed_count`, and `move_target_groups` context to `view_group()`.
- **UI & CSP-safe JS (`app/templates/group.html`, `app/static/js/ui.js`):** Added **Danger Zone** card and `#deleteGroupModal` with strong warning banner showing affected member/pending/completed counts, radio options for pending & completed tasks, destination group dropdown, and exact-name confirmation input controlling the disabled state of **Delete Group Permanently**.
- **Tests (`tests/test_app.py`):** Added `test_safe_group_deletion_requires_exact_name_and_routes_tasks` covering unauthorized L2 block, case-sensitive confirmation mismatch, invalid destination group rejection, moving pending tasks (with `is_public` reset), and archiving completed tasks to Public History.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 35 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 36 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Phase 4: Task completion & History stash
- **Branch:** `feat/task-completion-history` (branched from `dev` at `338f377`).
- **Models & migration (`app/models.py`, `app/__init__.py`):** Added `status` (`active | pending_approval | completed`, indexed), `completion_requested_by_id`, `completion_requested_at`, `completed_by_id`, `completed_at`, and `review_note` on `Todo`, plus idempotent `ensure_schema()` additions and `ix_todo_status`. Set explicit `foreign_keys='Todo.user_id'` on `User.tasks` to resolve SQLAlchemy multi-FK ambiguity.
- **Routes (`app/routes/tasks.py`, `app/routes/groups.py`):** Added `_can_approve_completion()` (L3 anything, L2+ public tasks, group creator L2 / L3 for group tasks). Added `POST /tasks/<id>/complete-request` (L1+), `POST /tasks/<id>/complete-approve` (L2+), and `POST /tasks/<id>/complete-reject` (returns to `active` with optional `review_note`). Excluded `completed` tasks from active `/` and `/groups/<id>` boards; passed separated `public_history` (`group_id IS NULL`) and `group_history` (`group_id IN visible_group_ids`) to `index.html`.
- **UI (`app/templates/index.html`, `app/templates/group.html`):** Added **Mark Complete**, **Awaiting approval**, **Approve**, and **Reject (with optional note)** controls across both boards, plus dedicated **History** top-nav tab (desktop & mobile) with **Public | Groups** segmented filter (Groups hidden from Guests L0). Shared group tasks remain in origin Group History with a `"Shared publicly"` badge.
- **Tests (`tests/test_app.py`):** Added `test_completion_workflow_and_separated_history` and extended `test_ensure_schema_adds_group_columns_to_todo` for all new completion columns.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 34 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 35 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Phase 3: Groups CRUD & public sharing
- **Branch:** `feat/groups-crud` (branched from `dev` at `213e21b`).
- **Models & migration (`app/models.py`, `app/__init__.py`):** Added `Group` (`name`, `about`, `created_by_id`, `created_at`) and `GroupMember` (unique `(group_id, user_id)` constraint). Added nullable `Todo.group_id` (indexed) and `Todo.is_public` (default `True`) via idempotent `ensure_schema()`.
- **Routes (`app/routes/groups.py`, `app/routes/tasks.py`):** Registered `groups_bp` with `@requires_level(1)` minimum (completely hidden from Guests / L0). Implemented `get_visible_groups()`, `can_view_group()`, and `can_manage_group()` (L3 manages all, L2 manages own groups, L1 sees joined groups only). Extracted shared `build_task_items()` helper for both `/` and `/groups/<id>`. Public Board shows `group_id IS NULL` OR `(group_id IS NOT NULL AND is_public = True)`. Added group-scoped task creation/edit with optional `is_public` toggle.
- **UI (`app/templates/index.html`, `app/templates/group.html`):** Added **Groups** tab (hidden from Guests) with create form (L2+) and visible groups cards. Created dedicated `group.html` page with header/about, sort toggle, member list & add/remove controls, group edit card, group task composer with **"Also show on Public Board"** switch, deadlines, and flares.
- **Tests (`tests/test_app.py`):** Added 2 tests covering Guest exclusion, membership scoping, cross-L2 edit protection, private vs. publicly shared group tasks, and `ensure_schema()` adding `group_id`/`is_public` to legacy `todo` table.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 33 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 34 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Phase 2: Message & User flares system
- **Branch:** `feat/flares-system` (branched from `dev` at `f5cc040`).
- **Models & migration (`app/models.py`, `app/__init__.py`):** Added `MessageFlare` table, `todo_flare` association table (`ON DELETE CASCADE`), `FLARE_COLORS` allowlist (`indigo`, `emerald`, `amber`, `rose`, `sky`, `slate`), `MAX_FLARES_PER_TASK = 3`, and single-flare columns on `User` (`flare_label`, `flare_color`, `flare_status`, `flare_reviewed_by_id`, `flare_reviewed_at`, `flare_review_note`) added idempotently via `ensure_schema()`.
- **Routes (`app/routes/flares.py`, `app/routes/tasks.py`):** Registered `flares_bp` for L2+ message flare CRUD, L1+ user flare request/edit/clear (always resets `flare_status = "pending"`), and L2+ approve/reject endpoints. Enforced max-3 distinct flares per task in `_resolve_selected_flares()` on `/add` and `/edit/<task_id>` (only updating flares on edit when `flares_present=1`).
- **UI & CSP-safe JS (`app/templates/index.html`, `app/static/css/app.css`, `app/static/js/ui.js`):** Added **Flare Approvals Queue** with pending count badge on **Users** tab (desktop & mobile), **Message Flares** manager card (L2+), **My Role Flare** card in **Account** tab (L1+), approved user flare badges next to usernames, and max-3 flare chip pickers on add/edit task forms enforced client-side in `ui.js`.
- **Tests (`tests/test_app.py`):** Added 3 tests covering L2+ message flare CRUD + max-3 enforcement, user flare visibility/approval/re-edit reset, and idempotent `ensure_schema()` on legacy `user` table.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 31 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 32 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Phase 1: Task deadlines & urgency view
- **Branch:** `feat/task-deadlines` (branched from `dev` at `473b7bd`).
- **Schema & models (`app/__init__.py`, `app/models.py`):** Added idempotent `ensure_schema()` called after `db.create_all()` using `sqlalchemy.inspect()` to safely add missing `due_at` column and `ix_todo_due_at` index on existing Neon PostgreSQL or SQLite tables. Replaced deprecated `datetime.utcnow` default with `utc_now_naive()`.
- **Backend (`app/routes/tasks.py`):** Removed `TASK_TTL_HOURS = 48` and the auto-delete loop. Added `_parse_deadline_from_form()` supporting `none`, `keep`, `preset` (`1h`, `6h`, `24h`, `3d`, `7d`, `custom` hours), and `exact` UTC date/time. Added `_compute_deadline_meta()` with 5 urgency tiers (`neutral`, `upcoming`, `soon`, `due`, `long-overdue`). Added `?sort=published|deadline` ordering (overdue/soonest first, tasks without deadline last).
- **UI & CSP-safe JS (`app/templates/index.html`, `app/static/css/app.css`, `app/static/js/ui.js`):** Replaced `Auto-Expiry: 48 hours` stat tile with **Overdue** count. Added **Published | Nearing Deadline** view toggle, optional deadline controls in quick-add and inline edit forms (`Keep deadline` default), and Light/Dark-compatible urgency pills (grey → yellow → orange → red → brown/black) with icons + text labels.
- **Tests (`tests/test_app.py`):** Added 4 tests covering no 48h auto-delete, preset/exact/keep/clear deadlines, urgency tiers + `?sort=deadline` ordering, and idempotent `ensure_schema()` on legacy `todo` table. Patched `app.ensure_schema` in `test_create_app_preserves_postgresql_password_in_uri`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 28 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 29 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Live URL in README, feature notes & theme toggle
- **Branch:** `feat/theme-and-readme` (branched from `dev` at `193b0da`).
- **README (`Readme.md`):** Added live badge and URL (`https://taskmaster-pro-nkbe.onrender.com/`), documented previously unlisted features (L1 self-signup, owner-scoped task CRUD, automatic role resolution, Light/Dark theme toggle, CSRF/CSP/headers/timing-safe auth/SQLi hardening, cold-start preflight, SQLAlchemy URL password preservation, exclusion-based `promote_master.py`, 300s rollout verification), updated Roles table, and updated project structure tree.
- **Theme control (`app/static/css/app.css`, `app/static/js/ui.js`, `login.html`, `index.html`):** Added `[data-bs-theme="dark"]` design tokens and `.tm-theme-toggle` button synced via `ui.js` (zero inline scripts so strict CSP holds) with `localStorage` (`tm-theme`) and `prefers-color-scheme` fallback.
- **On-site feature notes:** Added a brief security note in the `/login` help disclosure and a **Security & Workspace Features** card inside the **Account** tab.
- **Tests:** Added `test_theme_toggle_renders_on_login_and_dashboard_with_no_inline_scripts` in `tests/test_app.py`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 24 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 25 tests passed.

### 2026-12-26 — Revert WhatsApp chat pivot
- **Branch:** `revert/whatsapp-chat` (branched from `dev` at `24cce5e`).
- **Action:** Cleanly reverted merge commit `24cce5e` (`git revert -m 1 --no-commit 24cce5e`) without rewriting `origin/dev` history.
- **Restored:** TaskMaster Pro task board at `/`, `requirements.txt` (removed `Flask-SocketIO` and `simple-websocket`), `render.yaml` (restored `--workers 2` Gunicorn start command), `USER_FLOWS.md`, `app/__init__.py`, `app/models.py`, `app/routes/*`, and `tests/test_app.py`. All prior hardening (`6b85444`), L1 signup/CRUD (`db1310e`), UI overhaul (`70b70ff`), SQLAlchemy password fix (`51074a9`), and promotion/deploy fixes (`5d180fd`) remain intact.
- **Removed:** `app/realtime.py`, `app/routes/chat.py`, `app/static/css/chat.css`, `app/static/js/chat.js`, `app/templates/chat.html`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 23 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 24 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Security & SQLi hardening
- **Branch:** `feat/security-hardening` (branched from `dev` at `db1310e`).
- **Hardening added:**
  - **CSRF protection (`app/__init__.py`):** Zero-dependency synchronizer token stored in `session["_csrf_token"]`, injected via `csrf_token()` template helper, validated with `hmac.compare_digest` on `POST`/`PUT`/`PATCH`/`DELETE`. Added hidden `csrf_token` inputs to every POST form in `login.html` and `index.html`.
  - **Security headers & strict CSP (`app/__init__.py`, `app/static/js/ui.js`):** Extracted inline JS from templates into `app/static/js/ui.js` so `script-src 'self' https://cdn.jsdelivr.net` runs with zero `'unsafe-inline'`. Added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy`, `Permissions-Policy`, and production `Strict-Transport-Security`.
  - **SQLi & input validation (`app/routes/*.py`):** Verified all DB queries use SQLAlchemy ORM parameterization (only raw SQL is constant `SELECT 1` in `/healthz`). Added null-byte stripping, length caps matching DB schema (`username <= 80`, `password <= 256`, `task <= 2000`), and timing-safe dummy password verification on missing usernames plus `PERMANENT_SESSION_LIFETIME = 12h`.
- **Tests:** Added `SecurityTests` in `tests/test_app.py` covering CSRF rejection/acceptance, security headers/CSP, SQLi bypass & `DROP TABLE` payloads, and oversized input rejection.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 23 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 24 tests passed.

### 2026-12-26 — Self-service L1 signup & own-task CRUD
- **Branch:** `feat/l1-signup-and-task-crud` (branched from `dev` at `70b70ff`).
- **Backend:**
  - `app/routes/auth.py`: Added `POST /register` creating strictly `role_level = 1` users (client role values ignored), validating empty/mismatched passwords and duplicate usernames, and signing the new user in immediately.
  - `app/routes/tasks.py`: Added `_can_manage_task(task)` allowing L2+ on any task and L1 strictly on tasks where `task.user_id == session["user_id"]`; updated `edit_task` and `delete_task` to require Level 1 and enforce ownership.
- **UI:**
  - `app/templates/login.html`: Added **Sign In / Create Account** segmented tab switcher, accessible registration fields with live password match feedback, and updated L1 permissions copy.
  - `app/templates/index.html`: Enabled inline edit/delete controls for L1 users on their own tasks only; others' tasks remain read-only.
- **Updated:** `tests/test_app.py`, `USER_FLOWS.md`, `AI_PROGRESS.md`, `AI_DECISIONS.md`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 19 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 20 tests passed.

### 2026-12-26 — Auth logic fixes & full UI/UX overhaul
- **Branch:** `feat/auth-and-ui-overhaul` (branched from `dev` at `51074a9`).
- **Auth & backend fixes:**
  - `app/routes/auth.py`: Automatic role resolution from DB on credential sign-in (optional legacy `role` still respected), safe `_parse_role()` (no HTTP 500 on malformed input), whitespace-trimmed username, categorized flash messages, redirect from `GET /login` when already signed in, non-empty password checks, `db.session.get(User, user_id)`.
  - `app/routes/admin.py`: Safe `target_level` validation, empty username/password guards, `db.get_or_404`.
  - `app/routes/tasks.py`: Timezone-aware UTC calculation, 48h expiry countdown metadata (`expiry_label`, `expiring_soon`), empty task validation, `db.get_or_404`.
- **UI/UX rehaul** (guided by `modern-web-guidance`, `varunk130/ai-ux-skill-library`, and `Owl-Listener/designer-skills` principles):
  - Created shared design system `app/static/css/app.css` with semantic tokens, accessible contrast, `44px` primary touch targets, `:focus-visible` outlines, and `prefers-reduced-motion`.
  - Rebuilt `app/templates/login.html` (split hero/form card, visible flash alerts, removed `l1`/`l2` hints, `autocomplete`/`spellcheck`/`enterkeyhint` attributes, password toggle, separate Guest button, collapsible role info `<details>`).
  - Rebuilt `app/templates/index.html` (fixed broken nested `<form>` HTML, sticky top bar with inline desktop tabs + mobile offcanvas, summary stats row, quick-add composer, task expiry pills, empty state, reusable accessible delete confirmation modal, Superadmin reset-password modal, live password-match feedback).
- **Updated:** `tests/test_app.py`, `USER_FLOWS.md`, `AI_PROGRESS.md`, `AI_DECISIONS.md`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 16 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 17 tests passed.

### 2026-12-26 — Fix SQLAlchemy password masking bug
- **Branch:** `fix/sqlalchemy-url-password` (branched from `dev` at `5d180fd`).
- **Root cause:** `app/__init__.py` converted the normalized SQLAlchemy `URL` object with `str(...)`. In SQLAlchemy 2.0, `URL.__str__()` intentionally masks the password to literal `***`, so `psycopg2` attempted to authenticate against Neon with password `"***"`, causing `ERROR: password authentication failed for user 'neondb_owner'`.
- **Fix:** Replaced `str(_normalize_postgresql_url(database_url))` with `_normalize_postgresql_url(database_url).render_as_string(hide_password=False)` and added `test_create_app_preserves_postgresql_password_in_uri` to `tests/test_app.py`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 12 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 13 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Fix promote & deploy pipeline
- **Branch:** `fix/promote-and-deploy` (branched from `dev` at `59ae01d`).
- **Root causes fixed:**
  1. `.github/workflows/ci-cd.yml`: `promote-master` job outputs did not expose `build_id`, so `EXPECTED_BUILD_ID` was always empty on push-triggered deploys. Added `build_id: ${{ steps.promote.outputs.build_id }}`, short SHA in promotion commit message, `git worktree remove --force ../master-wt` cleanup, and bumped `deploy-render` timeout to `8` minutes.
  2. `scripts/verify_render_health.py`: Previously aborted immediately if `/healthz` returned the old build while Render was still building the new deploy. Now retries until the expected `build_id` rolls over (300s max wait) with progress logs; still fails fast on HTTP 404/non-5xx and invalid JSON.
  3. `scripts/promote_master.py`: Rewritten using `quiz-platform`'s exclusion-based incremental sync pattern (`EXCLUDED_TOP_LEVEL`, `EXCLUDED_DIR_NAMES`, `EXCLUDED_SUFFIXES`), byte-diff updates, stale file/empty dir cleanup, deterministic `BUILD_ID`, and summary logging (`updated=X, deleted=Y, build_id=Z`).
- **Tests updated:** `tests/test_promote_master.py`, `tests/test_render_health.py`.
- **Verification:** `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 11 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 12 tests passed.
- **Render setup:** Old Render instance deleted by user; ready for clean Blueprint/service creation from `master` with fresh `DATABASE_URL`, `SECRET_KEY`, `SUPERADMIN_USER`, `SUPERADMIN_PASS`, plus GitHub Actions `RENDER_DEPLOY_HOOK_URL` secret and `RENDER_SERVICE_URL` variable.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Coding with Omkar workflow alignment
- **Branch:** `chore/coding-with-omkar-alignment` (branched from `dev` at `de720a7`).
- **Prior direct commits relocated:** Moved `02f3388` and `fcbfde5` off `dev` onto `docs/progress-sync` and merged `--no-ff` into local `dev` (`de720a7`).
- **Files updated/added:** `scripts/push-dev.ps1`, `USER_FLOWS.md`, `AI_PROGRESS.md`, `AI_DECISIONS.md`, `DEVELOPMENT.md`, `.github/copilot-instructions.md`.
- **Git config:** Soft push guards set (`branch.master.pushRemote = no-push`, `branch.main.pushRemote = no-push`).
- **Verification:** `push-dev.ps1` PowerShell AST parse OK; `python -m compileall -q app run.py seed.py scripts tests` OK; `python -m unittest discover -s tests -v` (3 files / 11 tests OK); `node --test tests/service-warmup.test.mjs` (1 file / 1 test OK). Total: 4 files / 12 tests passed.
- **Push / promotion:** Local only until user explicitly approves pushing via `.\scripts\push-dev.ps1`.

### 2026-12-26 — Render-Neon production recovery
- **Branch / SHA:** `docs/progress-sync` (`02f3388`, `fcbfde5`), merged `--no-ff` into local `dev` (`de720a7`).
- **Status:** Blocked — restore `SECRET_KEY` and correct `DATABASE_URL` in Render.
- **Summary:** Reviewed production app startup, models/routes, templates, runtime dependencies, promotion workflow, and `render.yaml`. Production files match `origin/master`; Render build succeeded using the expected `master` branch, Gunicorn command, and `/healthz` path. Neon CLI's pooled production URI passes read-only `SELECT 1`, while the latest Render DB log rejected its stored password. No CORS configuration or cross-origin API calls found; the only fetch is same-origin `/healthz`. Oregon-to-EU database placement can add latency but does not explain password rejection. No application code change.
- **Verification:** Compile, 11 Python tests, and 1 Node test pass.

### 2026-12-26 — Project-local Neon agent setup
- **Branch / SHA:** `dev` (`e55fccd`), pushed to `origin/dev`.
- **Summary:** Added VS Code project MCP OAuth config (`.vscode/mcp.json`) and all seven Neon skills under `.agents/skills` with `skills-lock.json`. No credentials stored in MCP config.
- **Verification:** Neon CLI 9.25.0, OAuth sign-in, VS Code plugin, and skill status verified.

### 2026-12-26 — Bounded Render deployment verification
- **Branch / SHA:** `dev` (`0043b1e`), pushed to `origin/dev`.
- **Summary:** Updated `scripts/verify_render_health.py` so stale-build and missing-endpoint responses fail immediately, while transient network/startup/DB failures retry for at most three minutes.
- **Verification:** Health-check unit tests pass.

### 2026-12-26 — PostgreSQL driver startup fix
- **Branch / SHA:** `dev` (`9884e78`), pushed to `origin/dev`.
- **Summary:** Normalize accepted PostgreSQL URL dialects (`postgresql`, `postgresql+psycopg`, `postgresql+psycopg2`) to `postgresql+psycopg2` to match the installed driver.
- **Verification:** Regression test passes with all 7 app tests.

### 2026-12-26 — Free-tier hosting & sleep-aware forms
- **Branch / SHA:** `dev` (`9c7b4eb`, `bf5c7b8`), pushed to `origin/dev`.
- **Summary:** Configured free-tier Render blueprint (`render.yaml`) and user-friendly sleep-aware form preflight (`app/static/js/service-warmup.js`) against `/healthz`.
- **Verification:** Python and Node tests pass.

### 2026-12-26 — Production-only deployment and branch split
- **Branch / SHA:** `dev` (`a1a204c`), pushed to `origin/dev`.
- **Summary:** Added CI/CD workflow (`.github/workflows/ci-cd.yml`), `scripts/promote_master.py` production allowlist, PostgreSQL-only startup, Copilot instructions/profiles, and initial unit tests.

## Entry format

Update **both** the Build Progress table and the Details section for each meaningful task with the date, task label, branch/commit SHA, status, push/promotion status, changed areas, and exact verification commands/counts (`X files / Y tests`). Do not record prompts, chat transcripts, secrets, personal data, database contents, or raw task text.
