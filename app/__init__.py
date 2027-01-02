import hmac
import logging
import os
import secrets
from datetime import timedelta
from pathlib import Path

from flask import Flask, abort, request, session
from sqlalchemy import inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

_MUTATING_METHODS = frozenset({"POST", "PUT", "PATCH", "DELETE"})
_CSP_POLICY = "; ".join([
    "default-src 'self'",
    "script-src 'self' https://cdn.jsdelivr.net",
    "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com",
    "font-src 'self' https://cdn.jsdelivr.net https://fonts.gstatic.com data:",
    "img-src 'self' data:",
    "connect-src 'self'",
    "frame-ancestors 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "object-src 'none'",
])


def _normalize_postgresql_url(database_url):
    try:
        database_url = make_url(database_url)
    except ArgumentError as exc:
        raise RuntimeError("DATABASE_URL must be a valid PostgreSQL connection URL.") from exc

    if database_url.get_backend_name() != "postgresql":
        raise RuntimeError("Production requires PostgreSQL; SQLite is not supported.")
    if database_url.drivername not in {
        "postgresql",
        "postgresql+psycopg",
        "postgresql+psycopg2",
    }:
        raise RuntimeError("DATABASE_URL specifies an unsupported PostgreSQL driver.")

    return database_url.set(drivername="postgresql+psycopg2")


def _get_or_create_csrf_token():
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_urlsafe(32)
        session["_csrf_token"] = token
    return token


def ensure_schema(engine=None):
    """Idempotently add newly introduced columns to existing production/local tables."""
    target_engine = engine if engine is not None else db.engine
    inspector = inspect(target_engine)
    tables = set(inspector.get_table_names())
    dialect = target_engine.dialect.name
    datetime_sql = "TIMESTAMP" if dialect == "postgresql" else "DATETIME"

    if "todo" in tables:
        todo_columns = {col["name"] for col in inspector.get_columns("todo")}
        bool_default = "TRUE" if dialect == "postgresql" else "1"
        bool_type = "BOOLEAN" if dialect == "postgresql" else "INTEGER"
        todo_additions = [
            ("due_at", datetime_sql),
            ("group_id", "INTEGER"),
            ("is_public", f"{bool_type} NOT NULL DEFAULT {bool_default}"),
            ("status", "VARCHAR(20) NOT NULL DEFAULT 'active'"),
            ("completion_requested_by_id", "INTEGER"),
            ("completion_requested_at", datetime_sql),
            ("completed_by_id", "INTEGER"),
            ("completed_at", datetime_sql),
            ("review_note", "VARCHAR(300)"),
            ("max_workers", "INTEGER DEFAULT 1"),
        ]
        for col_name, col_type in todo_additions:
            if col_name not in todo_columns:
                with target_engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE todo ADD COLUMN {col_name} {col_type}"))
        todo_indexes = {idx["name"] for idx in inspector.get_indexes("todo")}
        if "ix_todo_due_at" not in todo_indexes:
            with target_engine.begin() as conn:
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_todo_due_at ON todo (due_at)"))
        if "ix_todo_group_id" not in todo_indexes:
            with target_engine.begin() as conn:
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_todo_group_id ON todo (group_id)"))
        if "ix_todo_status" not in todo_indexes:
            with target_engine.begin() as conn:
                conn.execute(text("CREATE INDEX IF NOT EXISTS ix_todo_status ON todo (status)"))

    if "user" in tables:
        user_columns = {col["name"] for col in inspector.get_columns("user")}
        user_additions = [
            ("flare_label", "VARCHAR(32)"),
            ("flare_color", "VARCHAR(16)"),
            ("flare_status", "VARCHAR(16) NOT NULL DEFAULT 'none'"),
            ("flare_reviewed_by_id", "INTEGER"),
            ("flare_reviewed_at", datetime_sql),
            ("flare_review_note", "VARCHAR(200)"),
            ("google_sub", "VARCHAR(64)"),
            ("email", "VARCHAR(254)"),
        ]
        user_table_sql = '"user"' if dialect == "postgresql" else "user"
        for col_name, col_type in user_additions:
            if col_name not in user_columns:
                with target_engine.begin() as conn:
                    conn.execute(text(f"ALTER TABLE {user_table_sql} ADD COLUMN {col_name} {col_type}"))
        user_inspector = inspect(target_engine)
        google_sub_unique_index = any(
            idx.get("unique")
            and idx.get("column_names") == ["google_sub"]
            for idx in user_inspector.get_indexes("user")
        )
        google_sub_unique_constraint = any(
            constraint.get("column_names") == ["google_sub"]
            for constraint in user_inspector.get_unique_constraints("user")
        )
        if not (google_sub_unique_index or google_sub_unique_constraint):
            with target_engine.begin() as conn:
                conn.execute(
                    text(
                        f"CREATE UNIQUE INDEX IF NOT EXISTS uq_user_google_sub "
                        f"ON {user_table_sql} (google_sub)"
                    )
                )


def create_app(test_config=None):
    flask_app = Flask(__name__)
    flask_app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL"),
        GOOGLE_CLIENT_ID=os.environ.get("GOOGLE_CLIENT_ID"),
        GOOGLE_CLIENT_SECRET=os.environ.get("GOOGLE_CLIENT_SECRET"),
        BUILD_ID=None,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=True,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=12),
        PREFERRED_URL_SCHEME="https",
        CSRF_ENABLED=True,
    )
    if test_config is not None:
        flask_app.config.update(test_config)

    google_client_id = flask_app.config.get("GOOGLE_CLIENT_ID")
    google_client_secret = flask_app.config.get("GOOGLE_CLIENT_SECRET")
    flask_app.config["GOOGLE_OAUTH_ENABLED"] = bool(
        google_client_id and google_client_secret
    )
    flask_app.config["GOOGLE_OAUTH_PARTIAL_CONFIG"] = bool(
        google_client_id
    ) != bool(google_client_secret)
    if flask_app.config["GOOGLE_OAUTH_PARTIAL_CONFIG"]:
        flask_app.logger.warning(
            "Google OAuth configuration is incomplete; sign-in and linking are disabled."
        )
    elif flask_app.config["GOOGLE_OAUTH_ENABLED"]:
        from authlib.integrations.flask_client import OAuth

        # Authlib's PKCE debug message includes the generated verifier.
        logging.getLogger(
            "authlib.integrations.base_client.sync_app"
        ).setLevel(logging.INFO)
        oauth = OAuth(flask_app)
        flask_app.extensions["google_oauth"] = oauth.register(
            name="google",
            server_metadata_url=(
                "https://accounts.google.com/.well-known/openid-configuration"
            ),
            client_id=google_client_id,
            client_secret=google_client_secret,
            client_kwargs={
                "scope": "openid email profile",
                "code_challenge_method": "S256",
            },
        )

    build_id_path = Path(__file__).resolve().parent.parent / "BUILD_ID"
    if build_id_path.is_file():
        flask_app.config["BUILD_ID"] = build_id_path.read_text(encoding="utf-8").strip()

    if not flask_app.testing:
        if not flask_app.config["BUILD_ID"]:
            raise RuntimeError("BUILD_ID is missing; deploy from a promoted master build.")
        if not flask_app.config["SECRET_KEY"]:
            raise RuntimeError("SECRET_KEY must be configured for production.")

        database_url = flask_app.config["SQLALCHEMY_DATABASE_URI"]
        if not database_url:
            raise RuntimeError("DATABASE_URL must point to the production PostgreSQL database.")
        flask_app.config["SQLALCHEMY_DATABASE_URI"] = _normalize_postgresql_url(
            database_url
        ).render_as_string(hide_password=False)

        if not os.environ.get("SUPERADMIN_USER") or not os.environ.get("SUPERADMIN_PASS"):
            raise RuntimeError("SUPERADMIN_USER and SUPERADMIN_PASS must be configured.")

    db.init_app(flask_app)

    @flask_app.context_processor
    def inject_csrf_token():
        return {
            "csrf_token": _get_or_create_csrf_token,
            "google_oauth_enabled": flask_app.config["GOOGLE_OAUTH_ENABLED"],
            "google_oauth_partial_config": flask_app.config[
                "GOOGLE_OAUTH_PARTIAL_CONFIG"
            ],
        }

    @flask_app.before_request
    def guard_url_injection():
        from urllib.parse import unquote

        raw_path = request.path or ""
        raw_query = request.query_string.decode("latin-1", errors="ignore")
        decoded_path = unquote(raw_path)
        decoded_query = unquote(raw_query)
        for part in (raw_path, decoded_path, raw_query, decoded_query):
            if any(ord(ch) < 32 or ord(ch) == 127 for ch in part):
                abort(400, description="Invalid characters in URL.")
        if "\\" in decoded_path or "//" in raw_path or "//" in decoded_path:
            abort(400, description="Invalid URL path.")
        return None

    @flask_app.before_request
    def protect_csrf():
        if not flask_app.config.get("CSRF_ENABLED", True):
            return None
        if request.method not in _MUTATING_METHODS:
            return None
        expected = session.get("_csrf_token")
        provided = (
            request.form.get("csrf_token")
            or request.headers.get("X-CSRFToken")
            or ""
        )
        if not expected or not provided or not hmac.compare_digest(expected, provided):
            abort(400, description="Invalid or missing CSRF token.")
        return None

    @flask_app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault(
            "Permissions-Policy", "geolocation=(), microphone=(), camera=()"
        )
        response.headers.setdefault("Content-Security-Policy", _CSP_POLICY)
        if not flask_app.testing:
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        return response

    with flask_app.app_context():
        from app.models import Group, GroupMember, MessageFlare, Todo, User, todo_flare

        db.create_all()
        ensure_schema()
        if not flask_app.testing:
            from seed import seed_database

            seed_database(flask_app)

    @flask_app.get("/healthz")
    def healthcheck():
        try:
            db.session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            db.session.rollback()
            flask_app.logger.exception("Database health check failed.")
            return {"status": "unhealthy"}, 503
        return {"status": "ok", "build_id": flask_app.config["BUILD_ID"]}, 200

    from app.routes.auth import auth_bp
    from app.routes.tasks import tasks_bp
    from app.routes.admin import admin_bp
    from app.routes.flares import flares_bp
    from app.routes.groups import groups_bp

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(tasks_bp)
    flask_app.register_blueprint(admin_bp)
    flask_app.register_blueprint(flares_bp)
    flask_app.register_blueprint(groups_bp)

    return flask_app
