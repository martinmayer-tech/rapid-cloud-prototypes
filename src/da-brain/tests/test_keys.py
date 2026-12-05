"""Tests for the key provider and credit-error detection (REQ-002, ADR-0009).

A fake ``security`` script on PATH stands in for the macOS Keychain. The SDK
exceptions are real ``anthropic`` classes built from a hand-made response. No
test opens a network connection or holds a real key.
"""

from __future__ import annotations

import logging
import os
import stat
from pathlib import Path

import anthropic
import httpx2
import pytest

from da_brain import keys

SENTINEL = "sk-ant-sentinel-0123456789"
ENV_KEY = "sk-ant-from-environment"

BILLING_402 = {
    "type": "error",
    "error": {"type": "billing_error", "message": "Your account has a billing problem."},
}
CREDIT_400 = {
    "type": "error",
    "error": {
        "type": "invalid_request_error",
        "message": (
            "Your credit balance is too low to access the Anthropic API. "
            "Please go to Plans & Billing to upgrade or purchase credits."
        ),
    },
}

# The SDK maps this 402 to LinkedOrganizationSpendLimitReachedError: the Max plan's linked organisation
# reached its spend limit or lacks credit. Its body names the cause in error.details.error_code.
LINKED_ORG_402 = {
    "type": "error",
    "error": {
        "type": "payment_required_error",
        "message": "The linked organization has reached its spend limit.",
        "details": {"error_code": "linked_organization_spend_limit_reached"},
    },
}


def _coded_429(error_code: str) -> dict:
    return {
        "type": "error",
        "error": {"type": "rate_limit_error", "message": "Request refused.", "details": {"error_code": error_code}},
    }


def _fake_security(directory: Path, body: str) -> None:
    """Write an executable ``security`` script into ``directory``."""
    directory.mkdir(parents=True, exist_ok=True)
    script = directory / "security"
    script.write_text(f"#!/bin/sh\n{body}\n")
    script.chmod(script.stat().st_mode | stat.S_IXUSR)


@pytest.fixture
def fake_bin(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A folder placed first on PATH, so a fake ``security`` found there wins."""
    directory = tmp_path / "bin"
    directory.mkdir()
    monkeypatch.setenv("PATH", f"{directory}{os.pathsep}{os.environ.get('PATH', '')}")
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    return directory


def _status_error(cls: type[anthropic.APIStatusError], status: int, body: object) -> anthropic.APIStatusError:
    request = httpx2.Request("POST", "https://api.anthropic.com/v1/messages")
    response = httpx2.Response(status, json=body, request=request)
    return cls(f"Error code: {status}", response=response, body=body)


def _spend_limit_429(message: str) -> anthropic.APIStatusError:
    body = {"type": "error", "error": {"type": "rate_limit_error", "message": message}}
    return _status_error(anthropic.RateLimitError, 429, body)


def test_req_002_security_command_names_the_keychain_item() -> None:
    assert keys.SECURITY_COMMAND == ("security", "find-generic-password", "-s", "da-brain", "-a", "anthropic", "-w")


def test_req_002_keychain_key_wins_over_environment(fake_bin: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_security(fake_bin, f"echo {SENTINEL}")
    monkeypatch.setenv("ANTHROPIC_API_KEY", ENV_KEY)

    assert keys.get_api_key() == SENTINEL


def test_req_002_nonzero_exit_falls_back_to_environment(fake_bin: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_security(fake_bin, "exit 44")
    monkeypatch.setenv("ANTHROPIC_API_KEY", ENV_KEY)

    assert keys.get_api_key() == ENV_KEY


def test_req_002_returns_none_when_neither_holds_a_key(fake_bin: Path) -> None:
    _fake_security(fake_bin, "exit 44")

    assert keys.get_api_key() is None


def test_req_002_missing_command_falls_back_to_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    empty = tmp_path / "empty"
    empty.mkdir()
    monkeypatch.setenv("PATH", str(empty))
    monkeypatch.setenv("ANTHROPIC_API_KEY", ENV_KEY)

    assert keys.get_api_key() == ENV_KEY


def test_req_002_timeout_falls_back_to_environment(fake_bin: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_security(fake_bin, "exec sleep 10")
    monkeypatch.setenv("ANTHROPIC_API_KEY", ENV_KEY)

    assert keys.get_api_key(timeout=0.2) == ENV_KEY


def test_req_002_empty_keychain_output_falls_back_to_environment(
    fake_bin: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_security(fake_bin, "echo")
    monkeypatch.setenv("ANTHROPIC_API_KEY", ENV_KEY)

    assert keys.get_api_key() == ENV_KEY


def test_req_002_empty_environment_key_counts_as_missing(fake_bin: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _fake_security(fake_bin, "exit 44")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")

    assert keys.get_api_key() is None


def test_req_002_key_status_reports_presence_and_never_the_key(fake_bin: Path) -> None:
    _fake_security(fake_bin, f"echo {SENTINEL}")
    assert keys.key_status() == keys.KEY_STATUS_PRESENT == "present"

    _fake_security(fake_bin, "exit 44")
    assert keys.key_status() == keys.KEY_STATUS_MISSING == "missing"


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(_status_error(anthropic.PaymentRequiredError, 402, BILLING_402), id="402-billing-error"),
        pytest.param(_status_error(anthropic.BadRequestError, 400, CREDIT_400), id="400-credit-balance"),
        pytest.param(_spend_limit_429("You have reached your spend limit for this month."), id="429-spend-limit"),
        pytest.param(_spend_limit_429("Workspace Spending Limit reached."), id="429-spending-limit"),
        pytest.param(_spend_limit_429("The monthly SPEND CAP was exceeded."), id="429-spend-cap"),
        pytest.param(
            _status_error(
                anthropic.PaymentRequiredError,
                402,
                {"type": "error", "error": {"type": "other_error", "message": "Payment needed."}},
            ),
            id="402-any-type",
        ),
        pytest.param(
            _status_error(anthropic.PaymentRequiredError, 402, LINKED_ORG_402),
            id="402-linked-organisation-spend-limit",
        ),
        pytest.param(
            _status_error(anthropic.RateLimitError, 429, _coded_429("enforced_spend_limit_reached")),
            id="429-enforced-spend-limit-code",
        ),
        pytest.param(
            _status_error(anthropic.RateLimitError, 429, _coded_429("contract_spend_limit_reached")),
            id="429-contract-spend-limit-code",
        ),
    ],
)
def test_req_002_credit_errors_are_detected(error: anthropic.APIStatusError) -> None:
    assert keys.is_credit_error(error) is True


@pytest.mark.parametrize(
    "error",
    [
        pytest.param(
            _status_error(
                anthropic.RateLimitError,
                429,
                {"type": "error", "error": {"type": "rate_limit_error", "message": "Number of requests per minute."}},
            ),
            id="429-plain-rate-limit",
        ),
        pytest.param(
            _status_error(
                anthropic.BadRequestError,
                400,
                {"type": "error", "error": {"type": "invalid_request_error", "message": "max_tokens is too large."}},
            ),
            id="400-other",
        ),
        pytest.param(
            _status_error(
                anthropic.BadRequestError,
                400,
                {"type": "error", "error": {"type": "api_error", "message": "Your credit balance is too low."}},
            ),
            id="400-credit-text-wrong-type",
        ),
        pytest.param(
            _status_error(
                anthropic.InternalServerError,
                500,
                {"type": "error", "error": {"type": "api_error", "message": "Internal server error."}},
            ),
            id="500",
        ),
        pytest.param(_status_error(anthropic.RateLimitError, 429, "not a mapping"), id="429-string-body"),
        pytest.param(_status_error(anthropic.BadRequestError, 400, None), id="400-no-body"),
        pytest.param(ValueError("credit balance is too low"), id="value-error"),
    ],
)
def test_req_002_other_errors_are_not_credit_errors(error: BaseException) -> None:
    assert keys.is_credit_error(error) is False


def test_req_002_key_never_reaches_logs_or_exceptions(
    fake_bin: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level(logging.DEBUG)
    _fake_security(fake_bin, f"echo {SENTINEL} >&2; exit 44")
    monkeypatch.setenv("ANTHROPIC_API_KEY", SENTINEL)

    assert keys.get_api_key() == SENTINEL
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert keys.get_api_key() is None

    _fake_security(fake_bin, f"echo {SENTINEL}")
    assert keys.get_api_key() == SENTINEL
    keys.key_status()

    assert SENTINEL not in caplog.text
    assert all(SENTINEL not in record.getMessage() for record in caplog.records)


def test_req_002_make_client_sets_two_retries_and_makes_no_call() -> None:
    client = keys.make_client("sk-ant-test-not-a-real-key")

    assert isinstance(client, anthropic.Anthropic)
    assert client.max_retries == 2


@pytest.mark.parametrize("raw", ["sk-ant-from-environment\n", "  sk-ant-from-environment  "])
def test_req_002_environment_key_is_stripped(fake_bin: Path, monkeypatch: pytest.MonkeyPatch, raw: str) -> None:
    _fake_security(fake_bin, "exit 44")
    monkeypatch.setenv("ANTHROPIC_API_KEY", raw)
    assert keys.get_api_key() == ENV_KEY


def test_req_002_whitespace_environment_key_counts_as_missing(
    fake_bin: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_security(fake_bin, "exit 44")
    monkeypatch.setenv("ANTHROPIC_API_KEY", " \n")
    assert keys.get_api_key() is None
