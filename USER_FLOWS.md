# User Flows

This document tracks every user-facing screen, role permission, navigation path, and interaction flow in TaskMaster Pro. It is **dev-only** and excluded from public `master` by `scripts/promote_master.py`.

Update this file on every code change that adds, removes, or changes any user-facing screen, control, navigation path, or interaction flow.

## Role Levels

| Level | Role | Permissions |
| --- | --- | --- |
| `0` | Guest | View tasks only (via the **Continue as Guest (Read-only)** action on `/login`). |
| `1` | User | Create tasks, edit/delete **own** tasks, view everyone else's tasks, change own password. Username/password and Google signup on `/login` always create L1 accounts. |
| `2` | Manager | Level 1 permissions plus edit/delete tasks, manage existing users, and delete Level 1 users. Cannot create accounts or promote users to L2. |
| `3` | Superadmin | Level 2 permissions plus promote L1 users to L2, manage roles, delete lower-level users, and reset passwords for any user. Cannot create accounts. |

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
- **Google sign-in (`GET /login/google` → `GET /auth/google/callback`):**
  - The **Sign in with Google** control is shown only when both server-side Google OAuth credentials are configured. Partial configuration is clearly reported without displaying credential values.
  - Uses the server-side OIDC authorization-code flow with state and S256 PKCE; only a verified Google email is accepted.
  - Shows a short test-mode note under the Google control; an `access_denied` callback explains that the email may not be on the tester list and advises contacting the developer.
  - An already-linked L1/L2 account signs in. A new identity must choose a unique username and creates an L1 account. Matching email addresses never link accounts automatically; Google linking requires an authenticated Account action.
  - Google OAuth cannot create or link L3 accounts. L3 users continue using password sign-in.
- **Self-service L1 account creation (`POST /register`):**
  - Available directly from the **Create Account** tab on `/login`.
  - Creates an account with a user-chosen username and password, always assigning **Level 1 (Standard User)** server-side (ignores any client-supplied role).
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
  - Compact global **Working on** box above the task list (L1–L3 only) showing all tasks currently claimed across Public Board and Groups (`X/3` counter, **Public** or group link badge, `Pending review` pill when awaiting approval, quick **Stop** button on active items; muted one-line bar when `0/3`).
  - Single-line WhatsApp-style composer with **More options** button (`#newTaskOptions`) stowing optional **Deadline**, **Workers** (`1` default, `2`, `3`, `5`, or `All (unlimited)`), and **Flares** (max 3/task) out of sight until needed.
  - Clean, scannable task rows: primary text + right-aligned urgency pill, quiet metadata line (author, approved flare, timestamp, group link/badge, up to 3 flares, worker count/chips with manager `×` remove button where allowed, status pill), **Working on it** / **Stop** / **Full** / **Limit 3/3** button on active tasks, single quick **✓** button to mark complete, **Review** button for authorized reviewers (opens `#reviewTaskModal` with optional note and unchecked-by-default **free workers on reject** checkbox), and a **`⋮`** menu opening `#editTaskModal` (text, deadline, max workers, flares, public-share toggle) or `#confirmModal` (delete).
- **Groups tab (L1+, hidden from Guests):** Full-width clean group list + **New Group** modal button (L2+).
- **Group workspace (`/groups/<id>`):** Full-width task board with a clickable WhatsApp-style header (**Group Info** button) opening a slide-over drawer containing the About section, Members list + Add/Remove, collapsible **Edit group name & about**, and **Delete Group…** modal trigger. Navigating to or submitting actions against a deleted/missing group redirects cleanly to `/` with an info flash instead of returning HTTP 404.
- **History tab (Public | Groups segmented filter):**
  - **Public** stash shows completed tasks with `group_id IS NULL`.
  - **Groups** stash (L1+, hidden from Guests) shows completed tasks from visible groups — including tasks that had `"Also show on Public Board"` enabled (marked `"Shared publicly"` so Public and Group stashes remain cleanly separated).
- **Users tab (L2+):** Full-width **Registered Users** table (other Superadmin L3 accounts are hidden; the signed-in L3 can see their own row. L3 accounts remain hidden from Group **Add Member** dropdowns). Only L3 can **Upgrade** L1 → L2; L3 can also **Downgrade** L2 → L1. Upgrades to L3 and downgrades to L0 are strictly blocked. L3 can **Reset** passwords and **Remove** lower-level users. Higher-level users (`role_level > target.role_level`) can also **Set/Edit Flare** (via `#editUserFlareModal`, approved immediately) or **Remove Flare** (via confirmation modal) for lower-level users. Deletion is blocked with an explanation while the account owns tasks or groups; nullable authorship/review references and group memberships are cleaned up when deletion succeeds. Removing a Google-linked account releases its Google identity for future signup. Account creation is available only through public username/password or Google sign-up; the Users tab has no create-account action.
- **Flare approvals:** A signed-in L3 sees their own pending flare in the approval queue and may approve it; other L3 accounts remain hidden.
- **Account tab:**
  - Identity summary card with initials avatar and role badge.
  - **My Role Flare** card (L1+) showing current status (`Approved` / `Pending approval` / `Rejected`) + optional reviewer note; submitting or editing always resets status to **Pending** and hides the badge publicly until L2+ re-approves (blank clears it).
  - **Change My Password** form (L1+) with show/hide toggles and live match status feedback (after user types in confirm field).
  - **Google account** section for L1/L2: shows the linked Google email without offering replacement, or provides a CSRF-protected **Link Google account** action (`POST /account/google/link`) when Google OAuth is configured. Linking requires the already authenticated account, rejects identities linked to another user, and never matches accounts by email. L3 and Guest accounts have no Google-link control.
  - Read-only notice + **Sign in with an account** link for Guests (L0).
  - **Role Level** card (L2 only): lets a Manager step down to Level 1 (User) via confirmation modal, updating their session immediately. L1 cannot downgrade to L0; sole L3 cannot self-downgrade.
  - **Security** card listing security-only protections (CSRF tokens, strict CSP, HTTPS-only `HttpOnly`/`SameSite=Lax` cookies with 12-hour lifetime, salted password hashing, parameterized ORM SQLi protection, and URL injection guards). Workspace feature overview lives on `/login` and `Readme.md`.

### 4. Health Check & Sleep-Aware Form Submission
- **GET `/healthz`:** Executes `SELECT 1` against PostgreSQL. Returns `{"status": "ok", "build_id": "..."}` (`200`) or `{"status": "unhealthy"}` (`503`).
- **Client script:** `app/static/js/service-warmup.js` (tested by `tests/service-warmup.test.mjs`).
  - Intercepts every `form[method="POST" i]` submit before sending form data.
  - Polls same-origin `/healthz` (10s timeout per request, 2s retry interval, 120s max wait).
  - After 2.5s of delay, shows `#service-wake-status` wake-up notice and disables submit buttons until healthy; once `/healthz` is healthy, buttons stay disabled through form submission to prevent double-submits on slow connections (re-enabled only if the service stays unavailable).
