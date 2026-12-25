"""Apply the local Core issuer only when the operator has not set one."""

import pytest

from masir_api.core_auth import issuer


def test_core_development_issuer_and_explicit_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CORE_ISSUER", raising=False)
    assert issuer() == "http://localhost:8080"
    monkeypatch.setenv("CORE_ISSUER", "https://auth.example.test/platform/")
    assert issuer() == "https://auth.example.test/platform"
