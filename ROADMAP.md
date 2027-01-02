# Roadmap

See [Starter Contribution Ideas](CONTRIBUTING.md#starter-contribution-ideas) if you'd like to pick up a well-scoped task.

---

## Current Baseline (Shipped on `dev` / `master`)

- Shared task board with quick-add composer, inline editing, and light/dark theme toggle
- Optional task deadlines (`due_at`) with countdown presets, **Nearing Deadline** sort view, and accessible urgency pill ramp
- Role-based access control: Guest (`L0`), Standard User (`L1`), Manager (`L2`), Superadmin (`L3`)
- Self-service `L1` signup (username/password and optional Google OAuth with OIDC state/nonce/S256 PKCE) and explicit Google account linking for `L1`/`L2`
- Groups CRUD (`L2+` management, member lists, optional **Also show on Public Board** sharing) and atomic type-to-confirm safe group deletion
- Message flares (up to 3 per task) and moderated user role flares with an approval queue
- Task completion request/approve/reject workflow with a dedicated **History** stash (Public vs. Groups)
- Hardened security: synchronizer CSRF, strict CSP (no inline scripts), security headers, global URL injection guard, timing-safe login, parameterized ORM queries, and 12h HTTPS-only sessions
- Free-tier Render cold-start preflight (`/healthz`) and automated `dev` → `master` CI/CD promotion

## Upcoming Milestone (`1.0.0`)

- [x] **"Working on it" action button beside each task** — global `3`-task cap across Public Board & Groups, compact **Working on** box above the task list, per-task worker limit (`1` default, `2`/`3`/`5`/`All`), manager force-remove, and reviewer choice on completion rejection (default: keep workers assigned)

## Near Term (`1.0.x` — Patch & Polish)

- [ ] Replace `db.get_or_404(Todo, ...)` in `app/routes/tasks.py` with friendly redirects + flash messages (matching `app/routes/groups.py`)
- [ ] Keyboard & ARIA accessibility audit on modals (`#editTaskModal`, `#reviewTaskModal`, `#deleteGroupModal`) and the Group Info drawer
- [ ] Expand `tests/service-warmup.test.mjs` coverage for repeated-click locks and error recovery messaging
- [ ] Lightweight CSP-safe client-side search / flare filter bar on the Public and Group boards

## Next Minor (`1.1.0`)

- [ ] Pagination for the **History** stash in `app/routes/tasks.py` (preserving shared group task rules)
- [ ] Role-scoped CSV / JSON export for completed History tasks
- [ ] Clearer empty-state guidance and filter indicators across boards and tabs

## Mid Term (`1.2.0`)

- [ ] Split `tests/test_app.py` (1,200+ lines) into focused modules (`test_auth.py`, `test_tasks.py`, `test_groups.py`, `test_flares.py`, `test_admin.py`)
- [ ] Evaluate **Flask-Migrate / Alembic** to replace ad-hoc `ensure_schema()` helpers in `app/__init__.py`
- [ ] Re-evaluate optional no-reload / AJAX interactions (currently paused while `service-warmup.js` covers slow-connection double-submits)

## Longer-Term Exploration (`2.0.0` — No Committed Timeline)

- Real-time board updates (SSE or WebSockets) without regressing free-tier Gunicorn reliability
- Optional webhook / digest notifications for upcoming deadlines and pending flare/completion reviews

## Non-Goals

To keep TaskMaster Pro focused, secure, and deployable on free tiers:

- **No heavy frontend SPA framework rewrite** — templates stay server-rendered Jinja2 with CSP-safe vanilla JS
- **No inline scripts or relaxed CSP** — all client interactions belong in `app/static/js/`
- **No automatic 48-hour task deletion** — replaced by optional deadlines and the explicit completion/History workflow
- **No bypassing RBAC or admin-created accounts** — `L1`/`L2`/`L3` boundaries stay server-enforced, and public accounts come from sign-up (password or Google OAuth)
- **No mandatory paid-tier cloud dependencies** — hosting and persistence remain compatible with free-tier providers

## How Items Move Forward

1. Discuss larger features in a **Feature Request** issue before coding.
2. Open a focused pull request targeting **`dev`** with tests and passing `Test production runtime` CI.
3. Track merged work under `[Unreleased]` in [`CHANGELOG.md`](CHANGELOG.md).
4. On release, bump the version, finalize `CHANGELOG.md`, and tag the promoted commit on **`master`**.
