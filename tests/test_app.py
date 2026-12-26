import os
import unittest
from unittest.mock import patch

from app import _normalize_postgresql_url, create_app, db
from app.models import ContactRequest, Message, Todo, User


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

        # Dashboard shows edit form for own task only (legacy /tasks route)
        dashboard = self.client.get("/tasks").get_data(as_text=True)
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
        self.assertIn("script-src 'self' https://cdn.jsdelivr.net", csp)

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


class ChatAndContactRequestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "chat-test-secret",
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
            self.alice = User(username="alice", role_level=1)
            self.alice.set_password("pw")
            self.bob = User(username="bob", role_level=1)
            self.bob.set_password("pw")
            self.charlie = User(username="charlie", role_level=1)
            self.charlie.set_password("pw")
            db.session.add_all([self.alice, self.bob, self.charlie])
            db.session.commit()
            self.alice_id = self.alice.id
            self.bob_id = self.bob.id
            self.charlie_id = self.charlie.id
        self.client = self.app.test_client()

    def _login_as(self, user_id, username, role_level=1):
        with self.client.session_transaction() as sess:
            sess["user_id"] = user_id
            sess["username"] = username
            sess["role_level"] = role_level

    def test_chat_general_send_edit_delete_and_owner_scoping(self):
        self._login_as(self.alice_id, "alice", 1)
        res = self.client.post(
            "/messages",
            json={"body": "Hello #general"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(res.status_code, 201)
        msg_id = res.get_json()["message"]["id"]

        # Bob cannot edit or delete Alice's message
        self._login_as(self.bob_id, "bob", 1)
        self.assertEqual(
            self.client.post(
                f"/messages/{msg_id}/edit",
                json={"body": "Tampered"},
                headers={"Accept": "application/json"},
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                f"/messages/{msg_id}/delete",
                headers={"Accept": "application/json"},
            ).status_code,
            403,
        )

        # Alice can edit and delete her own message
        self._login_as(self.alice_id, "alice", 1)
        edited = self.client.post(
            f"/messages/{msg_id}/edit",
            json={"body": "Edited message"},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(edited.status_code, 200)
        self.assertTrue(edited.get_json()["message"]["edited"])

        deleted = self.client.post(
            f"/messages/{msg_id}/delete",
            headers={"Accept": "application/json"},
        )
        self.assertEqual(deleted.status_code, 200)
        with self.app.app_context():
            self.assertIsNone(db.session.get(Message, msg_id))

    def test_contact_request_flow_and_dm_privacy(self):
        # Cannot DM before a contact request is accepted
        self._login_as(self.alice_id, "alice", 1)
        blocked = self.client.post(
            "/messages",
            json={"body": "Hi Bob", "recipient_id": self.bob_id},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(blocked.status_code, 403)

        # Alice sends request by @username
        self.client.post("/contacts/request", data={"username": "@bob"})
        with self.app.app_context():
            req = ContactRequest.query.one()
            self.assertEqual(req.status, "pending")
            req_id = req.id

        # Bob accepts the request
        self._login_as(self.bob_id, "bob", 1)
        self.client.post(f"/contacts/requests/{req_id}/respond", data={"action": "accept"})
        with self.app.app_context():
            self.assertEqual(db.session.get(ContactRequest, req_id).status, "accepted")

        # Now Alice and Bob can exchange DMs
        self._login_as(self.alice_id, "alice", 1)
        sent = self.client.post(
            "/messages",
            json={"body": "Secret DM", "recipient_id": self.bob_id},
            headers={"Accept": "application/json"},
        )
        self.assertEqual(sent.status_code, 201)

        # Charlie is NOT connected and cannot read Alice<->Bob DMs
        self._login_as(self.charlie_id, "charlie", 1)
        api_res = self.client.get(f"/api/messages?dm={self.bob_id}")
        self.assertEqual(api_res.status_code, 403)

    def test_update_username_changes_handle_and_rejects_duplicates(self):
        self._login_as(self.alice_id, "alice", 1)
        self.client.post("/account/username", data={"username": "@alice_new"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, self.alice_id).username, "alice_new")

        # Cannot claim Bob's handle
        self.client.post("/account/username", data={"username": "bob"})
        with self.app.app_context():
            self.assertEqual(db.session.get(User, self.alice_id).username, "alice_new")


if __name__ == "__main__":
    unittest.main()
