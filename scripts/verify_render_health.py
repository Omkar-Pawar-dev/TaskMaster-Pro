import json
import os
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

REQUEST_TIMEOUT_SECONDS = 10
RETRY_INTERVAL_SECONDS = 10
MAX_WAIT_SECONDS = 300


class HealthCheckError(RuntimeError):
    pass


def _check_once(url, expected_build_id, open_url):
    request = Request(url, headers={"Accept": "application/json"})
    try:
        response = open_url(request, timeout=REQUEST_TIMEOUT_SECONDS)
    except HTTPError as error:
        if 500 <= error.code < 600:
            return False, f"health endpoint returned HTTP {error.code}"
        raise HealthCheckError(
            f"Render responded with HTTP {error.code}; verify the service URL and deployed branch."
        ) from error
    except (URLError, TimeoutError, OSError) as error:
        return False, f"service is not reachable yet ({type(error).__name__})"

    status_code = getattr(response, "status", 200)
    if status_code >= 500:
        return False, f"health endpoint returned HTTP {status_code}"
    if status_code != 200:
        raise HealthCheckError(
            f"Render responded with HTTP {status_code}; verify the service URL and /healthz route."
        )

    try:
        payload = json.loads(response.read())
    except (ValueError, TypeError) as error:
        raise HealthCheckError(
            "Render is online, but /healthz did not return the expected JSON response."
        ) from error

    if not isinstance(payload, dict):
        raise HealthCheckError(
            "Render is online, but /healthz did not return the expected JSON object."
        )

    if payload.get("status") != "ok":
        return False, "application or database health check is not ready"

    actual_build_id = payload.get("build_id")
    if actual_build_id != expected_build_id:
        actual = actual_build_id or "missing"
        return (
            False,
            f"Render is still serving previous build ({actual}); waiting for {expected_build_id}",
        )

    return True, "expected build is healthy"


def verify_health(url, expected_build_id, open_url=urlopen, sleep=time.sleep, clock=time.monotonic):
    deadline = clock() + MAX_WAIT_SECONDS
    last_status = "health check has not run"

    while True:
        healthy, last_status = _check_once(url, expected_build_id, open_url)
        if healthy:
            return last_status

        remaining = deadline - clock()
        if remaining <= 0:
            break
        print(f"[health] {last_status} ({int(remaining)}s left)...", flush=True)
        sleep(min(RETRY_INTERVAL_SECONDS, remaining))

    raise HealthCheckError(
        f"Render did not serve the expected healthy build within {MAX_WAIT_SECONDS} seconds; "
        f"last result: {last_status}."
    )


def main():
    service_url = os.environ.get("RENDER_SERVICE_URL", "").rstrip("/")
    expected_build_id = os.environ.get("EXPECTED_BUILD_ID", "")
    if not service_url or not expected_build_id:
        raise HealthCheckError("RENDER_SERVICE_URL and EXPECTED_BUILD_ID are required.")

    message = verify_health(f"{service_url}/healthz", expected_build_id)
    print(f"Render deployment verified: {message}.")


if __name__ == "__main__":
    try:
        main()
    except HealthCheckError as error:
        print(f"::error::{error}", file=sys.stderr)
        raise SystemExit(1) from error
