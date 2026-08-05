from __future__ import annotations

from datetime import datetime
from unittest.mock import patch
from zoneinfo import ZoneInfo

from backend_v2.core.engine_trace import market_session_status


def test_market_session_status_uses_market_open_when_feed_is_rest() -> None:
    fixed_now = datetime(2024, 1, 2, 10, 0, tzinfo=ZoneInfo("Asia/Kolkata"))

    class DummyMarketStatusService:
        def get_market_status(self) -> dict[str, object]:
            return {"market_open": True, "feed_status": "REST", "data_source": "rest"}

    with patch(
        "backend_v2.layer1_market.market_status_service.market_status_service",
        DummyMarketStatusService(),
    ):
        result = market_session_status(fixed_now)

    assert result["status"] == "OPEN"
