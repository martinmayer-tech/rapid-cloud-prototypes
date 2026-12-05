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
    return _keychain_key(timeout) or os.environ.get("ANTHROPIC_API_KEY") or None


def key_status() -> str:
    """Return ``present`` or ``missing``. Never returns the key."""
    return KEY_STATUS_PRESENT if get_api_key() else KEY_STATUS_MISSING


def is_credit_error(exc: BaseException) -> bool:
    """True when the error means the API credit is used up (ADR-0009).

    Three responses count: 402 ``billing_error``, a 429 that names a spend
    limit, and a 400 ``invalid_request_error`` that says the credit balance is
    too low. Every other error, including an ordinary 429, is False.
    """
    if not isinstance(exc, anthropic.APIStatusError):
        return False
    error = exc.body.get("error") if isinstance(exc.body, Mapping) else None
    if not isinstance(error, Mapping):
        return False
    error_type = error.get("type")
    message = error.get("message")
    message = message.lower() if isinstance(message, str) else ""
    match exc.status_code:
        case 402:
            return error_type == "billing_error"
        case 429:
            return any(phrase in message for phrase in _SPEND_LIMIT_PHRASES)
        case 400:
            return error_type == "invalid_request_error" and "credit balance" in message
        case _:
            return False


def make_client(api_key: str) -> anthropic.Anthropic:
    """Return an SDK client with two retries, so one interaction makes at most three requests."""
    return anthropic.Anthropic(api_key=api_key, max_retries=MAX_RETRIES)
