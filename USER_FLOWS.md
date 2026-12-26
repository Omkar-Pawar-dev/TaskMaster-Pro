# User Flows

This document tracks every user-facing screen, role permission, navigation path, and interaction flow in TaskMaster Pro. It is **dev-only** and excluded from public `master` by `scripts/promote_master.py`.

Update this file on every code change that adds, removes, or changes any user-facing screen, control, navigation path, or interaction flow.

## Role Levels

| Level | Role | Permissions |
| --- | --- | --- |
| `0` | Guest | View tasks only (no credentials required on login). |
| `1` | User | View tasks, add tasks, change own password. |
| `2` | Manager | Level 1 permissions plus edit/delete tasks, create Level 1 users, delete Level 1 users. |
| `3` | Superadmin | Level 2 permissions plus create users of any level, delete lower-level users, reset passwords for any user. |

## Screens & Flows

### 1. Login (`/login`)
- **Template:** `app/templates/login.html`
- **GET `/login`:** Renders role selector and credential fields.
- **POST `/login`:**
  - Missing `role` → flashes `"Please select a role."` and re-renders `/login`.
  - `role == 0` (Guest) → clears session, sets `role_level = 0`, `username = "Guest"`, redirects to `/`.
  - `role >= 1` → validates `username`, `password`, and exact `role_level` match against `User` table; on success clears session, stores `user_id`, `role_level`, and `username`, and redirects to `/`. On failure flashes `"Invalid credentials or role selection"`.

### 2. Logout (`/logout`)
- **GET `/logout`:** Clears session and redirects to `/login`.

### 3. Main Task Dashboard (`/`)
- **Template:** `app/templates/index.html`
- **Auth guard:** Redirects to `/login` when `role_level` is not in session.
- **Auto-cleanup:** Deletes tasks older than 2 days before rendering the list (newest first).
- **Controls & Actions:**
  - **Add task** (`POST /add`, requires Level 1+): creates a `Todo` linked to `session["user_id"]`, redirects to `/`.
  - **Edit task** (`POST /edit/<task_id>`, requires Level 2+): updates `task` content if non-empty, flashes `"Task updated!"`, redirects to `/`.
  - **Delete task** (`POST /delete/<task_id>`, requires Level 2+): removes task and redirects to `/`.
  - **Change own password** (`POST /change_password`, requires `user_id` in session): checks non-empty match between `new_password` and `confirm_password`, updates password hash, flashes status, redirects to `/`.
  - **Create user** (`POST /create_user`, requires Level 2+): Managers (Level 2) may only create Level 1 users; rejects duplicate usernames; flashes status and redirects to `/`.
  - **Reset password** (`POST /reset_password/<user_id>`, requires Level 3): sets non-empty password for target user, flashes status, redirects to `/`.
  - **Delete user** (`POST /delete_user/<user_id>`, requires Level 2+): rejects deleting a user of equal or higher level; removes user, flashes status, redirects to `/`.

### 4. Health Check & Sleep-Aware Form Submission
- **GET `/healthz`:** Executes `SELECT 1` against PostgreSQL. Returns `{"status": "ok", "build_id": "..."}` (`200`) or `{"status": "unhealthy"}` (`503`).
- **Client script:** `app/static/js/service-warmup.js` (tested by `tests/service-warmup.test.mjs`).
  - Intercepts every `form[method="POST" i]` submit before sending form data.
  - Polls same-origin `/healthz` (10s timeout per request, 2s retry interval, 120s max wait).
  - After 2.5s of delay, shows `#service-wake-status`: *"The free service may be waking after idle. Keep this page open; your form has not been sent."*
  - Disables submit buttons while warming and restores them afterwards.
  - When `/healthz` reports `status: "ok"`, hides the status banner and resumes the original form submission via `form.requestSubmit(...)`.
  - If still unavailable after 120s, shows *"The service is still unavailable. Your form was not sent."* with a **Retry connection** button.
