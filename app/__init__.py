import os
from pathlib import Path

from flask import Flask
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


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


def create_app(test_config=None):
    flask_app = Flask(__name__)
    flask_app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY"),
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL"),
        BUILD_ID=None,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=True,
        PREFERRED_URL_SCHEME="https",
    )
    if test_config is not None:
        flask_app.config.update(test_config)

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

    with flask_app.app_context():
        from app.models import Todo, User

        db.create_all()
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

    flask_app.register_blueprint(auth_bp)
    flask_app.register_blueprint(tasks_bp)
    flask_app.register_blueprint(admin_bp)

    return flask_app
