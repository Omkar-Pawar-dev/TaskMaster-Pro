import os
import unittest
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener


GOOGLE_OAUTH_LIVE_URL = os.environ.get("GOOGLE_OAUTH_LIVE_URL", "").strip().rstrip("/")


class _NoRedirectHandler(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class GoogleOAuthLiveSmokeTests(unittest.TestCase):
    @unittest.skipUnless(
        GOOGLE_OAUTH_LIVE_URL,
        "Set GOOGLE_OAUTH_LIVE_URL to the deployed app URL to run the live smoke test.",
    )
    def test_live_app_starts_google_authorization_with_state_and_pkce(self):
        app_url = urlparse(GOOGLE_OAUTH_LIVE_URL)
        self.assertEqual(app_url.scheme, "https")
        self.assertTrue(app_url.netloc)
        self.assertFalse(app_url.path)

        opener = build_opener(_NoRedirectHandler)
        request = Request(
            f"{GOOGLE_OAUTH_LIVE_URL}/login/google",
            headers={"User-Agent": "TaskMaster-Pro-OAuth-Smoke/1.0"},
        )
        try:
            response = opener.open(request, timeout=120)
        except HTTPError as error:
            response = error

        with response:
            self.assertEqual(response.code, 302)
            authorization_url = response.headers.get("Location", "")

        authorization = urlparse(authorization_url)
        self.assertEqual(authorization.scheme, "https")
        self.assertEqual(authorization.hostname, "accounts.google.com")
        params = parse_qs(authorization.query)
        self.assertEqual(params.get("response_type"), ["code"])
        self.assertEqual(params.get("code_challenge_method"), ["S256"])
        self.assertTrue(params.get("client_id", [""])[0])
        self.assertTrue(params.get("state", [""])[0])
        self.assertTrue(params.get("code_challenge", [""])[0])
        self.assertIn("openid", params.get("scope", [""])[0].split())

        callback = urlparse(params.get("redirect_uri", [""])[0])
        self.assertEqual(callback.scheme, app_url.scheme)
        self.assertEqual(callback.netloc, app_url.netloc)
        self.assertEqual(callback.path, "/auth/google/callback")


if __name__ == "__main__":
    unittest.main()
