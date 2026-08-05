from typing import Any, Dict, List

from pydantic import BaseModel, ConfigDict

from . import dashboard_utils, models


def map_health(status: str, components: Dict[str, Any] | None = None) -> models.HealthResponse:
    return models.HealthResponse(status=status, components=components)


def map_option_chain(symbol: str, analytics: Dict[str, Any]) -> models.OptionChainAnalyticsResponse:
    return models.OptionChainAnalyticsResponse(symbol=symbol, analytics=analytics)


def map_signals(raw_signals: List[Dict[str, Any]]) -> models.SignalsResponse:
    items = []
    for s in raw_signals:
        confidence = dashboard_utils.safe_float(s.get("confidence")) or 0.0
        items.append(models.SignalItem(
            symbol=s.get("symbol"),
            signal=s.get("signal"),
            confidence=confidence,
            timestamp=s.get("timestamp"),
            action=s.get("action"),  # forward optional action if present
        ))
    return models.SignalsResponse(signals=items)


def map_scanner_status(status: str, message: str | None = None) -> models.ScannerControlResponse:
    return models.ScannerControlResponse(status=status, message=message)


def map_ai_patterns(raw: List[Dict[str, Any]]) -> models.AiPatternsResponse:
    return models.AiPatternsResponse(patterns=raw)


def map_broker_profile(raw: Dict[str, Any]) -> models.BrokerProfileResponse:
    return models.BrokerProfileResponse(profile=raw)


def _normalize_list_payload(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, list):
        return [item for item in raw if isinstance(item, dict)]
    if isinstance(raw, dict):
        flattened: List[Dict[str, Any]] = []
        for value in raw.values():
            if isinstance(value, list):
                flattened.extend(item for item in value if isinstance(item, dict))
        return flattened
    return []


def map_positions(raw: Any) -> models.PositionsResponse:
    return models.PositionsResponse(positions=_normalize_list_payload(raw))


def map_holdings(raw: Any) -> models.HoldingsResponse:
    return models.HoldingsResponse(holdings=_normalize_list_payload(raw))