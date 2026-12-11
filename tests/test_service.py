"""Cycle 3: Tests for PaymentService, monkeypatching, and external isolation.

Lead Test Engineer: Student C
Lead Implementation Engineer: Student A

Workflow (TDD Ping-Pong):
1. Student C writes failing tests (RED) using PyTest's built-in `monkeypatch` fixture.
2. Git commit: `test(cycle3): add mocked notification and integration payment tests`
3. Student A pulls changes and writes code in `src/campuspay/service.py` to make them pass (GREEN).
4. Git commit: `feat(cycle3): implement PaymentService with resilient error handling`
"""

import pytest
import requests
from campuspay.exceptions import (
    AccountNotFoundError,
    InsufficientFundsError,
    MissingApiKeyError,
    NotificationFailedError,
)
from campuspay.service import PaymentService


# A dummy HTTP response class to simulate requests.post responses in unit tests
class DummyResponse:
    def __init__(self, status_code: int = 200, json_data: dict = None):
        self.status_code = status_code
        self._json_data = json_data or {"status": "ok"}

    def json(self):
        return self._json_data


# ==============================================================================
# Task 3.1: Environment Variable Mocking with monkeypatch.setenv (Student C)
# ==============================================================================

def test_notification_missing_api_key_raises(monkeypatch, empty_repo):
    """Verify that MissingApiKeyError is raised when CAMPUSPAY_API_KEY is not set."""
    monkeypatch.delenv("CAMPUSPAY_API_KEY", raising=False)
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


def test_notification_empty_api_key_raises(monkeypatch, empty_repo):
    """An empty CAMPUSPAY_API_KEY must be treated as missing."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "")
    service = PaymentService(empty_repo)

    with pytest.raises(MissingApiKeyError):
        service.send_payment_notification("alice.epita", 1000, "Coffee")


# ==============================================================================
# Task 3.2: HTTP Network Mocking with monkeypatch.setattr (Student C)
# ==============================================================================

def test_notification_success_mocked(monkeypatch, empty_repo):
    """Verify successful notification delivery when requests.post returns HTTP 200.

    CRITICAL RULE: This test MUST NEVER reach out to the real Internet!
    """
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_secret_key_123")
    captured = {}

    def fake_post(url, headers, json, timeout):
        captured["url"] = url
        captured["timeout"] = timeout
        assert "Bearer test_secret_key_123" in headers.get("Authorization", "")
        assert json["student_id"] == "alice.epita"
        assert json["amount_cents"] == 1500
        assert json["message"] == "Cafeteria lunch"
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(empty_repo)

    result = service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")

    assert result is True
    assert captured["url"] == PaymentService.DEFAULT_NOTIFICATION_URL
    assert captured["timeout"] == 5.0


def test_notification_network_failure_handled(monkeypatch, empty_repo):
    """Verify that network outages (ConnectionError) raise NotificationFailedError cleanly."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_failing_post(url, headers, json, timeout):
        raise requests.exceptions.ConnectionError("DNS failure: host unreachable")

    monkeypatch.setattr(requests, "post", fake_failing_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError, match="unreachable"):
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")


def test_notification_timeout_handled(monkeypatch, empty_repo):
    """A Timeout is also a RequestException and must become NotificationFailedError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fake_timeout_post(url, headers, json, timeout):
        raise requests.exceptions.Timeout("gateway timed out")

    monkeypatch.setattr(requests, "post", fake_timeout_post)
    service = PaymentService(empty_repo)

    with pytest.raises(NotificationFailedError):
        service.send_payment_notification("alice.epita", 1500, "Cafeteria lunch")


def test_notification_http_500_raises(monkeypatch, empty_repo):
    """Verify that external HTTP server error responses raise NotificationFailedError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=500))
    service = PaymentService(empty_repo)  # missing from the starter TODO

    with pytest.raises(NotificationFailedError, match="500"):
        service.send_payment_notification("alice.epita", 500, "Coffee")


# ==============================================================================
# Task 3.3: End-to-End Orchestration: pay_with_discount (Student C)
# ==============================================================================

def test_pay_with_discount_success(monkeypatch, funded_repo):
    """Verify that Alice ('boursier') buys a 10.00€ book, receives 20% discount,

    is charged 8.00€ (800 cents), and notification is triggered!
    """
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    calls = []

    def fake_post(url, headers, json, timeout):
        calls.append(json)
        return DummyResponse(status_code=200)

    monkeypatch.setattr(requests, "post", fake_post)
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("alice.epita", 1000, "Algorithms Book")

    assert charged == 800  # 1000 - 20% = 800
    assert funded_repo.get_wallet("alice.epita").balance_cents == 4200  # 5000 - 800
    assert len(calls) == 1  # notification was sent exactly once
    assert calls[0]["amount_cents"] == 800


def test_pay_standard_profile_no_discount(monkeypatch, funded_repo):
    """Bob ('standard') pays full price."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    monkeypatch.setattr(requests, "post", lambda *a, **k: DummyResponse(status_code=200))
    service = PaymentService(funded_repo)

    charged = service.pay_with_discount("bob.epita", 1000, "Coffee pack")

    assert charged == 1000
    assert funded_repo.get_wallet("bob.epita").balance_cents == 1000


def test_pay_with_discount_insufficient_funds_raises(monkeypatch, funded_repo):
    """Verify that Bob (2000 cents) attempting to buy a 50.00€ item raises InsufficientFundsError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")

    def fail_if_called(*a, **k):
        raise AssertionError("No notification must be sent when payment fails")

    monkeypatch.setattr(requests, "post", fail_if_called)
    service = PaymentService(funded_repo)

    with pytest.raises(InsufficientFundsError):
        service.pay_with_discount("bob.epita", 5000, "Computer monitor")

    assert funded_repo.get_wallet("bob.epita").balance_cents == 2000  # no deduction


def test_pay_unknown_student_raises(monkeypatch, funded_repo):
    """Paying with an unregistered account raises AccountNotFoundError."""
    monkeypatch.setenv("CAMPUSPAY_API_KEY", "test_key")
    service = PaymentService(funded_repo)

    with pytest.raises(AccountNotFoundError):
        service.pay_with_discount("ghost.user", 1000, "Book")