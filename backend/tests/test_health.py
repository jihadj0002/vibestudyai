import logging

import pytest
from django.urls import reverse

from core.logging import JsonFormatter, RequestIDFilter, request_id_var


@pytest.mark.django_db
def test_health_endpoint_all_green(client):
    response = client.get(reverse("health"))
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["env"] == "local"
    for name in ("database", "cache", "broker", "storage", "vector"):
        assert data["checks"][name]["status"] == "ok", (name, data["checks"][name])


@pytest.mark.django_db
def test_health_endpoint_returns_request_id(client):
    response = client.get(reverse("health"), HTTP_X_REQUEST_ID="test-req-123")
    assert response["X-Request-ID"] == "test-req-123"


@pytest.mark.django_db
def test_health_endpoint_generates_request_id(client):
    response = client.get(reverse("health"))
    assert len(response["X-Request-ID"]) == 32


@pytest.mark.django_db
def test_health_reports_error_when_check_fails(client, monkeypatch):
    from core import views

    def boom():
        raise RuntimeError("simulated failure")

    monkeypatch.setitem(views.CHECKS, "cache", boom)
    response = client.get(reverse("health"))
    assert response.status_code == 503
    data = response.json()
    assert data["status"] == "error"
    assert data["checks"]["cache"]["status"] == "error"
    assert "simulated failure" in data["checks"]["cache"]["detail"]
    assert data["checks"]["database"]["status"] == "ok"


def test_json_formatter_includes_request_id():
    token = request_id_var.set("abc123")
    try:
        formatter = JsonFormatter()
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname=__file__,
            lineno=1,
            msg="hello %s",
            args=("world",),
            exc_info=None,
        )
        RequestIDFilter().filter(record)
        payload = formatter.format(record)
    finally:
        request_id_var.reset(token)
    import json

    parsed = json.loads(payload)
    assert parsed["message"] == "hello world"
    assert parsed["request_id"] == "abc123"
    assert parsed["level"] == "INFO"
    assert "ts" in parsed


def test_json_formatter_without_request_id_uses_default():
    formatter = JsonFormatter()
    record = logging.LogRecord(
        name="test",
        level=logging.WARNING,
        pathname=__file__,
        lineno=1,
        msg="no context",
        args=(),
        exc_info=None,
    )
    RequestIDFilter().filter(record)
    import json

    parsed = json.loads(formatter.format(record))
    assert parsed["request_id"] == "-"
