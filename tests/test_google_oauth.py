import base64
import hashlib
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from authlib.integrations.base_client.errors import OAuthError
from flask import redirect, request, session

from app import create_app, db
from app.models import User


class MockGoogleProvider:
    """Local provider double that validates state and PKCE without network access."""

    def __init__(self):
        self.userinfo = {
            "sub": "google-subject-1",
            "email": "member@example.test",
            "email_verified": True,
        }
        self.state = None
        self.code_verifier = None
        self.redirect_params = None

    def authorize_redirect(self, redirect_uri, *, state, code_verifier):
        self.state = state
        self.code_verifier = code_verifier
        challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        self.redirect_params = {
            "state": self.state,
            "code_challenge": challenge,
            "code_challenge_method": "S256",
            "redirect_uri": redirect_uri,
        }
        session["_mock_google_state"] = self.state
        session["_mock_google_code_verifier"] = code_verifier
        return redirect(
            "https://accounts.google.test/authorize?"
            f"state={self.state}&code_challenge={challenge}"
            "&code_challenge_method=S256"
        )

    def authorize_access_token(self):
        if (
            request.args.get("state") != session.get("_mock_google_state")
            or request.args.get("code") != "mock-code"
            or session.get("_mock_google_code_verifier") != self.code_verifier
        ):
            raise OAuthError(error="invalid_request")
        return {"userinfo": dict(self.userinfo)}


class GoogleOAuthTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(
            {
                "TESTING": True,
                "SECRET_KEY": "test-google-oauth-session-key",
                "SQLALCHEMY_DATABASE_URI": "sqlite://",
                "SESSION_COOKIE_SECURE": False,
                "CSRF_ENABLED": True,
                "BUILD_ID": "test-build",
                "GOOGLE_CLIENT_ID": "mock-client-id",
                "GOOGLE_CLIENT_SECRET": "mock-client-secret",
            }
        )
        cls.authlib_provider = cls.app.extensions["google_oauth"]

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
        self.provider = MockGoogleProvider()
        self.authlib_provider = self.__class__.authlib_provider
        self.app.extensions["google_oauth"] = self.provider
        self.app.config["GOOGLE_OAUTH_ENABLED"] = True
        self.app.config["GOOGLE_OAUTH_PARTIAL_CONFIG"] = False

    def _create_user(self, username, role_level=1, *, google_sub=None, email=None):
        with self.app.app_context():
            user = User(
                username=username,
                role_level=role_level,
                google_sub=google_sub,
                email=email,
            )
            user.set_password("account-password")
            db.session.add(user)
            db.session.commit()
            return user.id

    def _start_google(self, *, link_user_id=None, role_level=1):
        if link_user_id is None:
            response = self.client.get("/login/google")
        else:
            with self.client.session_transaction() as current_session:
                current_session["user_id"] = link_user_id
                current_session["role_level"] = role_level
                current_session["username"] = "account-owner"
            self.client.get("/")
            with self.client.session_transaction() as current_session:
                csrf_token = current_session["_csrf_token"]
            response = self.client.post(
                "/account/google/link", data={"csrf_token": csrf_token}
            )
        self.assertEqual(response.status_code, 302)
        return parse_qs(urlparse(response.headers["Location"]).query)

    def _finish_google(self, state=None):
        return self.client.get(
            "/auth/google/callback",
            query_string={
                "state": state if state is not None else self.provider.state,
                "code": "mock-code",
            },
            follow_redirects=False,
        )

    def _csrf_token(self, path):
        self.client.get(path)
        with self.client.session_transaction() as current_session:
            return current_session["_csrf_token"]

    def test_new_verified_google_identity_requires_chosen_username_and_creates_l1(self):
        existing_id = self._create_user(
            "password-owner", email="member@example.test"
        )
        params = self._start_google()
        self.assertEqual(params["code_challenge_method"], ["S256"])
        verifier = self.provider.code_verifier
        expected_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(verifier.encode("ascii")).digest()
        ).rstrip(b"=").decode("ascii")
        self.assertEqual(params["code_challenge"], [expected_challenge])

        callback = self._finish_google()
        self.assertEqual(callback.status_code, 302)
        self.assertTrue(
            callback.headers["Location"].startswith(
                "/oauth/google/choose-username?flow="
            )
        )
        username_page = self.client.get(callback.headers["Location"])
        self.assertEqual(username_page.status_code, 200)
        self.assertIn("Choose a username", username_page.get_data(as_text=True))
        flow = parse_qs(urlparse(callback.headers["Location"]).query)["flow"][0]

        csrf_token = self._csrf_token("/oauth/google/choose-username")
        created = self.client.post(
            "/oauth/google/choose-username",
            data={
                "csrf_token": csrf_token,
                "flow": flow,
                "username": "  chosen-name  ",
            },
            follow_redirects=False,
        )
        self.assertEqual(created.status_code, 302)
        with self.client.session_transaction() as current_session:
            self.assertEqual(current_session["username"], "chosen-name")
            self.assertEqual(current_session["role_level"], 1)
        with self.app.app_context():
            user = User.query.filter_by(username="chosen-name").one()
            password_owner = db.session.get(User, existing_id)
            self.assertEqual(user.role_level, 1)
            self.assertEqual(user.google_sub, "google-subject-1")
            self.assertEqual(user.email, "member@example.test")
            self.assertIsNotNone(user.password_hash)
            self.assertIsNone(password_owner.google_sub)

    def test_linked_identity_can_sign_in_existing_account(self):
        user_id = self._create_user(
            "linked-member", google_sub="google-subject-1"
        )
        self._start_google()
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as current_session:
            self.assertEqual(current_session["user_id"], user_id)
            self.assertEqual(current_session["username"], "linked-member")
            self.assertEqual(current_session["role_level"], 1)

    def test_linked_manager_can_sign_in_with_google(self):
        user_id = self._create_user(
            "linked-manager", role_level=2, google_sub="google-subject-1"
        )
        self._start_google()
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as current_session:
            self.assertEqual(current_session["user_id"], user_id)
            self.assertEqual(current_session["username"], "linked-manager")
            self.assertEqual(current_session["role_level"], 2)

    def test_authenticated_user_can_link_google_with_csrf(self):
        user_id = self._create_user("password-member")
        self._start_google(link_user_id=user_id)
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            user = db.session.get(User, user_id)
            self.assertEqual(user.google_sub, "google-subject-1")
            self.assertEqual(user.email, "member@example.test")

    def test_manager_can_link_google(self):
        user_id = self._create_user("manager-member", role_level=2)
        self._start_google(link_user_id=user_id, role_level=2)
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            manager = db.session.get(User, user_id)
            self.assertEqual(manager.google_sub, "google-subject-1")
            self.assertEqual(manager.email, "member@example.test")

    def test_google_subject_already_linked_to_another_user_cannot_be_reused(self):
        self._create_user("first-member", google_sub="google-subject-1")
        second_id = self._create_user("second-member")
        self._start_google(link_user_id=second_id)
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            second = db.session.get(User, second_id)
            self.assertIsNone(second.google_sub)
            self.assertEqual(
                User.query.filter_by(google_sub="google-subject-1").count(), 1
            )

    def test_link_callback_is_bound_to_the_initiating_account(self):
        first_id = self._create_user("first-member")
        second_id = self._create_user("second-member")
        self._start_google(link_user_id=first_id)
        with self.client.session_transaction() as current_session:
            current_session["user_id"] = second_id
            current_session["username"] = "second-member"

        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.app.app_context():
            self.assertIsNone(db.session.get(User, first_id).google_sub)
            self.assertIsNone(db.session.get(User, second_id).google_sub)

    def test_unverified_email_is_rejected_without_creating_or_signing_in(self):
        self.provider.userinfo["email_verified"] = False
        self._start_google()
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.headers["Location"].endswith("/login"))
        with self.client.session_transaction() as current_session:
            self.assertNotIn("user_id", current_session)
            self.assertNotIn("_google_pending_identities", current_session)
        with self.app.app_context():
            self.assertEqual(User.query.count(), 0)

    def test_callback_requires_matching_state_and_pkce_verifier(self):
        self._start_google()
        wrong_state = self._finish_google(state="different-state")
        self.assertEqual(wrong_state.status_code, 302)
        self.assertTrue(wrong_state.headers["Location"].endswith("/login"))

        self._start_google()
        self.provider.code_verifier = "not-the-original-verifier"
        wrong_verifier = self._finish_google()
        self.assertEqual(wrong_verifier.status_code, 302)
        self.assertTrue(wrong_verifier.headers["Location"].endswith("/login"))

    def test_real_authlib_client_applies_state_and_pkce_without_network(self):
        self.app.extensions["google_oauth"] = self.authlib_provider
        metadata = {
            "authorization_endpoint": "https://accounts.google.test/authorize",
            "token_endpoint": "https://accounts.google.test/token",
        }
        with (
            patch.object(
                self.authlib_provider, "load_server_metadata", return_value=metadata
            ),
            patch.object(
                self.authlib_provider,
                "fetch_access_token",
                return_value={
                    "userinfo": {
                        "sub": "real-authlib-subject",
                        "email": "authlib@example.test",
                        "email_verified": True,
                    }
                },
            ) as fetch_token,
        ):
            authorization = self.client.get("/login/google")
            self.assertEqual(authorization.status_code, 302)
            params = parse_qs(urlparse(authorization.headers["Location"]).query)
            self.assertEqual(params["code_challenge_method"], ["S256"])
            state = params["state"][0]
            verifier = None
            with self.client.session_transaction() as current_session:
                state_data = current_session[f"_state_google_{state}"]["data"]
                verifier = state_data["code_verifier"]
            expected_challenge = base64.urlsafe_b64encode(
                hashlib.sha256(verifier.encode("ascii")).digest()
            ).rstrip(b"=").decode("ascii")
            self.assertEqual(params["code_challenge"], [expected_challenge])

            callback = self.client.get(
                "/auth/google/callback",
                query_string={"state": state, "code": "mock-code"},
            )
            self.assertEqual(callback.status_code, 302)
            self.assertTrue(
                callback.headers["Location"].startswith(
                    "/oauth/google/choose-username?flow="
                )
            )
            fetch_token.assert_called_once()
            self.assertEqual(
                fetch_token.call_args.kwargs["code_verifier"], verifier
            )

    def test_real_authlib_rejects_a_state_not_saved_for_authorization(self):
        self.app.extensions["google_oauth"] = self.authlib_provider
        metadata = {
            "authorization_endpoint": "https://accounts.google.test/authorize",
            "token_endpoint": "https://accounts.google.test/token",
        }
        with (
            patch.object(
                self.authlib_provider, "load_server_metadata", return_value=metadata
            ),
            patch.object(
                self.authlib_provider, "fetch_access_token", return_value={}
            ) as fetch_token,
        ):
            authorization = self.client.get("/login/google")
            self.assertEqual(authorization.status_code, 302)
            with self.client.session_transaction() as current_session:
                flows = current_session["_google_oauth_flows"]
                flows["unmatched-state"] = {"action": "login"}
                current_session["_google_oauth_flows"] = flows

            response = self.client.get(
                "/auth/google/callback",
                query_string={"state": "unmatched-state", "code": "mock-code"},
            )
            self.assertEqual(response.status_code, 302)
            self.assertTrue(response.headers["Location"].endswith("/login"))
            fetch_token.assert_not_called()

    def test_l3_accounts_cannot_link_or_sign_in_with_google(self):
        admin_id = self._create_user("admin", role_level=3)
        params = self._start_google(link_user_id=admin_id, role_level=3)
        self.assertEqual(params, {})
        self.assertIsNone(self.provider.redirect_params)

        with self.app.app_context():
            admin = db.session.get(User, admin_id)
            admin.google_sub = "google-subject-1"
            db.session.commit()
        self.client.get("/logout")
        self._start_google()
        response = self._finish_google()
        self.assertEqual(response.status_code, 302)
        with self.client.session_transaction() as current_session:
            self.assertNotIn("user_id", current_session)

    def test_google_link_post_requires_csrf_and_refuses_replacement(self):
        user_id = self._create_user("linked-member", google_sub="original-sub")
        with self.client.session_transaction() as current_session:
            current_session["user_id"] = user_id
            current_session["role_level"] = 1
            current_session["username"] = "linked-member"
        self.assertEqual(
            self.client.post("/account/google/link").status_code, 400
        )
        csrf_token = self._csrf_token("/")
        response = self.client.post(
            "/account/google/link", data={"csrf_token": csrf_token}
        )
        self.assertEqual(response.status_code, 302)
        self.assertIsNone(self.provider.redirect_params)
        with self.app.app_context():
            self.assertEqual(
                db.session.get(User, user_id).google_sub, "original-sub"
            )

    def test_partial_google_configuration_is_reported_without_button(self):
        self.app.config["GOOGLE_OAUTH_ENABLED"] = False
        self.app.config["GOOGLE_OAUTH_PARTIAL_CONFIG"] = True
        response = self.client.get("/login")
        html = response.get_data(as_text=True)
        self.assertIn("server configuration is incomplete", html)
        self.assertNotIn('href="/login/google"', html)


if __name__ == "__main__":
    unittest.main()
