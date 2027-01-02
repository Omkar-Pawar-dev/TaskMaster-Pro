# Security Policy

## Reporting a Vulnerability

**Do not open a public GitHub issue for security vulnerabilities.**

TaskMaster Pro accepts vulnerability reports exclusively through **GitHub Private Vulnerability Reporting** (so reports stay confidential and personal contact emails remain private):

1. Open the repository's **Security** tab on GitHub.
2. Click **Advisories** in the left sidebar.
3. Click **Report a vulnerability**.
4. Include as much helpful detail as possible:
   - Affected file path, route, or feature
   - Steps to reproduce or a minimal proof of concept
   - Expected vs. actual behavior
   - Estimated impact (e.g., privilege escalation, data exposure, CSRF bypass)
   - Optional suggested fix or mitigation

## Supported Versions

| Branch / Version | Supported | Notes |
| --- | :---: | --- |
| `master` (latest promoted production build) | Yes | Deployed live on Render; promoted from verified `dev` commits |
| `dev` (active integration branch) | Yes | All fixes land here first via PR before promoting to `master` |
| Older commits / archived branches | No | Please test against the latest `dev` or live `master` build |

## Response Expectations

This is a maintainer-run project, so responses are **best-effort**:

- **Initial acknowledgement:** within **5 business days**
- **Triage & fix priority:** critical auth/RBAC/injection issues are prioritized first
- **Coordinated disclosure:** please allow reasonable time to verify, ship a fix to `dev`, promote to `master`, and verify `/healthz` before public disclosure

## Security Model & Scope

### In Scope

- **Authentication & sessions:** password verification, Google OAuth (OIDC state/nonce/S256 PKCE, verified email checks, explicit account linking), session cookie flags (`HttpOnly`, `Secure`, `SameSite`), and 12-hour session expiry
- **Role-based access control (RBAC):** L0 Guest, L1 Standard User, L2 Manager, and L3 Superadmin enforcement on routes, task ownership, group management, flare approvals, and role promotions/downgrades
- **Request & input hardening:** synchronizer CSRF token validation on mutating POST forms, SQLAlchemy ORM query parameterization, null-byte/control-char stripping, length limits, and the global `before_request` URL injection guard in `app/__init__.py`
- **Browser security headers:** Content-Security-Policy (no inline scripts), `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, and production `HSTS`
- **Secrets handling:** unintended exposure of `DATABASE_URL`, `SECRET_KEY`, `SUPERADMIN_PASS`, or Google OAuth credentials

### Out of Scope / Known Behavior

- **Free-tier cold starts & availability:** Render sleeping after idle, transient startup delays, or volumetric DoS against the free-tier demo deployment
- **Google Cloud OAuth Testing mode:** access denials for emails not added to the consent screen's Test users list while OAuth publishing status is **Testing** (intended provider-side behavior)
- **Browser `localStorage` theme preference:** light/dark mode preference is stored locally and is non-sensitive
- **Automated scanners without demonstrated impact** or theoretical best-practice notes that lack a reproducible exploit path
