from datetime import datetime, timedelta, timezone
import os
import re
import unittest
from unittest.mock import patch

from sqlalchemy import create_engine, inspect, text

from app import _normalize_postgresql_url, create_app, db, ensure_schema
from app.models import Group, GroupMember, MessageFlare, Todo, User, utc_now_naive
from app.routes.tasks import _compute_deadline_meta


class TaskMasterAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "SESSION_COOKIE_SECURE": False,
                "CSRF_ENABLED": False,
                "BUILD_ID": "test-build",
            }
        )

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()

    def setUp(self):
        with self.app.app_context():
            db.drop_all()
            db.create_all()
        self.client = self.app.test_client()

    def test_guest_can_view_dashboard(self):
        response = self.client.post("/login", data={"role": "0"}, follow_redirects=True)

        self.assertEqual(response.status_code, 200)
        with self.client.session_transaction() as session:
            self.assertEqual(session["role_level"], 0)

    def test_dashboard_redirects_unauthenticated_visitors(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 302)
        self.assertIn("/login", response.headers["Location"])

    def test_standard_user_can_create_task(self):
        with self.app.app_context():
            user = User(username="member", role_level=1)
            user.set_password("test-password")
            db.session.add(user)
            db.session.commit()
            user_id = user.id

        with self.client.session_transaction() as session:
            session["user_id"] = user_id
            session["role_level"] = 1

        response = self.client.post("/add", data={"new_task": "Review the release"})

        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            task = Todo.query.one()
            self.assertEqual(task.task, "Review the release")
            self.assertEqual(task.user_id, user_id)

    def test_health_check_requires_database(self):
        response = self.client.get("/healthz")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok", "build_id": "test-build"})

    def test_google_oauth_config_initializes_authlib_client(self):
        oauth_app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-oauth-client",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "SESSION_COOKIE_SECURE": False,
                "GOOGLE_CLIENT_ID": "configured-client-id",
                "GOOGLE_CLIENT_SECRET": "configured-client-secret",
            }
        )
        try:
            self.assertTrue(oauth_app.config["GOOGLE_OAUTH_ENABLED"])
            self.assertIn("google_oauth", oauth_app.extensions)
            client = oauth_app.test_client()
            login = client.get("/login")
            self.assertIn(
                "If Google reports access denied",
                login.get_data(as_text=True),
            )
            with client.session_transaction() as current_session:
                current_session["_google_oauth_flows"] = {
                    "test-state": {"action": "login"}
                }
            denied = client.get(
                "/auth/google/callback",
                query_string={"state": "test-state", "error": "access_denied"},
                follow_redirects=True,
            )
            self.assertIn(
                "may not be on the test-user list",
                denied.get_data(as_text=True),
            )
        finally:
            with oauth_app.app_context():
                db.session.remove()
                db.drop_all()
                db.engine.dispose()

    def test_production_rejects_sqlite_database(self):
        with patch.dict(
            os.environ,
            {
                "DATABASE_URL": "sqlite:///todo.db",
                "SECRET_KEY": "test-secret",
                "SUPERADMIN_USER": "admin",
                "SUPERADMIN_PASS": "test-password",
            },
        ):
            with self.assertRaisesRegex(RuntimeError, "requires PostgreSQL"):
                create_app({"BUILD_ID": "test"})

    def test_postgresql_url_selecting_psycopg_uses_installed_driver(self):
        normalized = _normalize_postgresql_url(
            "postgresql+psycopg://user:password@db.example/app?sslmode=require"
        )

        self.assertEqual(normalized.drivername, "postgresql+psycopg2")
        self.assertEqual(normalized.host, "db.example")
        self.assertEqual(normalized.query["sslmode"], "require")

    def test_create_app_preserves_postgresql_password_in_uri(self):
        with (
            patch.dict(
                os.environ,
                {
                    "DATABASE_URL": "postgresql://neondb_owner:real-secret-pw@db.example/neondb?sslmode=require",
                    "SECRET_KEY": "test-secret",
                    "SUPERADMIN_USER": "admin",
                    "SUPERADMIN_PASS": "test-password",
                },
            ),
            patch.object(db, "init_app"),
            patch.object(db, "create_all"),
            patch("app.ensure_schema"),
            patch("seed.seed_database"),
        ):
            prod_app = create_app({"BUILD_ID": "test-build"})

        uri = prod_app.config["SQLALCHEMY_DATABASE_URI"]
        self.assertTrue(uri.startswith("postgresql+psycopg2://"))
        self.assertIn(":real-secret-pw@", uri)
        self.assertNotIn("***", uri)

    def test_login_resolves_role_automatically_and_strips_username(self):
        with self.app.app_context():
            manager = User(username="alice", role_level=2)
            manager.set_password("strong-pass")
            db.session.add(manager)
            db.session.commit()

        response = self.client.post(
            "/login",
            data={"username": "  alice  ", "password": "strong-pass"},
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(session["username"], "alice")
            self.assertEqual(session["role_level"], 2)

    def test_invalid_login_renders_error_message_and_no_credential_hints(self):
        response = self.client.post(
            "/login",
            data={"username": "ghost", "password": "wrong"},
        )

        self.assertEqual(response.status_code, 401)
        html = response.get_data(as_text=True)
        self.assertIn("Invalid username or password", html)
        self.assertNotIn("Hint: l1", html)
        self.assertNotIn("Hint: l2", html)

    def test_malformed_role_returns_400_without_crashing(self):
        response = self.client.post(
            "/login",
            data={"role": "not-a-number", "username": "alice", "password": "x"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("Invalid role selection", response.get_data(as_text=True))

    def test_authenticated_user_visiting_login_redirects_to_dashboard(self):
        with self.client.session_transaction() as session:
            session["role_level"] = 0
            session["username"] = "Guest"

        response = self.client.get("/login")
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.headers["Location"], "/")

    def test_self_service_register_creates_l1_user_and_ignores_role_escalation(self):
        response = self.client.post(
            "/register",
            data={
                "username": "  newbie  ",
                "password": "my-password",
                "confirm_password": "my-password",
                "role_level": "3",  # must be ignored
            },
            follow_redirects=False,
        )

        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as session:
            self.assertEqual(session["username"], "newbie")
            self.assertEqual(session["role_level"], 1)
        with self.app.app_context():
            user = User.query.filter_by(username="newbie").one()
            self.assertEqual(user.role_level, 1)

    def test_register_rejects_duplicate_username_and_mismatched_passwords(self):
        with self.app.app_context():
            existing = User(username="taken", role_level=1)
            existing.set_password("secret")
            db.session.add(existing)
            db.session.commit()

        dup = self.client.post(
            "/register",
            data={"username": "taken", "password": "pw", "confirm_password": "pw"},
        )
        self.assertEqual(dup.status_code, 409)
        self.assertIn("already taken", dup.get_data(as_text=True))

        mismatch = self.client.post(
            "/register",
            data={"username": "fresh", "password": "pw1", "confirm_password": "pw2"},
        )
        self.assertEqual(mismatch.status_code, 400)
        self.assertIn("Passwords do not match", mismatch.get_data(as_text=True))

    def test_l1_user_can_edit_and_delete_own_task_only(self):
        with self.app.app_context():
            alice = User(username="alice", role_level=1)
            alice.set_password("a-pass")
            bob = User(username="bob", role_level=1)
            bob.set_password("b-pass")
            db.session.add_all([alice, bob])
            db.session.commit()

            alice_task = Todo(task="Alice task", user_id=alice.id)
            bob_task = Todo(task="Bob task", user_id=bob.id)
            db.session.add_all([alice_task, bob_task])
            db.session.commit()
            alice_id = alice.id
            alice_task_id = alice_task.id
            bob_task_id = bob_task.id

        with self.client.session_transaction() as session:
            session["user_id"] = alice_id
            session["role_level"] = 1
            session["username"] = "alice"

        # Dashboard shows edit form for own task only
        dashboard = self.client.get("/").get_data(as_text=True)
        self.assertIn(f"/edit/{alice_task_id}", dashboard)
        self.assertNotIn(f"/edit/{bob_task_id}", dashboard)
        self.assertIn("Bob task", dashboard)

        # Cannot edit or delete Bob's task
        self.client.post(f"/edit/{bob_task_id}", data={"updated_task": "Hacked"})
        self.client.post(f"/delete/{bob_task_id}")
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, bob_task_id).task, "Bob task")

        # Can edit and delete own task
        self.client.post(f"/edit/{alice_task_id}", data={"updated_task": "Alice updated"})
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, alice_task_id).task, "Alice updated")

        self.client.post(f"/delete/{alice_task_id}")
        with self.app.app_context():
            self.assertIsNone(db.session.get(Todo, alice_task_id))

    def test_old_tasks_are_not_auto_deleted_after_48_hours(self):
        with self.app.app_context():
            user = User(username="keeper", role_level=1)
            user.set_password("pw")
            db.session.add(user)
            db.session.commit()
            old_task = Todo(
                task="Five days old task",
                user_id=user.id,
                date_created=utc_now_naive() - timedelta(days=5),
            )
            db.session.add(old_task)
            db.session.commit()
            user_id = user.id

        with self.client.session_transaction() as session:
            session["user_id"] = user_id
            session["role_level"] = 1
            session["username"] = "keeper"

        html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Five days old task", html)
        with self.app.app_context():
            self.assertEqual(Todo.query.count(), 1)

    def test_deadline_preset_exact_and_edit_keep_clear(self):
        with self.app.app_context():
            user = User(username="planner", role_level=1)
            user.set_password("pw")
            db.session.add(user)
            db.session.commit()
            user_id = user.id

        with self.client.session_transaction() as session:
            session["user_id"] = user_id
            session["role_level"] = 1
            session["username"] = "planner"

        # Add with preset countdown
        self.client.post(
            "/add",
            data={"new_task": "Preset task", "deadline_mode": "preset", "deadline_preset": "6h"},
        )
        # Add with exact UTC datetime
        self.client.post(
            "/add",
            data={
                "new_task": "Exact task",
                "deadline_mode": "exact",
                "deadline_exact": "2030-01-15T14:30",
            },
        )
        with self.app.app_context():
            preset_task = Todo.query.filter_by(task="Preset task").one()
            exact_task = Todo.query.filter_by(task="Exact task").one()
            self.assertIsNotNone(preset_task.due_at)
            self.assertEqual(exact_task.due_at, datetime(2030, 1, 15, 14, 30))
            exact_id = exact_task.id

        # Editing text with deadline_mode=keep preserves due_at
        self.client.post(
            f"/edit/{exact_id}",
            data={"updated_task": "Exact task updated", "deadline_mode": "keep"},
        )
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, exact_id).due_at, datetime(2030, 1, 15, 14, 30))

        # Clearing deadline sets due_at to None
        self.client.post(
            f"/edit/{exact_id}",
            data={"updated_task": "Exact task cleared", "deadline_mode": "none"},
        )
        with self.app.app_context():
            self.assertIsNone(db.session.get(Todo, exact_id).due_at)

    def test_deadline_urgency_tiers_and_sort_view(self):
        now = datetime(2026, 12, 26, 12, 0, 0)
        self.assertEqual(_compute_deadline_meta(None, now)["tier"], "neutral")
        self.assertEqual(_compute_deadline_meta(now + timedelta(days=5), now)["tier"], "neutral")
        self.assertEqual(_compute_deadline_meta(now + timedelta(days=2), now)["tier"], "upcoming")
        self.assertEqual(_compute_deadline_meta(now + timedelta(hours=5), now)["tier"], "soon")
        self.assertEqual(_compute_deadline_meta(now + timedelta(minutes=30), now)["tier"], "due")
        self.assertEqual(_compute_deadline_meta(now - timedelta(hours=3), now)["tier"], "due")
        self.assertEqual(_compute_deadline_meta(now - timedelta(hours=30), now)["tier"], "long-overdue")

        with self.app.app_context():
            user = User(username="sorter", role_level=1)
            user.set_password("pw")
            db.session.add(user)
            db.session.commit()
            current = utc_now_naive()
            t_none = Todo(task="No deadline task", user_id=user.id, due_at=None)
            t_later = Todo(task="Later task", user_id=user.id, due_at=current + timedelta(days=10))
            t_overdue = Todo(task="Long overdue task", user_id=user.id, due_at=current - timedelta(days=2))
            db.session.add_all([t_none, t_later, t_overdue])
            db.session.commit()
            user_id = user.id

        with self.client.session_transaction() as session:
            session["user_id"] = user_id
            session["role_level"] = 1
            session["username"] = "sorter"

        html = self.client.get("/?sort=deadline").get_data(as_text=True)
        self.assertLess(html.index("Long overdue task"), html.index("Later task"))
        self.assertLess(html.index("Later task"), html.index("No deadline task"))
        self.assertIn("is-long-overdue", html)

    def test_ensure_schema_is_idempotent_on_legacy_todo_table(self):
        engine = create_engine("sqlite://")
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE todo ("
                    "id INTEGER PRIMARY KEY, "
                    "task VARCHAR(2000) NOT NULL, "
                    "user_id INTEGER NOT NULL, "
                    "date_created DATETIME)"
                )
            )
        ensure_schema(engine)
        ensure_schema(engine)  # second run must be a no-op
        cols = {c["name"] for c in inspect(engine).get_columns("todo")}
        self.assertIn("due_at", cols)

    def test_message_flare_crud_requires_l2_and_max_three_per_task(self):
        with self.app.app_context():
            l1 = User(username="u1", role_level=1)
            l1.set_password("pw")
            l2 = User(username="m2", role_level=2)
            l2.set_password("pw")
            db.session.add_all([l1, l2])
            db.session.commit()
            l1_id, l2_id = l1.id, l2.id

        # L1 cannot create message flare
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "u1"
        self.client.post("/flares/message", data={"name": "Nope", "color": "rose"})
        with self.app.app_context():
            self.assertEqual(MessageFlare.query.count(), 0)

        # L2 creates 4 flares
        with self.client.session_transaction() as session:
            session["user_id"] = l2_id
            session["role_level"] = 2
            session["username"] = "m2"
        for name, color in (("Urgent", "rose"), ("Backend", "indigo"), ("Docs", "sky"), ("Extra", "amber")):
            self.client.post("/flares/message", data={"name": name, "color": color})
        with self.app.app_context():
            flare_ids = [f.id for f in MessageFlare.query.order_by(MessageFlare.id.asc()).all()]
            self.assertEqual(len(flare_ids), 4)

        # L1 cannot attach 4 flares to one task
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "u1"
        self.client.post("/add", data={"new_task": "Too many flares", "flare_ids": [str(i) for i in flare_ids]})
        with self.app.app_context():
            self.assertEqual(Todo.query.count(), 0)

        # L1 can attach 3 existing flares to their own task
        self.client.post("/add", data={"new_task": "Three flares ok", "flare_ids": [str(i) for i in flare_ids[:3]]})
        with self.app.app_context():
            t = Todo.query.one()
            self.assertEqual(len(t.flares), 3)

    def test_user_flare_hidden_until_approved_and_edit_resets_to_pending(self):
        with self.app.app_context():
            l1 = User(username="dev1", role_level=1)
            l1.set_password("pw")
            l2 = User(username="mgr2", role_level=2)
            l2.set_password("pw")
            db.session.add_all([l1, l2])
            db.session.commit()
            t = Todo(task="Dev1 task", user_id=l1.id)
            db.session.add(t)
            db.session.commit()
            l1_id, l2_id = l1.id, l2.id

        # L1 requests a flare
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "dev1"
        self.client.post("/flares/user/request", data={"flare_label": "QA Lead", "flare_color": "emerald"})

        # Guest cannot see pending flare on public board
        with self.client.session_transaction() as session:
            session.clear()
            session["role_level"] = 0
            session["username"] = "Guest"
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("QA Lead", guest_html)

        # L1 cannot approve their own flare
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "dev1"
        self.client.post(f"/flares/user/{l1_id}/approve")
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l1_id).flare_status, "pending")

        # L2 approves it -> now visible publicly
        with self.client.session_transaction() as session:
            session["user_id"] = l2_id
            session["role_level"] = 2
            session["username"] = "mgr2"
        self.client.post(f"/flares/user/{l1_id}/approve", data={"review_note": "Looks good"})

        with self.client.session_transaction() as session:
            session.clear()
            session["role_level"] = 0
            session["username"] = "Guest"
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("QA Lead", guest_html)

        # L1 edits their flare -> resets to pending & hidden again
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "dev1"
        self.client.post("/flares/user/request", data={"flare_label": "Staff Eng", "flare_color": "sky"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l1_id).flare_status, "pending")
            self.assertFalse(db.session.get(User, l1_id).has_approved_flare)

        with self.client.session_transaction() as session:
            session.clear()
            session["role_level"] = 0
            session["username"] = "Guest"
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("Staff Eng", guest_html)

    def test_l3_can_see_and_approve_own_flare(self):
        with self.app.app_context():
            superadmin = User(
                username="visible_superadmin",
                role_level=3,
                flare_label="Workspace Owner",
                flare_color="indigo",
                flare_status="pending",
            )
            superadmin.set_password("pw")
            db.session.add(superadmin)
            db.session.commit()
            superadmin_id = superadmin.id

        with self.client.session_transaction() as current_session:
            current_session["user_id"] = superadmin_id
            current_session["role_level"] = 3
            current_session["username"] = "visible_superadmin"

        dashboard = self.client.get("/").get_data(as_text=True)
        self.assertIn("visible_superadmin", dashboard)
        self.assertIn(f"/flares/user/{superadmin_id}/approve", dashboard)
        self.assertNotIn(f"/reset_password/{superadmin_id}", dashboard)

        response = self.client.post(
            f"/flares/user/{superadmin_id}/approve",
            data={"review_note": "Verified"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            updated = db.session.get(User, superadmin_id)
            self.assertEqual(updated.flare_status, "approved")
            self.assertEqual(updated.flare_reviewed_by_id, superadmin_id)
            self.assertEqual(updated.flare_review_note, "Verified")

    def test_google_account_deletion_cleans_references_and_releases_identity(self):
        with self.app.app_context():
            superadmin = User(username="deletion_admin", role_level=3)
            google_user = User(
                username="google_user",
                role_level=1,
                google_sub="google-subject-to-release",
                email="reusable@example.test",
            )
            another_user = User(username="another_user", role_level=1)
            superadmin.set_password("pw")
            google_user.set_password("pw")
            another_user.set_password("pw")
            db.session.add_all((superadmin, google_user, another_user))
            db.session.commit()
            superadmin_id = superadmin.id
            google_user_id = google_user.id
            another_user_id = another_user.id

            group = Group(name="Membership", about="", created_by_id=another_user_id)
            db.session.add(group)
            db.session.commit()
            group_id = group.id
            db.session.add_all((
                GroupMember(
                    group_id=group_id,
                    user_id=google_user_id,
                    added_by_id=google_user_id,
                ),
                GroupMember(
                    group_id=group_id,
                    user_id=another_user_id,
                    added_by_id=google_user_id,
                ),
                MessageFlare(
                    name="Google Creator Flare",
                    color="indigo",
                    created_by_id=google_user_id,
                ),
                Todo(
                    task="Referenced completion",
                    user_id=another_user_id,
                    completion_requested_by_id=google_user_id,
                    completed_by_id=google_user_id,
                ),
            ))
            another_user.flare_reviewed_by_id = google_user_id
            db.session.commit()
            todo_id = Todo.query.filter_by(task="Referenced completion").one().id
            flare_id = MessageFlare.query.filter_by(
                name="Google Creator Flare"
            ).one().id

        with self.client.session_transaction() as current_session:
            current_session.clear()
            current_session.update({
                "user_id": superadmin_id,
                "role_level": 3,
                "username": "deletion_admin",
            })
        response = self.client.post(
            f"/delete_user/{google_user_id}",
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, google_user_id))
            self.assertIsNone(
                db.session.get(User, another_user_id).flare_reviewed_by_id
            )
            self.assertEqual(
                GroupMember.query.filter_by(
                    group_id=group_id, user_id=google_user_id
                ).count(),
                0,
            )
            self.assertIsNone(
                GroupMember.query.filter_by(
                    group_id=group_id, user_id=another_user_id
                ).one().added_by_id
            )
            self.assertIsNone(db.session.get(MessageFlare, flare_id).created_by_id)
            todo = db.session.get(Todo, todo_id)
            self.assertIsNone(todo.completion_requested_by_id)
            self.assertIsNone(todo.completed_by_id)

            replacement = User(
                username="replacement_google_user",
                role_level=1,
                google_sub="google-subject-to-release",
                email="reusable@example.test",
            )
            replacement.set_password("pw")
            db.session.add(replacement)
            db.session.commit()
            self.assertIsNotNone(replacement.id)

    def test_user_deletion_is_blocked_while_account_owns_tasks_or_groups(self):
        with self.app.app_context():
            superadmin = User(username="block_delete_admin", role_level=3)
            member = User(username="content_owner", role_level=1)
            superadmin.set_password("pw")
            member.set_password("pw")
            db.session.add_all((superadmin, member))
            db.session.commit()
            superadmin_id, member_id = superadmin.id, member.id
            db.session.add_all((
                Todo(task="Keep this task", user_id=member_id),
                Group(name="Owned group", about="", created_by_id=member_id),
            ))
            db.session.commit()

        with self.client.session_transaction() as current_session:
            current_session.clear()
            current_session.update({
                "user_id": superadmin_id,
                "role_level": 3,
                "username": "block_delete_admin",
            })
        response = self.client.post(
            f"/delete_user/{member_id}",
            follow_redirects=True,
        )
        self.assertIn("owns 1 task(s) and 1 group(s)", response.get_data(as_text=True))
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(User, member_id))
            self.assertEqual(Todo.query.filter_by(user_id=member_id).count(), 1)
            self.assertEqual(Group.query.filter_by(created_by_id=member_id).count(), 1)

    def test_ensure_schema_adds_user_flare_columns_idempotently(self):
        engine = create_engine("sqlite://")
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE user ("
                    "id INTEGER PRIMARY KEY, "
                    "username VARCHAR(80) NOT NULL UNIQUE, "
                    "password_hash VARCHAR(256) NOT NULL, "
                    "role_level INTEGER NOT NULL)"
                )
            )
        ensure_schema(engine)
        ensure_schema(engine)
        cols = {c["name"] for c in inspect(engine).get_columns("user")}
        for col in (
            "flare_label",
            "flare_color",
            "flare_status",
            "flare_reviewed_by_id",
            "flare_reviewed_at",
            "flare_review_note",
            "google_sub",
            "email",
        ):
            self.assertIn(col, cols)
        unique_google_sub = any(
            index.get("unique")
            and index.get("column_names") == ["google_sub"]
            for index in inspect(engine).get_indexes("user")
        )
        self.assertTrue(unique_google_sub)

    def test_groups_hidden_from_guests_and_scoped_by_membership(self):
        with self.app.app_context():
            mgr1 = User(username="mgr1", role_level=2)
            mgr1.set_password("pw")
            mgr2 = User(username="mgr2", role_level=2)
            mgr2.set_password("pw")
            l1_in = User(username="l1_in", role_level=1)
            l1_in.set_password("pw")
            l1_out = User(username="l1_out", role_level=1)
            l1_out.set_password("pw")
            db.session.add_all([mgr1, mgr2, l1_in, l1_out])
            db.session.commit()
            mgr1_id, mgr2_id, l1_in_id, l1_out_id = mgr1.id, mgr2.id, l1_in.id, l1_out.id

        # Guest cannot see Groups tab or create groups
        with self.client.session_transaction() as session:
            session["role_level"] = 0
            session["username"] = "Guest"
        guest_html = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("groups-tab", guest_html)

        # mgr1 creates a group and adds l1_in
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = mgr1_id
            session["role_level"] = 2
            session["username"] = "mgr1"
        self.client.post("/groups", data={"name": "Alpha", "about": "Core team"})
        with self.app.app_context():
            g = Group.query.filter_by(name="Alpha").one()
            gid = g.id
        self.client.post(f"/groups/{gid}/members/add", data={"user_id": str(l1_in_id)})

        # Guest blocked from /groups/<id>
        with self.client.session_transaction() as session:
            session.clear()
            session["role_level"] = 0
            session["username"] = "Guest"
        res_guest = self.client.get(f"/groups/{gid}")
        self.assertEqual(res_guest.status_code, 302)

        # l1_out cannot view Alpha
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = l1_out_id
            session["role_level"] = 1
            session["username"] = "l1_out"
        out_dash = self.client.get("/").get_data(as_text=True)
        self.assertNotIn(f"/groups/{gid}", out_dash)
        self.assertEqual(self.client.get(f"/groups/{gid}").status_code, 302)

        # l1_in can view Alpha and add a private task + a publicly shared task
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = l1_in_id
            session["role_level"] = 1
            session["username"] = "l1_in"
        self.assertEqual(self.client.get(f"/groups/{gid}").status_code, 200)
        self.client.post("/add", data={"new_task": "Secret group task", "group_id": str(gid), "return_to": "group"})
        self.client.post(
            "/add",
            data={"new_task": "Shared group task", "group_id": str(gid), "is_public": "1", "return_to": "group"},
        )

        # Public board shows shared group task, hides secret group task
        with self.client.session_transaction() as session:
            session.clear()
            session["role_level"] = 0
            session["username"] = "Guest"
        pub_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("Shared group task", pub_html)
        self.assertNotIn("Secret group task", pub_html)
        self.assertNotIn(f"/groups/{gid}", pub_html)

        # mgr2 (another L2, not creator/member) cannot edit Alpha or remove members
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = mgr2_id
            session["role_level"] = 2
            session["username"] = "mgr2"
        self.client.post(f"/groups/{gid}/edit", data={"name": "Hijacked", "about": "No"})
        self.client.post(f"/groups/{gid}/members/remove/{l1_in_id}")
        with self.app.app_context():
            self.assertEqual(db.session.get(Group, gid).name, "Alpha")
            self.assertIsNotNone(GroupMember.query.filter_by(group_id=gid, user_id=l1_in_id).first())

    def test_ensure_schema_adds_group_columns_to_todo(self):
        engine = create_engine("sqlite://")
        with engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE todo ("
                    "id INTEGER PRIMARY KEY, "
                    "task VARCHAR(2000) NOT NULL, "
                    "user_id INTEGER NOT NULL, "
                    "date_created DATETIME)"
                )
            )
        ensure_schema(engine)
        ensure_schema(engine)
        cols = {c["name"] for c in inspect(engine).get_columns("todo")}
        self.assertIn("due_at", cols)
        self.assertIn("group_id", cols)
        self.assertIn("is_public", cols)
        self.assertIn("status", cols)
        self.assertIn("completion_requested_by_id", cols)
        self.assertIn("completed_by_id", cols)
        self.assertIn("completed_at", cols)
        self.assertIn("review_note", cols)

    def test_completion_workflow_and_separated_history(self):
        with self.app.app_context():
            l1 = User(username="worker", role_level=1)
            l1.set_password("pw")
            owner_l2 = User(username="owner2", role_level=2)
            owner_l2.set_password("pw")
            other_l2 = User(username="other2", role_level=2)
            other_l2.set_password("pw")
            db.session.add_all([l1, owner_l2, other_l2])
            db.session.commit()

            g = Group(name="Ops", about="Ops team", created_by_id=owner_l2.id)
            db.session.add(g)
            db.session.flush()
            db.session.add_all([
                GroupMember(group_id=g.id, user_id=owner_l2.id, added_by_id=owner_l2.id),
                GroupMember(group_id=g.id, user_id=other_l2.id, added_by_id=owner_l2.id),
                GroupMember(group_id=g.id, user_id=l1.id, added_by_id=owner_l2.id),
            ])
            pub_task = Todo(task="Public deliverable", user_id=l1.id, group_id=None, is_public=True)
            grp_task = Todo(task="Group shared deliverable", user_id=l1.id, group_id=g.id, is_public=True)
            db.session.add_all([pub_task, grp_task])
            db.session.commit()
            l1_id, owner_id, other_id = l1.id, owner_l2.id, other_l2.id
            pub_id, grp_id, gid = pub_task.id, grp_task.id, g.id

        # L1 marks both tasks complete -> enters pending_approval
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "worker"
        self.client.post(f"/tasks/{pub_id}/complete-request")
        self.client.post(f"/tasks/{grp_id}/complete-request", data={"return_to": "group"})
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, pub_id).status, "pending_approval")
            self.assertEqual(db.session.get(Todo, grp_id).status, "pending_approval")

        # L1 cannot self-approve
        self.client.post(f"/tasks/{pub_id}/complete-approve")
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, pub_id).status, "pending_approval")

        # Non-creator L2 (other2) can reject public task with a note,
        # but CANNOT approve the group task created by owner2.
        with self.client.session_transaction() as session:
            session["user_id"] = other_id
            session["role_level"] = 2
            session["username"] = "other2"
        self.client.post(f"/tasks/{pub_id}/complete-reject", data={"review_note": "Add tests first"})
        self.client.post(f"/tasks/{grp_id}/complete-approve", data={"return_to": "group"})
        with self.app.app_context():
            t_pub = db.session.get(Todo, pub_id)
            self.assertEqual(t_pub.status, "active")
            self.assertEqual(t_pub.review_note, "Add tests first")
            self.assertEqual(db.session.get(Todo, grp_id).status, "pending_approval")

        # L1 re-requests public task; owner2 approves both
        with self.client.session_transaction() as session:
            session["user_id"] = l1_id
            session["role_level"] = 1
            session["username"] = "worker"
        self.client.post(f"/tasks/{pub_id}/complete-request")

        with self.client.session_transaction() as session:
            session["user_id"] = owner_id
            session["role_level"] = 2
            session["username"] = "owner2"
        self.client.post(f"/tasks/{pub_id}/complete-approve", data={"review_note": "Shipped"})
        self.client.post(f"/tasks/{grp_id}/complete-approve", data={"return_to": "group"})

        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, pub_id).status, "completed")
            self.assertEqual(db.session.get(Todo, grp_id).status, "completed")

        # Dashboard separates Public History vs Group History (shared group task stays in Group History only)
        dash_html = self.client.get("/").get_data(as_text=True)
        pub_hist_section = dash_html.split('id="history-public"')[1].split('id="history-group"')[0]
        grp_hist_section = dash_html.split('id="history-group"')[1].split('id="admin"')[0]
        self.assertIn("Public deliverable", pub_hist_section)
        self.assertNotIn("Group shared deliverable", pub_hist_section)
        self.assertIn("Group shared deliverable", grp_hist_section)
        self.assertIn("Shared publicly", grp_hist_section)
        self.assertEqual(self.client.get(f"/groups/{gid}").status_code, 200)

    def test_safe_group_deletion_requires_exact_name_and_routes_tasks(self):
        with self.app.app_context():
            owner = User(username="owner", role_level=2)
            owner.set_password("pw")
            other_mgr = User(username="other_mgr", role_level=2)
            other_mgr.set_password("pw")
            db.session.add_all([owner, other_mgr])
            db.session.commit()

            g_src = Group(name="Legacy Team", about="Retiring", created_by_id=owner.id)
            g_dest = Group(name="Platform", about="New home", created_by_id=owner.id)
            g_other = Group(name="Foreign", about="Not creator's", created_by_id=other_mgr.id)
            db.session.add_all([g_src, g_dest, g_other])
            db.session.flush()
            db.session.add_all([
                GroupMember(group_id=g_src.id, user_id=owner.id, added_by_id=owner.id),
                GroupMember(group_id=g_dest.id, user_id=owner.id, added_by_id=owner.id),
                GroupMember(group_id=g_other.id, user_id=other_mgr.id, added_by_id=other_mgr.id),
            ])
            t_pending = Todo(task="Move me", user_id=owner.id, group_id=g_src.id, is_public=True, status="active")
            t_done = Todo(task="Archive me", user_id=owner.id, group_id=g_src.id, is_public=False, status="completed", completed_at=utc_now_naive())
            db.session.add_all([t_pending, t_done])
            db.session.commit()
            owner_id, other_id = owner.id, other_mgr.id
            src_id, dest_id, other_gid = g_src.id, g_dest.id, g_other.id
            pending_id, done_id = t_pending.id, t_done.id

        # Non-creator L2 cannot delete
        with self.client.session_transaction() as session:
            session["user_id"] = other_id
            session["role_level"] = 2
            session["username"] = "other_mgr"
        self.client.post(
            f"/groups/{src_id}/delete",
            data={"confirm_group_name": "Legacy Team", "pending_action": "delete", "completed_action": "delete"},
        )
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Group, src_id))

        # Owner with wrong confirmation text cannot delete
        with self.client.session_transaction() as session:
            session["user_id"] = owner_id
            session["role_level"] = 2
            session["username"] = "owner"
        self.client.post(
            f"/groups/{src_id}/delete",
            data={"confirm_group_name": "legacy team", "pending_action": "public", "completed_action": "public_history"},
        )
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Group, src_id))

        # Cannot move pending tasks into a group where creator is not a member
        self.client.post(
            f"/groups/{src_id}/delete",
            data={
                "confirm_group_name": "Legacy Team",
                "pending_action": "move",
                "target_group_id": str(other_gid),
                "completed_action": "public_history",
            },
        )
        with self.app.app_context():
            self.assertIsNotNone(db.session.get(Group, src_id))

        # Valid deletion: move pending -> Platform (resets is_public=False), completed -> Public History
        self.client.post(
            f"/groups/{src_id}/delete",
            data={
                "confirm_group_name": "Legacy Team",
                "pending_action": "move",
                "target_group_id": str(dest_id),
                "completed_action": "public_history",
            },
        )
        with self.app.app_context():
            self.assertIsNone(db.session.get(Group, src_id))
            moved = db.session.get(Todo, pending_id)
            self.assertEqual(moved.group_id, dest_id)
            self.assertFalse(moved.is_public)
            archived = db.session.get(Todo, done_id)
            self.assertIsNone(archived.group_id)
            self.assertTrue(archived.is_public)
            self.assertEqual(archived.status, "completed")


class SecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "security-test-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "SESSION_COOKIE_SECURE": False,
                "CSRF_ENABLED": True,
                "BUILD_ID": "test-build",
            }
        )

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.session.remove()
            db.drop_all()

    def setUp(self):
        with self.app.app_context():
            db.drop_all()
            db.create_all()
        self.client = self.app.test_client()

    def _get_csrf_token(self, path="/login"):
        self.client.get(path)
        with self.client.session_transaction() as sess:
            return sess["_csrf_token"]

    def test_csrf_blocks_missing_or_invalid_token_and_allows_valid_token(self):
        blocked_missing = self.client.post("/login", data={"role": "0"})
        self.assertEqual(blocked_missing.status_code, 400)

        token = self._get_csrf_token("/login")
        blocked_wrong = self.client.post(
            "/login", data={"role": "0", "csrf_token": "wrong-token"}
        )
        self.assertEqual(blocked_wrong.status_code, 400)

        allowed = self.client.post(
            "/login", data={"role": "0", "csrf_token": token}, follow_redirects=False
        )
        self.assertEqual(allowed.status_code, 302)

    def test_security_headers_are_present_and_script_csp_is_strict(self):
        response = self.client.get("/login")
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(
            response.headers.get("Referrer-Policy"), "strict-origin-when-cross-origin"
        )
        self.assertIn("Permissions-Policy", response.headers)
        csp = response.headers.get("Content-Security-Policy", "")
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("script-src 'self' https://cdn.jsdelivr.net;", csp)

    def test_sqli_payloads_cannot_bypass_login_or_drop_tables(self):
        with self.app.app_context():
            user = User(username="admin", role_level=3)
            user.set_password("real-admin-pass")
            db.session.add(user)
            db.session.commit()

        token = self._get_csrf_token("/login")
        for payload in ("' OR '1'='1", "admin'--", "admin' /*", "' UNION SELECT 1,2,3 --"):
            res = self.client.post(
                "/login",
                data={"username": payload, "password": "' OR '1'='1", "csrf_token": token},
            )
            self.assertEqual(res.status_code, 401)

        # Registering with SQLi-like text stores literally via ORM parameterization
        drop_payload = '"; DROP TABLE "user"; --'
        reg_res = self.client.post(
            "/register",
            data={
                "username": drop_payload,
                "password": "safe-password",
                "confirm_password": "safe-password",
                "csrf_token": token,
            },
            follow_redirects=False,
        )
        self.assertEqual(reg_res.status_code, 302)
        with self.app.app_context():
            self.assertEqual(User.query.count(), 2)
            self.assertIsNotNone(User.query.filter_by(username=drop_payload).first())

    def test_oversized_task_and_username_are_rejected_cleanly(self):
        token = self._get_csrf_token("/login")
        reg = self.client.post(
            "/register",
            data={
                "username": "a" * 81,
                "password": "valid-password",
                "confirm_password": "valid-password",
                "csrf_token": token,
            },
        )
        self.assertEqual(reg.status_code, 400)

    def test_theme_toggle_renders_on_login_and_dashboard_with_no_inline_scripts(self):
        login_html = self.client.get("/login").get_data(as_text=True)
        self.assertIn("data-theme-toggle", login_html)
        self.assertIn("ui.js", login_html)

        token = self._get_csrf_token("/login")
        self.client.post("/login", data={"role": "0", "csrf_token": token})
        dash_html = self.client.get("/").get_data(as_text=True)
        self.assertIn("data-theme-toggle", dash_html)
        self.assertIn('<h3 class="h6 fw-bold mb-2">Security</h3>', dash_html)
        self.assertNotIn("Security &amp; Workspace Features", dash_html)

    def test_missing_or_deleted_group_redirects_instead_of_404(self):
        with self.app.app_context():
            mgr = User(username="mgr_del", role_level=2)
            mgr.set_password("pw")
            db.session.add(mgr)
            db.session.commit()
            group = Group(name="Temp Group", about="To delete", created_by_id=mgr.id)
            db.session.add(group)
            db.session.flush()
            db.session.add(GroupMember(group_id=group.id, user_id=mgr.id, added_by_id=mgr.id))
            db.session.commit()
            mgr_id, gid = mgr.id, group.id

        with self.client.session_transaction() as session:
            session["user_id"] = mgr_id
            session["role_level"] = 2
            session["username"] = "mgr_del"

        token = self._get_csrf_token(f"/groups/{gid}")
        first = self.client.post(
            f"/groups/{gid}/delete",
            data={
                "csrf_token": token,
                "confirm_group_name": "Temp Group",
                "pending_action": "delete",
                "completed_action": "delete",
            },
        )
        self.assertEqual(first.status_code, 302)

        # Second delete (double-submit) redirects cleanly instead of 404
        token = self._get_csrf_token("/")
        second = self.client.post(
            f"/groups/{gid}/delete",
            data={
                "csrf_token": token,
                "confirm_group_name": "Temp Group",
                "pending_action": "delete",
                "completed_action": "delete",
            },
            follow_redirects=True,
        )
        self.assertEqual(second.status_code, 200)
        self.assertIn("That group no longer exists or was already deleted.", second.get_data(as_text=True))

        # Stale GET /groups/<id> and POST /groups/<id>/edit redirect cleanly instead of 404
        stale_get = self.client.get(f"/groups/{gid}", follow_redirects=False)
        self.assertEqual(stale_get.status_code, 302)
        self.assertTrue(stale_get.headers["Location"].endswith("/"))

        stale_edit = self.client.post(
            f"/groups/{gid}/edit",
            data={"csrf_token": token, "name": "Ghost", "about": ""},
            follow_redirects=False,
        )
        self.assertEqual(stale_edit.status_code, 302)
        self.assertTrue(stale_edit.headers["Location"].endswith("/"))

    def test_role_upgrade_downgrade_rules_and_l3_hidden(self):
        with self.app.app_context():
            l3 = User(username="hidden_superadmin", role_level=3)
            l3.set_password("pw")
            l2 = User(username="mgr_role", role_level=2)
            l2.set_password("pw")
            l2_other = User(username="mgr_other", role_level=2)
            l2_other.set_password("pw")
            l1 = User(username="user_role", role_level=1)
            l1.set_password("pw")
            db.session.add_all([l3, l2, l2_other, l1])
            db.session.commit()
            l3_id, l2_id, l2_other_id, l1_id = l3.id, l2.id, l2_other.id, l1.id

        # L3 can see their own row, but cannot remove or reset their own account.
        with self.client.session_transaction() as session:
            session["user_id"] = l3_id
            session["role_level"] = 3
            session["username"] = "hidden_superadmin"
        dash_l3 = self.client.get("/").get_data(as_text=True)
        self.assertIn("hidden_superadmin", dash_l3)
        self.assertNotIn(f"/delete_user/{l3_id}", dash_l3)
        self.assertNotIn(f"/reset_password/{l3_id}", dash_l3)

        # Sole L3 cannot self-downgrade to L2 or L1
        token = self._get_csrf_token("/")
        self.client.post(f"/users/{l3_id}/role", data={"csrf_token": token, "new_level": "2"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l3_id).role_level, 3)

        # L3 upgrades L1 -> L2, then downgrades L2 -> L1
        self.client.post(f"/users/{l1_id}/role", data={"csrf_token": token, "new_level": "2"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l1_id).role_level, 2)
        self.client.post(f"/users/{l1_id}/role", data={"csrf_token": token, "new_level": "1"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l1_id).role_level, 1)

        # Upgrading L2 -> L3 is blocked (only 1 Superadmin allowed)
        self.client.post(f"/users/{l2_id}/role", data={"csrf_token": token, "new_level": "3"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_id).role_level, 2)

        # Downgrading L1 -> L0 is strictly blocked
        self.client.post(f"/users/{l1_id}/role", data={"csrf_token": token, "new_level": "0"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l1_id).role_level, 1)

        # L2 cannot upgrade self to L3, cannot modify another L2, and L3 is hidden in Users tab
        with self.client.session_transaction() as session:
            session.clear()
            session["user_id"] = l2_id
            session["role_level"] = 2
            session["username"] = "mgr_role"
        dash_l2 = self.client.get("/").get_data(as_text=True)
        self.assertNotIn("hidden_superadmin", dash_l2)
        token = self._get_csrf_token("/")
        self.client.post(f"/users/{l2_id}/role", data={"csrf_token": token, "new_level": "3"})
        self.client.post(f"/users/{l2_other_id}/role", data={"csrf_token": token, "new_level": "1"})
        self.client.post(f"/users/{l3_id}/role", data={"csrf_token": token, "new_level": "1"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_id).role_level, 2)
            self.assertEqual(db.session.get(User, l2_other_id).role_level, 2)
            self.assertEqual(db.session.get(User, l3_id).role_level, 3)

        # L2 can self-downgrade to L1 and session role_level updates immediately
        self.client.post(f"/users/{l2_id}/role", data={"csrf_token": token, "new_level": "1"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_id).role_level, 1)
        with self.client.session_transaction() as session:
            self.assertEqual(session["role_level"], 1)

        # L1 cannot self-downgrade to L0
        self.client.post(f"/users/{l2_id}/role", data={"csrf_token": token, "new_level": "0"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_id).role_level, 1)

    def test_only_signup_flows_can_create_accounts(self):
        with self.app.app_context():
            manager = User(username="manager_create_test", role_level=2)
            manager.set_password("pw")
            superadmin = User(username="admin_create_test", role_level=3)
            superadmin.set_password("pw")
            db.session.add_all([manager, superadmin])
            db.session.commit()
            manager_id, superadmin_id = manager.id, superadmin.id

        for user_id, role_level, username in (
            (manager_id, 2, "manager_created"),
            (superadmin_id, 3, "admin_created"),
        ):
            with self.client.session_transaction() as current_session:
                current_session.clear()
                current_session["user_id"] = user_id
                current_session["role_level"] = role_level
                current_session["username"] = (
                    "manager_create_test" if role_level == 2 else "admin_create_test"
                )

            csrf_token = self._get_csrf_token("/")
            response = self.client.post(
                "/create_user",
                data={
                    "csrf_token": csrf_token,
                    "username": username,
                    "password": "test-password",
                    "target_level": "1",
                },
            )
            self.assertEqual(response.status_code, 404)
            dashboard = self.client.get("/").get_data(as_text=True)
            self.assertNotIn("Add User", dashboard)
            self.assertNotIn("createUserModal", dashboard)

        with self.app.app_context():
            self.assertIsNone(User.query.filter_by(username="manager_created").first())
            self.assertIsNone(User.query.filter_by(username="admin_created").first())

    def test_only_l3_can_promote_l1_accounts_to_l2(self):
        with self.app.app_context():
            manager = User(username="promotion_manager", role_level=2)
            superadmin = User(username="promotion_admin", role_level=3)
            user = User(username="promotion_user", role_level=1)
            stale_admin_user = User(username="stale_admin_user", role_level=1)
            for account in (manager, superadmin, user, stale_admin_user):
                account.set_password("pw")
            db.session.add_all((manager, superadmin, user, stale_admin_user))
            db.session.commit()
            manager_id = manager.id
            superadmin_id = superadmin.id
            user_id = user.id
            stale_admin_user_id = stale_admin_user.id

        with self.client.session_transaction() as current_session:
            current_session.clear()
            current_session.update({
                "user_id": manager_id,
                "role_level": 2,
                "username": "promotion_manager",
            })
        token = self._get_csrf_token("/")
        self.client.post(
            f"/users/{user_id}/role",
            data={"csrf_token": token, "new_level": "2"},
        )
        with self.app.app_context():
            self.assertEqual(db.session.get(User, user_id).role_level, 1)

        with self.client.session_transaction() as current_session:
            current_session.clear()
            current_session.update({
                "user_id": superadmin_id,
                "role_level": 3,
                "username": "promotion_admin",
            })
        token = self._get_csrf_token("/")
        self.client.post(
            f"/users/{user_id}/role",
            data={"csrf_token": token, "new_level": "2"},
        )
        with self.app.app_context():
            self.assertEqual(db.session.get(User, user_id).role_level, 2)
            db.session.get(User, superadmin_id).role_level = 2
            db.session.commit()

        # A stale L3 session cannot grant L2 after the account is downgraded.
        token = self._get_csrf_token("/")
        self.client.post(
            f"/users/{stale_admin_user_id}/role",
            data={"csrf_token": token, "new_level": "2"},
        )
        with self.app.app_context():
            self.assertEqual(db.session.get(User, stale_admin_user_id).role_level, 1)

    def test_url_injection_guard_blocks_control_chars_and_bad_paths(self):
        self.assertEqual(self.client.get("/?sort=deadline%0d%0aSet-Cookie:evil=1").status_code, 400)
        self.assertEqual(self.client.get("/?foo=%00bar").status_code, 400)
        self.assertEqual(self.client.get("/groups/1%5c..%5cadmin").status_code, 400)


class WorkingOnTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-secret",
                "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
                "SESSION_COOKIE_SECURE": False,
            }
        )
        self.client = self.app.test_client()
        with self.app.app_context():
            db.create_all()
            l3 = User(username="boss", role_level=3)
            l3.set_password("pw")
            l2 = User(username="manager", role_level=2)
            l2.set_password("pw")
            u1 = User(username="alice", role_level=1)
            u1.set_password("pw")
            u2 = User(username="bob", role_level=1)
            u2.set_password("pw")
            db.session.add_all([l3, l2, u1, u2])
            db.session.flush()
            self.l3_id, self.l2_id, self.u1_id, self.u2_id = l3.id, l2.id, u1.id, u2.id
            grp = Group(name="Core Team", about="Group", created_by_id=l2.id)
            db.session.add(grp)
            db.session.flush()
            self.group_id = grp.id
            db.session.add(GroupMember(group_id=grp.id, user_id=u1.id))
            db.session.commit()

    def _login(self, user_id, username, role_level):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user_id
            sess["username"] = username
            sess["role_level"] = role_level

    def _csrf(self, path="/"):
        resp = self.client.get(path)
        html = resp.get_data(as_text=True)
        match = re.search(r'name="csrf_token" value="([^"]+)"', html)
        self.assertIsNotNone(match, f"CSRF token missing on {path}")
        return match.group(1)

    def test_per_task_worker_limit_and_lowering_guard(self):
        from app.models import TaskWorker

        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        self.client.post("/add", data={"csrf_token": token, "new_task": "Shared work"})
        with self.app.app_context():
            t = Todo.query.filter_by(task="Shared work").one()
            self.assertEqual(t.max_workers, 1)
            task_id = t.id

        # Alice claims slot 1/1
        self.client.post(f"/tasks/{task_id}/work", data={"csrf_token": token})
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=task_id).count(), 1)

        # Bob is blocked because default max_workers is 1
        self._login(self.u2_id, "bob", 1)
        token_b = self._csrf("/")
        resp = self.client.post(f"/tasks/{task_id}/work", data={"csrf_token": token_b}, follow_redirects=True)
        self.assertIn("maximum of 1 worker", resp.get_data(as_text=True))

        # Alice extends limit to 2; Bob can now join
        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        self.client.post(f"/edit/{task_id}", data={"csrf_token": token, "updated_task": "Shared work", "max_workers": "2"})
        self._login(self.u2_id, "bob", 1)
        token_b = self._csrf("/")
        self.client.post(f"/tasks/{task_id}/work", data={"csrf_token": token_b})
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=task_id).count(), 2)

        # Lowering max_workers below current count (2 -> 1) is rejected
        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        resp = self.client.post(
            f"/edit/{task_id}",
            data={"csrf_token": token, "updated_task": "Shared work", "max_workers": "1"},
            follow_redirects=True,
        )
        self.assertIn("Cannot lower worker limit to 1", resp.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(db.session.get(Todo, task_id).max_workers, 2)

        # Manager can extend to unlimited ("all")
        self._login(self.l2_id, "manager", 2)
        token_m = self._csrf("/")
        self.client.post(f"/edit/{task_id}", data={"csrf_token": token_m, "updated_task": "Shared work", "max_workers": "all"})
        with self.app.app_context():
            self.assertIsNone(db.session.get(Todo, task_id).max_workers)

    def test_global_three_task_cap_and_pending_review(self):
        from app.models import TaskWorker

        with self.app.app_context():
            t1 = Todo(task="Pub 1", user_id=self.u1_id, max_workers=1)
            t2 = Todo(task="Pub 2", user_id=self.u1_id, max_workers=1)
            t3 = Todo(task="Grp 3", user_id=self.u1_id, group_id=self.group_id, is_public=False, max_workers=1)
            t4 = Todo(task="Pub 4", user_id=self.u1_id, max_workers=1)
            db.session.add_all([t1, t2, t3, t4])
            db.session.commit()
            t1_id, t2_id, t3_id, t4_id = t1.id, t2.id, t3.id, t4.id

        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        for tid in (t1_id, t2_id, t3_id):
            self.client.post(f"/tasks/{tid}/work", data={"csrf_token": token})

        # 4th task is blocked across Public + Groups combined
        resp = self.client.post(f"/tasks/{t4_id}/work", data={"csrf_token": token}, follow_redirects=True)
        self.assertIn("at most 3 tasks at once", resp.get_data(as_text=True))
        self.assertIn("3/3", resp.get_data(as_text=True))

        # Requesting completion keeps the slot occupied and prevents manual unwork
        self.client.post(f"/tasks/{t1_id}/complete-request", data={"csrf_token": token})
        resp = self.client.post(f"/tasks/{t1_id}/unwork", data={"csrf_token": token}, follow_redirects=True)
        self.assertIn("awaiting completion review", resp.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(user_id=self.u1_id).count(), 3)

        # Rejecting WITHOUT free_workers keeps alice assigned (default)
        self._login(self.l2_id, "manager", 2)
        token_m = self._csrf("/")
        self.client.post(f"/tasks/{t1_id}/complete-reject", data={"csrf_token": token_m, "review_note": "Fix typo"})
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=t1_id).count(), 1)

        # Re-request & reject WITH free_workers=1 frees alice's slot
        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        self.client.post(f"/tasks/{t1_id}/complete-request", data={"csrf_token": token})
        self._login(self.l2_id, "manager", 2)
        token_m = self._csrf("/")
        self.client.post(
            f"/tasks/{t1_id}/complete-reject",
            data={"csrf_token": token_m, "review_note": "Reassign", "free_workers": "1"},
        )
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=t1_id).count(), 0)

        # Approving completion frees ALL workers on that task
        self._login(self.u1_id, "alice", 1)
        token = self._csrf("/")
        self.client.post(f"/tasks/{t2_id}/complete-request", data={"csrf_token": token})
        self._login(self.l2_id, "manager", 2)
        token_m = self._csrf("/")
        self.client.post(f"/tasks/{t2_id}/complete-approve", data={"csrf_token": token_m})
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=t2_id).count(), 0)

    def test_force_remove_and_user_deletion_clears_worker(self):
        from app.models import TaskWorker

        with self.app.app_context():
            t = Todo(task="Task owned by alice", user_id=self.u1_id, max_workers=2)
            db.session.add(t)
            db.session.commit()
            task_id = t.id

        self._login(self.u2_id, "bob", 1)
        token_b = self._csrf("/")
        self.client.post(f"/tasks/{task_id}/work", data={"csrf_token": token_b})

        # L1 cannot force-remove another user
        self._login(self.u1_id, "alice", 1)
        token_a = self._csrf("/")
        resp = self.client.post(
            f"/tasks/{task_id}/workers/{self.u2_id}/remove",
            data={"csrf_token": token_a},
            follow_redirects=True,
        )
        self.assertIn("Unauthorized", resp.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(TaskWorker.query.filter_by(todo_id=task_id).count(), 1)

        # Manager deletes bob (owns no tasks/groups) -> TaskWorker cleared cleanly
        self._login(self.l2_id, "manager", 2)
        token_m = self._csrf("/")
        self.client.post(f"/delete_user/{self.u2_id}", data={"csrf_token": token_m})
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, self.u2_id))
            self.assertEqual(TaskWorker.query.filter_by(todo_id=task_id).count(), 0)

    def test_higher_level_can_edit_and_remove_lower_level_user_flare(self):
        with self.app.app_context():
            l2_other = User(username="manager2", role_level=2, flare_label="Ops", flare_color="amber", flare_status="approved")
            l2_other.set_password("pw")
            u1 = db.session.get(User, self.u1_id)
            u1.flare_label = "Backend"
            u1.flare_color = "indigo"
            u1.flare_status = "approved"
            db.session.add(l2_other)
            db.session.commit()
            l2_other_id = l2_other.id

        # L1 cannot edit or remove another user's flare
        self._login(self.u2_id, "bob", 1)
        token_b = self._csrf("/")
        resp = self.client.post(f"/flares/user/{self.u1_id}/remove", data={"csrf_token": token_b}, follow_redirects=True)
        self.assertIn("Unauthorized", resp.get_data(as_text=True))
        resp = self.client.post(
            f"/flares/user/{self.u1_id}/edit",
            data={"csrf_token": token_b, "flare_label": "Hacked", "flare_color": "rose"},
            follow_redirects=True,
        )
        self.assertIn("Unauthorized", resp.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(db.session.get(User, self.u1_id).flare_label, "Backend")

        # L2 cannot edit or remove another L2's flare, and buttons are hidden for L2 row
        self._login(self.l2_id, "manager", 2)
        dash_l2 = self.client.get("/").get_data(as_text=True)
        self.assertIn(f"/flares/user/{self.u1_id}/edit", dash_l2)
        self.assertIn(f"/flares/user/{self.u1_id}/remove", dash_l2)
        self.assertNotIn(f"/flares/user/{l2_other_id}/edit", dash_l2)
        self.assertNotIn(f"/flares/user/{l2_other_id}/remove", dash_l2)
        token_m = self._csrf("/")
        resp = self.client.post(
            f"/flares/user/{l2_other_id}/edit",
            data={"csrf_token": token_m, "flare_label": "Nope", "flare_color": "sky"},
            follow_redirects=True,
        )
        self.assertIn("lower level", resp.get_data(as_text=True))
        resp = self.client.post(f"/flares/user/{l2_other_id}/remove", data={"csrf_token": token_m}, follow_redirects=True)
        self.assertIn("lower level", resp.get_data(as_text=True))
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_other_id).flare_label, "Ops")

        # L2 CAN edit L1's flare (saved as approved) and remove it
        resp = self.client.post(
            f"/flares/user/{self.u1_id}/edit",
            data={"csrf_token": token_m, "flare_label": "API Lead", "flare_color": "emerald", "review_note": "Updated by mgr"},
            follow_redirects=True,
        )
        self.assertIn("Updated role flare", resp.get_data(as_text=True))
        with self.app.app_context():
            u1 = db.session.get(User, self.u1_id)
            self.assertEqual(u1.flare_label, "API Lead")
            self.assertEqual(u1.flare_color, "emerald")
            self.assertEqual(u1.flare_status, "approved")
            self.assertEqual(u1.flare_reviewed_by_id, self.l2_id)

        resp = self.client.post(f"/flares/user/{self.u1_id}/remove", data={"csrf_token": token_m}, follow_redirects=True)
        self.assertIn("Removed role flare", resp.get_data(as_text=True))
        with self.app.app_context():
            u1 = db.session.get(User, self.u1_id)
            self.assertIsNone(u1.flare_label)
            self.assertIsNone(u1.flare_color)
            self.assertEqual(u1.flare_status, "none")

        # L3 CAN edit and remove L2's flare
        self._login(self.l3_id, "boss", 3)
        token_l3 = self._csrf("/")
        self.client.post(
            f"/flares/user/{l2_other_id}/edit",
            data={"csrf_token": token_l3, "flare_label": "Platform", "flare_color": "sky"},
        )
        with self.app.app_context():
            self.assertEqual(db.session.get(User, l2_other_id).flare_label, "Platform")
        self.client.post(f"/flares/user/{l2_other_id}/remove", data={"csrf_token": token_l3})
        with self.app.app_context():
            l2_other = db.session.get(User, l2_other_id)
            self.assertIsNone(l2_other.flare_label)
            self.assertEqual(l2_other.flare_status, "none")


if __name__ == "__main__":
    unittest.main()
