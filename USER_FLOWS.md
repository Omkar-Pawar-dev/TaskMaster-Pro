# User Flows

This document tracks every user-facing screen, role permission, navigation path, and interaction flow in TaskMaster Pro. It is **dev-only** and excluded from public `master` by `scripts/promote_master.py`.

Update this file on every code change that adds, removes, or changes any user-facing screen, control, navigation path, or interaction flow.

## Role Levels

| Level | Role | Permissions |
| --- | --- | --- |
| `0` | Guest | View tasks only (via the **Continue as Guest (Read-only)** action on `/login`). |
| `1` | User | Create tasks, edit/delete **own** tasks, view everyone else's tasks, change own password. Self-service signup available on `/login` (`POST /register`). |
| `2` | Manager | Level 1 permissions plus edit/delete tasks, create Level 1 users, delete Level 1 users. |
| `3` | Superadmin | Level 2 permissions plus create Managers (L2), delete lower-level users, reset passwords for any user. |

## Screens & Flows

### 1. Sign In & Create Account (`/login`, `/register`)
- **Template:** `app/templates/login.html` (+ shared `app/static/css/app.css`)
- **Hero value summary:** Explains TaskMaster Pro clearly without stale 48-hour auto-expiry copy — smart deadlines (zero silent deletions), private groups with selective sharing, manager-verified completion & History, and message/role flares.
- **GET `/login`:** Redirects authenticated sessions directly to `/`. Otherwise renders a split sign-in screen with **Sign In** and **Create Account** tabs.
- **Flash banners:** Renders categorized `error`, `success`, and `info` alerts with `role="alert"` / `role="status"` right above the form.
- **Standard sign-in form (`POST /login`):**
  - Uses **automatic role resolution** from the database (no role dropdown required).
  - Username (`autocomplete="username"`, `spellcheck="false"`, whitespace-trimmed) + Password (`autocomplete="current-password"`, accessible show/hide toggle).
  - Missing credentials → HTTP `400` + error flash. Invalid credentials → HTTP `401` + error flash. Malformed optional `role` value → HTTP `400` + error flash.
  - No hardcoded credential hints are shown.
- **Self-service L1 account creation (`POST /register`):**
  - Available directly from the **Create Account** tab on `/login`.
  - Always creates a **Level 1 (Standard User)** account server-side (ignores any client-supplied role).
  - Validates non-empty username/password, password confirmation match (plus live client match feedback), and unique username (HTTP `409` on duplicate).
  - Signs the new user in immediately and redirects to `/`.
- **Guest access (`POST /login`, hidden `role=0`):** Separate secondary button **Continue as Guest (Read-only)** sets `role_level = 0`, `username = "Guest"`, and redirects to `/`.
- **Theme control:** CSP-safe Light / Dark toggle (`data-theme-toggle`) in the auth panel header, persisted in `localStorage` (`tm-theme`) with `prefers-color-scheme` fallback.
- **Collapsible help:** `<details>` disclosure ("How access levels work") summarizes L0–L3 permissions, security protections, and password-reset guidance without cluttering the primary form.

### 2. Sign Out (`/logout`)
- **GET `/logout`:** Clears session, flashes `"You have been signed out."`, and redirects to `/login`.

### 3. Main Task Dashboard (`/`)
- **Template:** `app/templates/index.html` (+ shared `app/static/css/app.css`)
- **Auth guard:** Redirects to `/login` when `role_level` is not in session.
- **Task ordering & deadlines:** Tasks never auto-delete. Default view is **Published** (newest first); a **Nearing Deadline** toggle (`?sort=deadline`) lists overdue and soonest-due tasks first (tasks without a deadline last). Each task displays an urgency pill: grey (no deadline / >72h left), yellow (24–72h left), orange (1–24h left), red (≤1h left or ≤24h overdue), or deep brown/black (>24h overdue).
- **Navigation:** Sticky compact top bar with inline segmented tabs on desktop (**Tasks** with count, **Groups** with count for L1+, **History**, **Users** with pending flare badge for L2+, **Account**), a **Light / Dark theme toggle**, and a slide-over offcanvas menu on mobile.
- **Tasks tab (primary focus: view, add, count):**
  - Compact metric chips (`active`, `overdue`, `awaiting review`) paired with **Published | Nearing Due** sort toggle.
  - Single-line WhatsApp-style composer with **More options** button (`#newTaskOptions`) stowing optional **Deadline** and **Flares** (max 3/task) out of sight until needed.
- **No full-page reload on button press:** Mutating forms (add task, mark complete, edit, delete, approve/reject completion) submit via AJAX (`app/static/js/ajax.js`). Submit buttons are disabled while the request is in flight, so slow connections cannot double-submit. The task panel (`#task-panel`) swaps in place; a toast banner reports success or failure.
  - Clean, scannable task rows: primary text + right-aligned urgency pill, quiet metadata line (author, approved flare, timestamp, group link/badge, up to 3 flares, status pill), single quick **✓** button to mark complete, **Review** button for authorized reviewers (opens `#reviewTaskModal`), and a **`⋮`** menu opening `#editTaskModal` (text, deadline, flares, public-share toggle) or `#confirmModal` (delete).
- **Groups tab (L1+, hidden from Guests):** Full-width clean group list + **New Group** modal button (L2+).
- **Group workspace (`/groups/<id>`):** Full-width task board with a clickable WhatsApp-style header (**Group Info** button) opening a slide-over drawer containing the About section, Members list + Add/Remove, collapsible **Edit group name & about**, and **Delete Group…** modal trigger. Deleting a group routes pending tasks (public / delete / move) and completed tasks (public history / delete) atomically; after deletion, any stale `GET /groups/<id>` or repeated `POST /groups/<id>/delete` shows a friendly flash and redirects to `/` instead of a 404.
- **History tab (Public | Groups segmented filter):**
  - **Public** stash shows completed tasks with `group_id IS NULL`.
  - **Groups** stash (L1+, hidden from Guests) shows completed tasks from visible groups — including tasks that had `"Also show on Public Board"` enabled (marked `"Shared publicly"` so Public and Group stashes remain cleanly separated).
- **Users tab (L2+):** Full-width **Registered Users** table with rare actions stowed behind top-right buttons: **Flare Approvals** (`#approvalsModal`), **Message Flares** (`#messageFlaresModal`), and **Add User** (`#createUserModal`).
- **Account tab:**
  - Identity summary card with initials avatar and role badge.
  - **My Role Flare** card (L1+) showing current status (`Approved` / `Pending approval` / `Rejected`) + optional reviewer note; submitting or editing always resets status to **Pending** and hides the badge publicly until L2+ re-approves (blank clears it).
  - **Change My Password** form (L1+) with show/hide toggles and live match status feedback (after user types in confirm field).
  - Read-only notice + **Sign in with an account** link for Guests (L0).
  - **Security & Workspace Features** card summarizing L1 signup/owner CRUD, auto role resolution, optional task deadlines with Nearing Deadline view & urgency badges, theme toggle, CSRF/CSP/HTTPS hardening, and sleep-aware preflight.

### 4. Health Check & Sleep-Aware Form Submission
- **GET `/healthz`:** Executes `SELECT 1` against PostgreSQL. Returns `{"status": "ok", "build_id": "..."}` (`200`) or `{"status": "unhealthy"}` (`503`).
- **Client script:** `app/static/js/service-warmup.js` (tested by `tests/service-warmup.test.mjs`).
  - Intercepts every `form[method="POST" i]` submit before sending form data.
  - Polls same-origin `/healthz` (10s timeout per request, 2s retry interval, 120s max wait).
  - After 2.5s of delay, shows `#service-wake-status` wake-up notice and disables submit buttons until healthy.
- **AJAX layer:** `app/static/js/ajax.js` takes over once the service is ready (`data-service-ready`). It submits `form[data-ajax="1"]` via `fetch()`, disables buttons in flight (no double-submit), swaps the `#task-panel` fragment in place (no full-page reload), and shows a toast banner with the flash message. service-warmup.js and ajax.js coordinate via `dataset.warming` / `dataset.service-ready` so only one submission fires.
