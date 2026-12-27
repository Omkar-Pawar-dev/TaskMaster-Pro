"""
Local test runner for TaskMaster Pro.

Sets up a local (SQLite) development server so you can manually test the
AJAX/no-reload changes and the group-delete-404 fix without touching
production environment variables.

Usage (PowerShell):
    python scripts/local_test.py

Then open http://127.0.0.1:5000/ in your browser.

The script creates an in-memory SQLite database, seeds one L2 manager
("manager" / "manager-pw") and one L1 user ("user" / "user-pw"), starts
Flask's dev server on port 5000, and prints the test accounts.
"""

import os
import sys

# Ensure the repo root is on sys.path so `app` and `seed` import cleanly
# regardless of the working directory the script is launched from.
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

# --- Local (non-production) environment ------------------------------------
# create_app() only enforces SECRET_KEY / DATABASE_URL / SUPERADMIN_* / BUILD_ID
# when flask_app.testing is False. We set TESTING=True so those checks are
# skipped, and use an in-memory SQLite database.
os.environ.setdefault("FLASK_APP", "run.py")
os.environ.setdefault("FLASK_ENV", "development")
os.environ.setdefault("SECRET_KEY", "local-test-secret-do-not-use-in-production")
os.environ.setdefault("SQLALCHEMY_DATABASE_URI", "sqlite:///:memory:")
os.environ.setdefault("SESSION_COOKIE_SECURE", "False")
os.environ.setdefault("CSRF_ENABLED", "True")
os.environ.setdefault("BUILD_ID", "local-test-build")
os.environ.setdefault("SUPERADMIN_USER", "admin")
os.environ.setdefault("SUPERADMIN_PASS", "admin-pass")

from app import create_app, db
from app.models import Group, GroupMember, Todo, User, utc_now_naive
from seed import seed_database

PORT = 5000


def seed_local_data(flask_app):
    """Seed a small set of local accounts so the UI isn't empty on first load."""
    with flask_app.app_context():
        # Create an L2 manager and an L1 user for manual testing.
        if not User.query.filter_by(username="manager").first():
            manager = User(username="manager", role_level=2)
            manager.set_password("manager-pw")
            db.session.add(manager)
        if not User.query.filter_by(username="user").first():
            user = User(username="user", role_level=1)
            user.set_password("user-pw")
            db.session.add(user)
        db.session.commit()

        manager = User.query.filter_by(username="manager").first()
        user = User.query.filter_by(username="user").first()

        # Create one group owned by the manager, with the user as a member.
        if not Group.query.filter_by(name="Local Test Group").first():
            group = Group(
                name="Local Test Group",
                about="Created by scripts/local_test.py for manual testing.",
                created_by_id=manager.id,
            )
            db.session.add(group)
            db.session.flush()
            db.session.add(
                GroupMember(group_id=group.id, user_id=manager.id, added_by_id=manager.id)
            )
            db.session.add(
                GroupMember(group_id=group.id, user_id=user.id, added_by_id=manager.id)
            )
            db.session.add_all(
                [
                    Todo(task="Try adding a task (AJAX, no reload)", user_id=manager.id, group_id=None),
                    Todo(task="Try deleting this task (AJAX, no reload)", user_id=user.id, group_id=None),
                    Todo(task="Group-only task", user_id=manager.id, group_id=group.id, is_public=False),
                ]
            )
            db.session.commit()


def main():
    flask_app = create_app({"TESTING": True})
    seed_local_data(flask_app)

    print("=" * 60)
    print("TaskMaster Pro - local test server")
    print("=" * 60)
    print(f"URL:        http://127.0.0.1:{PORT}/")
    print(f"Database:   in-memory SQLite (reset on restart)")
    print()
    print("Test accounts:")
    print("  - L2 Manager: manager / manager-pw  (can create groups, users, approve flares)")
    print("  - L1 User:    user / user-pw        (can edit/delete own tasks only)")
    print("  - Guest:      (read-only, no login)")
    print()
    print("What to test:")
    print("  1. Add / edit / delete a task - confirm the page does NOT reload.")
    print("  2. Double-click delete quickly - confirm only one submission fires.")
    print("  3. Create a group, then delete it - confirm friendly flash + redirect.")
    print("  4. Visit /groups/<deleted-id> after deletion - confirm friendly flash.")
    print()
    print("Press CTRL+C to stop the server.")
    print("=" * 60)

    flask_app.run(host="127.0.0.1", port=PORT, debug=True, use_reloader=False)


if __name__ == "__main__":
    main()
