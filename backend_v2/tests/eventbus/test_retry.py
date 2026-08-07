"""Phase 1 — Retry policy tests."""

from __future__ import annotations

from backend_v2.eventbus.retry import RetryPolicy


class TestRetryPolicy:
    def test_default_policy(self):
        rp = RetryPolicy()
        assert rp.max_attempts == 3
        assert rp.base_delay_ms == 50.0
        assert rp.factor == 2.0

    def test_exponential_backoff(self):
        rp = RetryPolicy(max_attempts=5, base_delay_ms=100.0, factor=2.0)
        assert rp.delay_ms(1) == 100.0
        assert rp.delay_ms(2) == 200.0
        assert rp.delay_ms(3) == 400.0
        assert rp.delay_ms(4) == 800.0

    def test_should_retry_boundary(self):
        rp = RetryPolicy(max_attempts=3)
        assert rp.should_retry(1) is True
        assert rp.should_retry(2) is True
        assert rp.should_retry(3) is False

    def test_to_dict(self):
        rp = RetryPolicy(max_attempts=2, base_delay_ms=10.0, factor=3.0)
        assert rp.to_dict() == {
            "max_attempts": 2,
            "base_delay_ms": 10.0,
            "factor": 3.0,
        }
