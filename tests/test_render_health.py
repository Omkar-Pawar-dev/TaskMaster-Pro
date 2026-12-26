import json
import unittest
from urllib.error import HTTPError, URLError
from unittest.mock import Mock

from scripts.verify_render_health import HealthCheckError, MAX_WAIT_SECONDS, verify_health


class RenderHealthTests(unittest.TestCase):
    def test_retries_when_live_service_is_still_serving_previous_build(self):
        old_response = Mock(status=200)
        old_response.read.return_value = json.dumps(
            {"status": "ok", "build_id": "old-build"}
        ).encode()
        new_response = Mock(status=200)
        new_response.read.return_value = json.dumps(
            {"status": "ok", "build_id": "expected-build"}
        ).encode()
        open_url = Mock(side_effect=[old_response, new_response])
        sleep = Mock()

        result = verify_health(
            "https://service.example/healthz",
            "expected-build",
            open_url=open_url,
            sleep=sleep,
            clock=Mock(side_effect=[0, 1, 2]),
        )

        self.assertEqual(result, "expected build is healthy")
        self.assertEqual(open_url.call_count, 2)
        sleep.assert_called_once_with(10)

    def test_retries_transient_startup_failure_until_expected_build_is_healthy(self):
        response = Mock(status=200)
        response.read.return_value = json.dumps(
            {"status": "ok", "build_id": "expected-build"}
        ).encode()
        open_url = Mock(
            side_effect=[
                HTTPError("https://service.example/healthz", 503, "Starting", {}, None),
                response,
            ]
        )
        sleep = Mock()

        result = verify_health(
            "https://service.example/healthz",
            "expected-build",
            open_url=open_url,
            sleep=sleep,
            clock=Mock(side_effect=[0, 1, 2]),
        )

        self.assertEqual(result, "expected build is healthy")
        self.assertEqual(open_url.call_count, 2)
        sleep.assert_called_once_with(10)

    def test_fails_immediately_when_health_endpoint_is_missing(self):
        open_url = Mock(
            side_effect=HTTPError("https://service.example/healthz", 404, "Not Found", {}, None)
        )

        with self.assertRaisesRegex(HealthCheckError, "HTTP 404"):
            verify_health(
                "https://service.example/healthz",
                "expected-build",
                open_url=open_url,
                sleep=Mock(),
                clock=Mock(return_value=0),
            )

        open_url.assert_called_once()

    def test_stops_retrying_after_the_maximum_wait(self):
        open_url = Mock(side_effect=URLError("service unavailable"))
        sleep = Mock()

        with self.assertRaisesRegex(HealthCheckError, f"within {MAX_WAIT_SECONDS} seconds"):
            verify_health(
                "https://service.example/healthz",
                "expected-build",
                open_url=open_url,
                sleep=sleep,
                clock=Mock(side_effect=[0, MAX_WAIT_SECONDS + 1]),
            )

        open_url.assert_called_once()
        sleep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
