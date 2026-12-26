# User Flows

This document tracks every user-facing screen, role permission, navigation path, and interaction flow in TaskMaster Pro / Chat. It is **dev-only** and excluded from public `master` by `scripts/promote_master.py`.

Update this file on every code change that adds, removes, or changes any user-facing screen, control, navigation path, or interaction flow.

## Role Levels

| Level | Role | Permissions |
| --- | --- | --- |
| `0` | Guest | Read-only view of `#general` group chat (no DMs, no sending). |
| `1` | User | Self-signup on `/login`. Send/edit/delete own messages in `#general`, connect via `@username` requests, exchange 1:1 DMs with accepted contacts, change own `@username` and password. |
| `2` | Manager | Level 1 permissions plus moderate (edit/delete) any message in `#general`, create/remove L1 users. |
| `3` | Superadmin | Level 2 permissions plus create Managers (L2), remove lower-level users, reset passwords. |

## Screens & Flows

### 1. Sign In & Create Account (`/login`, `/register`)
- **Template:** `app/templates/login.html` (+ `app/static/css/app.css`, `app/static/js/ui.js`)
- **Standard sign-in (`POST /login`):** Automatic role resolution from DB, CSRF protected, timing-safe dummy check for unknown usernames, categorized flash alerts.
- **Create Account (`POST /register`):** Self-service Level 1 signup with password confirmation, duplicate check, and immediate sign-in to `/`.
- **Guest access (`POST /login`, `role=0`):** Read-only entry into `#general`.

### 2. Real-Time Chat Workspace (`/`, `/chat/dm/<peer_id>`)
- **Template:** `app/templates/chat.html` (+ `app/static/css/chat.css`, `app/static/js/chat.js`)
- **Transport:** Flask-SocketIO (`threading` + Gunicorn `gthread`) with instant `fetch` + CSRF fallback.
- **Sidebar:**
  - User profile header with `@username`, role label, **Account & @username** modal trigger (`POST /account/username`, `POST /change_password`), and Sign out.
  - **Connect via `@username`** form (`POST /contacts/request`): looks up target user, creates a pending `ContactRequest` (or auto-accepts if the other user already requested you!).
  - **#general** shared group room with last-message preview.
  - **Incoming Requests** (`POST /contacts/requests/<id>/respond` with `accept` / `decline`).
  - **Direct Messages** list showing **only accepted contacts** with last-message previews.
  - **Sent Requests** list showing `Pending` status.
- **Main Chat Pane:**
  - Live WebSocket connection dot + typing indicator (`@user is typing…`).
  - Outgoing messages aligned right (emerald bubbles); incoming aligned left (white bubbles).
  - Edit (`POST /messages/<id>/edit`) and Delete (`POST /messages/<id>/delete`) modals strictly enforced: L1 owns their own messages; L2+ can also moderate `#general`.
  - **DM Privacy:** Unconnected users cannot view, send, or join another pair's DM room (HTTP `403` / Socket.IO ignored).

### 3. Legacy Task Board (`/tasks`)
- Retained non-destructively at `/tasks` (accessible from the chat header's **Tasks** link).
- Same L0/L1/L2/L3 permissions and 48h auto-expiry behavior as before.

### 4. Security & Health Check
- Synchronizer CSRF token (`session["_csrf_token"]` + `hmac.compare_digest`) enforced on all `POST`/`PUT`/`PATCH`/`DELETE`.
- Strict CSP (`script-src 'self' https://cdn.jsdelivr.net https://cdn.socket.io`, `connect-src 'self' ws: wss:`).
- `/healthz` executes `SELECT 1` against PostgreSQL and returns `{"status": "ok", "build_id": "..."}`.
