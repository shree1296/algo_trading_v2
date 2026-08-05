"""Reusable assertions for failure tests."""

from __future__ import annotations

from typing import Any


def assert_no_order_created(order_repo: Any) -> None:
    # Best-effort: repository should be empty or no new orders
    orders = getattr(order_repo, "all", lambda: [])()
    assert len(orders) == 0


def assert_signal_neutral(signal_obj: Any) -> None:
    assert getattr(signal_obj, "state", None) in (None, "NEUTRAL", "HOLD")


def assert_no_exception(exc: Exception | None) -> None:
    assert exc is None


def assert_audit_record_created(audit_repo: Any) -> None:
    entries = getattr(audit_repo, "all", lambda: [])()
    assert len(entries) > 0
