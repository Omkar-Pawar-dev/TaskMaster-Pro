# AI-assisted development progress

Use this log to resume multi-step engineering work across agent sessions. Keep entries short and sanitized; link to an issue or pull request instead of copying its contents.

| Date | Task / reference | Status | Changes and verification |
| --- | --- | --- | --- |
| 2026-12-26 | Render-Neon production recovery | Blocked: restore `SECRET_KEY` and correct `DATABASE_URL` | Reviewed production app startup, models/routes, templates, runtime dependencies, promotion workflow, and `render.yaml`. Production files match `origin/master`; Render build succeeded and uses the expected master branch, Gunicorn command, and `/healthz` path. Neon CLI's pooled production URI passes read-only `SELECT 1`, while the latest Render DB log rejected its stored password. The user reports removing `SECRET_KEY`, which production startup requires. No CORS configuration or cross-origin API calls found; the only fetch is same-origin `/healthz`. Compile, 11 Python tests, and 1 Node test pass. Oregon-to-EU database placement can add latency but does not explain password rejection. No application code change. |
| 2026-12-26 | Repository engineering workflow setup | Complete | Added CI, Copilot profiles, sanitized logs, and initial app tests; compile, 3 tests, and workflow YAML parsing passed. |
| 2026-12-26 | Production-only deployment and branch split | Prepared; Render pending | PostgreSQL-only startup, production allowlist, free-tier Render blueprint, build-aware deployment verification, and sleep-aware forms; Python and Node tests pass. |
| 2026-12-26 | PostgreSQL driver startup fix | Complete | Normalize PostgreSQL URL dialects to the installed psycopg2 driver; regression test passes with all 7 app tests. |
| 2026-12-26 | Bounded Render deployment verification | Complete | Stale-build and missing-endpoint responses fail immediately; transient failures retry for at most three minutes. Health-check unit tests pass. |
| 2026-12-26 | Project-local Neon agent setup | Complete | Added VS Code project MCP OAuth config and all seven Neon skills; Neon CLI 9.25.0, OAuth sign-in, VS Code plugin, and skill status verified; no credentials are stored in MCP config. |

## Entry format

Add one row per meaningful task with the date, issue/PR reference or short task label, status, changed areas, and verification commands/results. Do not record prompts, chat transcripts, secrets, personal data, database contents, or raw task text.
