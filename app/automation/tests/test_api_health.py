import os
import pytest
import requests

from config.settings import Settings
from conftest import mark_blocked


def _resolve_backend_base_url() -> str:
    """Resolve the Express backend URL for local validation or configured CI runs."""
    if Settings.API_BASE_URL:
        return Settings.API_BASE_URL
    if (
        os.getenv("GITHUB_ACTIONS", "").lower() == "true"
        or os.getenv("CI", "").lower() == "true"
    ):
        mark_blocked(
            "API_BASE_URL is not configured; backend health endpoint cannot be verified in CI."
        )
    return "http://localhost:3001"


@pytest.mark.test_id("API-001")
@pytest.mark.category("Backend API")
@pytest.mark.priority("Critical")
@pytest.mark.requires_backend
def test_api_001_backend_health_check_validation():
    """API-001: Backend Health Check Validation against Express /api/health."""
    base_url = _resolve_backend_base_url()
    health_url = f"{base_url}/api/health"

    try:
        response = requests.get(health_url, timeout=10)
        assert response.status_code == 200, (
            f"Expected HTTP 200 from {health_url}, got {response.status_code}"
        )

        try:
            payload = response.json()
        except ValueError as exc:
            raise AssertionError(
                f"Response from {health_url} is not valid JSON: {exc}"
            ) from exc

        assert isinstance(payload, dict), (
            f"Expected JSON object from {health_url}, got {type(payload).__name__}"
        )
        assert payload.get("status") == "ok", (
            f"Expected health status 'ok', got {payload.get('status')!r}"
        )
        assert payload.get("node") == "BIO-01", (
            f"Expected health node 'BIO-01', got {payload.get('node')!r}"
        )
    except Exception as exc:
        print(f"\n[FAIL] API-001 - Backend Health Check Validation ({health_url}): {exc}")
        raise

    print(
        f"\n[PASS] API-001 - Backend Health Check Validation "
        f"({health_url} -> HTTP {response.status_code}, JSON={payload})"
    )
