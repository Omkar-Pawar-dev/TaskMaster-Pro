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
- **Navigation:** Sticky top bar with inline segmented tabs on desktop (**Tasks**, **Groups** for L1+, **History**, **Users** for L2+, **Account**), a **Light / Dark theme toggle**, and a slide-over offcanvas menu on mobile.
- **Summary metrics row:** Displays active task count, **Overdue** count, and current access level.
- **Tasks tab:**
  - Shows active/pending-approval public tasks plus group tasks whose publisher enabled **"Also show on Public Board"** (labeled with a group badge for L1+ or `"Shared from group"` for Guests without exposing group URLs).
  - Quick-add task composer at top (L1+) with optional **Deadline** selector (No deadline / Countdown preset `1h`–`7d` or custom hours / Exact UTC date & time) and optional **Message Flare** picker (max 3 per task).
  - Clean row layout with author initials avatar, username, **approved** User Flare badge (if any), UTC timestamp, deadline urgency pill, attached Message Flare pills, and completion status (`Awaiting approval` / `Returned: <note>`).
  - Completion workflow controls: any L1+ can click **Mark Complete** → enters `pending_approval`; **L2+** (public tasks) or **group creator L2 / L3** (group tasks) can **Approve** (archives to History) or **Reject** with an optional note (returns to `active`).
  - Inline edit form (with `Keep deadline` default so text edits preserve `due_at`, plus clear/preset/exact options and collapsible **Flares** picker) + **Save** button and modal-confirmed **Delete** button for **L2+ on any task** and **L1 on their own tasks** (other users' tasks render read-only for L1) — properly separated sibling `<form>` elements with accessible `#confirmModal`.
  - Friendly empty state when no tasks exist.
- **History tab (Public | Groups segmented filter):**
  - **Public** stash shows completed tasks with `group_id IS NULL`.
  - **Groups** stash (L1+, hidden from Guests) shows completed tasks from visible groups — including tasks that had `"Also show on Public Board"` enabled (marked `"Shared publicly"` so Public and Group stashes remain cleanly separated).
  - Displays full task details: description, author + approved flare, flares, deadline, completion requester, approver, timestamp, and optional reviewer note.
- **Groups tab (L1+, completely hidden from Guests):**
  - **Create Group** form (L2+) with name and about section; creator is automatically added as a member.
  - **Your Groups** cards showing L1 joined groups, L2 created/joined groups, or all groups for L3, with member/task counts and **Open Group** link.
- **Group workspace (`/groups/<id>`, L1+ authorized members/owners/L3):**
  - Group header with `name`, `about`, creator, counts, and **Published | Nearing Deadline** sort toggle.
  - Group task composer with deadlines, message flares (max 3), and **"Also show on Public Board"** toggle.
  - Member list with **Add / Remove** controls (group creator L2 or L3; creator cannot be removed) and **Edit Group Details** form.
  - **Danger Zone → Delete Group…** (group creator L2 or L3): high-friction modal with irreversible warning showing exact affected member/pending/completed counts, radio choices for **Pending tasks** (Make public / Move to another group the creator belongs to, resetting public-share flag off / Delete permanently) and **Completed tasks** (Move to Public History / Delete permanently), plus **exact group name type-to-confirm** input that unlocks **Delete Group Permanently**.
- **Users tab (L2+):**
  - Displays a pending count badge on the tab button (desktop & mobile) when user flare requests await review.
  - **Flare Approvals Queue** card listing pending user role flare requests with optional review note, **Approve**, and **Reject** actions.
  - **Message Flares** manager card to create reusable tags (allowlisted color palette) and modal-confirmed delete.
  - Add Team Member form (L2 creates L1 only; L3 creates L1 or L2) with password visibility toggle.
  - Registered Users table with initials avatars, approved user flares, color-coded role badges, **Reset Password** modal (L3), and modal-confirmed **Remove** action (strictly lower role levels).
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
