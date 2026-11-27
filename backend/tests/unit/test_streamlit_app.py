"""
Unit and integration tests for Streamlit interface helpers (backend/app_streamlit.py).
Tests client communication with FastAPI backend endpoints.
"""

from unittest.mock import patch, MagicMock
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app_streamlit import (
    call_analyze_api,
    check_backend_health,
    fetch_supported_languages,
    fetch_samples,
    fetch_history,
    render_local_mode_banner,
    render_analysis_results,
)

client = TestClient(app, raise_server_exceptions=False)


def test_call_analyze_api_empty_code():
    success, data, err = call_analyze_api("python", "")
    assert success is False
    assert data is None
    assert "Please provide source code" in err


def test_call_analyze_api_syntax_error():
    """Verify live API call for a Python syntax error."""
    with patch("backend.app_streamlit.requests.post") as mock_post:
        # Forward directly to FastAPI test client
        def mock_post_impl(url, json=None, timeout=None):
            resp = client.post("/api/v1/analyze", json=json)
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_post.side_effect = mock_post_impl

        success, result, err = call_analyze_api(
            language="python",
            source_code="def broken_func(: pass"
        )

        assert success is True
        assert err is None
        assert result is not None
        assert result["error_type"] == "Syntax"
        assert result["severity"] == "HIGH"
        assert result["location"]["line"] == 1


def test_call_analyze_api_logical_discount_error():
    """Verify live API call for PY_LOGIC_DISCOUNT_ADDITION."""
    with patch("backend.app_streamlit.requests.post") as mock_post:
        def mock_post_impl(url, json=None, timeout=None):
            resp = client.post("/api/v1/analyze", json=json)
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_post.side_effect = mock_post_impl

        success, result, err = call_analyze_api(
            language="python",
            source_code="def calculate_price(price, discount):\n    return price + (price * discount / 100)\n"
        )

        assert success is True
        assert err is None
        assert result is not None
        assert result["error_type"] == "Logic"
        assert result["severity"] == "MEDIUM"
        assert "discount" in result["summary"].lower()
        assert result["corrected_code"] is not None
        assert "-" in result["corrected_code"]
        assert result["correction_diff"] is not None


def test_call_analyze_api_valid_code():
    """Verify live API call for valid code with no issues."""
    with patch("backend.app_streamlit.requests.post") as mock_post:
        def mock_post_impl(url, json=None, timeout=None):
            resp = client.post("/api/v1/analyze", json=json)
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_post.side_effect = mock_post_impl

        success, result, err = call_analyze_api(
            language="python",
            source_code="def calculate_price(price, discount):\n    return price - (price * discount / 100)\n"
        )

        assert success is True
        assert err is None
        assert result is not None
        assert result["error_type"] == "No supported static issues detected"


def test_call_analyze_api_connection_error_handling():
    """Verify connection failure masks internal errors and returns clean guidance."""
    import requests
    with patch("backend.app_streamlit.requests.post") as mock_post:
        mock_post.side_effect = requests.exceptions.ConnectionError("Connection refused")

        success, result, err = call_analyze_api(
            language="python",
            source_code="print('hello')"
        )

        assert success is False
        assert result is None
        assert "Unable to reach the backend" in err
        assert "Traceback" not in err


def test_check_backend_health():
    with patch("backend.app_streamlit.requests.get") as mock_get:
        def mock_get_impl(url, timeout=None):
            resp = client.get("/api/v1/health")
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_get.side_effect = mock_get_impl
        ok, data = check_backend_health()
        assert ok is True
        assert data.get("status") == "ok"


def test_fetch_supported_languages():
    with patch("backend.app_streamlit.requests.get") as mock_get:
        def mock_get_impl(url, timeout=None):
            resp = client.get("/api/v1/languages")
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_get.side_effect = mock_get_impl
        langs = fetch_supported_languages()
        assert "python" in langs


def test_fetch_samples():
    with patch("backend.app_streamlit.requests.get") as mock_get:
        def mock_get_impl(url, timeout=None):
            resp = client.get("/api/v1/samples")
            m = MagicMock()
            m.status_code = resp.status_code
            m.json = resp.json
            return m

        mock_get.side_effect = mock_get_impl
        samples = fetch_samples()
        assert isinstance(samples, list)
