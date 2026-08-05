"""Broker infrastructure validation for Layer 0."""

import importlib
from typing import Any

from backend_v2.config import settings
from backend_v2.core.constants import LayerStatus
from backend_v2.core.logger import get_logger

logger = get_logger(__name__)


class BrokerValidator:
    """Validate the broker integration surface without importing higher layers."""

    def check(self) -> dict[str, Any]:
        try:
            importlib.import_module("kiteconnect")
            critical_env = ("KITE_API_KEY", "KITE_API_SECRET")
            missing_critical = [name for name in critical_env if not getattr(settings, name, None)]
            if missing_critical:
                raise RuntimeError(f"Missing critical environment variables: {missing_critical}")
            return {
                "service": "broker",
                "status": LayerStatus.READY.value,
                "client": "KiteClient",
                "auth": "ZerodhaAuth",
            }
        except Exception as exc:  # pragma: no cover - defensive path
            logger.exception("Broker validation failed")
            return {"service": "broker", "status": LayerStatus.FAIL.value, "error": str(exc)}
