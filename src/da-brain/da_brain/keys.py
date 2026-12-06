"""The Claude API key provider and credit-error detection (REQ-002, ADR-0009).

The key comes from the macOS Keychain first and from ``ANTHROPIC_API_KEY``
second. It lives in process memory only. Nothing here logs or prints it, and
no error message holds it.
"""

from __future__ import annotations

import os
import subprocess
from collections.abc import Mapping

import anthropic

SECURITY_COMMAND = ("security", "find-generic-password", "-s", "da-brain", "-a", "anthropic", "-w")
KEY_TIMEOUT_SECONDS = 5.0
MAX_RETRIES = 2

KEY_STATUS_PRESENT = "present"
KEY_STATUS_MISSING = "missing"

# A 429 counts as a credit error only when its message names one of these.
_SPEND_LIMIT_CODES = frozenset({"enforced_spend_limit_reached", "contract_spend_limit_reached"})
_SPEND_LIMIT_PHRASES = ("spend limit", "spending limit", "spend cap")


def _keychain_key(timeout: float) -> str | None:
    """Return the Keychain key, or None on a failed, missing, slow, or empty lookup."""
    try:
        result = subprocess.run(
            SECURITY_COMMAND, capture_output=True, text=True, timeout=timeout, check=False
        )
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def get_api_key(timeout: float = KEY_TIMEOUT_SECONDS) -> str | None:
    """Return the Keychain key, else ``ANTHROPIC_API_KEY``, else None."""
    # A file-sourced value can end in a newline, which the SDK would put in a header.
    return _keychain_key(timeout) or (os.environ.get("ANTHROPIC_API_KEY") or "").strip() or None


def key_status() -> str:
    """Return ``present`` or ``missing``. Never returns the key."""
    return KEY_STATUS_PRESENT if get_api_key() else KEY_STATUS_MISSING


def is_credit_error(exc: BaseException) -> bool:
    """True when the error means the API credit or spend limit is used up (ADR-0009).

    Three kinds count. Any 402 counts, because the linked organisation of a Max
    plan answers 402 when it lacks credit. A 429 counts when its error code or
    message names a spend limit. A 400 ``invalid_request_error`` counts when it
    says the credit balance is too low. Every other error, including an
    ordinary 429, is False.
    """
    if not isinstance(exc, anthropic.APIStatusError):
        return False
    if exc.status_code == 402:
        return True
    error = exc.body.get("error") if isinstance(exc.body, Mapping) else None
    if not isinstance(error, Mapping):
        return False
    message = error.get("message")
    message = message.lower() if isinstance(message, str) else ""
    match exc.status_code:
        case 429:
            return (exc.error_code in _SPEND_LIMIT_CODES
                    or any(phrase in message for phrase in _SPEND_LIMIT_PHRASES))
        case 400:
            return error.get("type") == "invalid_request_error" and "credit balance" in message
        case _:
            return False


def make_client(api_key: str) -> anthropic.Anthropic:
    """Return an SDK client with two retries, so one interaction makes at most three requests."""
    return anthropic.Anthropic(api_key=api_key, max_retries=MAX_RETRIES)
