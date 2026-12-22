import pytest
from starlette.requests import Request

from app.config import Settings, validate_runtime_settings
from app.middleware.client_ip import client_ip
from app.security import PasswordPolicyError, validate_password


def test_password_policy_requires_letter_and_digit():
    with pytest.raises(PasswordPolicyError):
        validate_password("short")
    with pytest.raises(PasswordPolicyError):
        validate_password("abcdefghij")
    assert validate_password("MiraDemo123!") == "MiraDemo123!"


def test_production_rejects_insecure_secret_and_demo_seed():
    cfg = Settings(
        environment="production",
        secret_key="change-me-in-production",
        chat_encryption_key="a" * 32,
        seed_demo_data=False,
        cors_origins="https://mira.example",
    )
    with pytest.raises(RuntimeError):
        validate_runtime_settings(cfg)

    cfg_ok_secret = Settings(
        environment="production",
        secret_key="production-secret-key-value-32chars",
        chat_encryption_key="b" * 32,
        seed_demo_data=True,
        cors_origins="https://mira.example",
    )
    with pytest.raises(RuntimeError):
        validate_runtime_settings(cfg_ok_secret)


def test_production_accepts_strong_settings():
    cfg = Settings(
        environment="production",
        secret_key="production-secret-key-value-32chars",
        chat_encryption_key="c" * 32,
        seed_demo_data=False,
        cors_origins="https://mira.example",
    )
    validate_runtime_settings(cfg)


def _request_with_headers(headers: dict[str, str], client_host: str = "10.0.0.8") -> Request:
    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/api/v1/auth/login",
        "raw_path": b"/api/v1/auth/login",
        "query_string": b"",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": (client_host, 1234),
        "server": ("test", 80),
    }
    return Request(scope)


def test_rate_limit_ignores_spoofed_forwarded_for_by_default(monkeypatch: pytest.MonkeyPatch):
    from app.middleware import client_ip as client_ip_mod

    monkeypatch.setattr(client_ip_mod.settings, "trust_proxy_headers", False)
    request = _request_with_headers({"x-forwarded-for": "1.2.3.4"})
    assert client_ip(request) == "10.0.0.8"


def test_rate_limit_uses_last_forwarded_hop_when_trusted(monkeypatch: pytest.MonkeyPatch):
    from app.middleware import client_ip as client_ip_mod

    monkeypatch.setattr(client_ip_mod.settings, "trust_proxy_headers", True)
    request = _request_with_headers({"x-forwarded-for": "1.2.3.4, 10.0.0.9"})
    assert client_ip(request) == "10.0.0.9"
