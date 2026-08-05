"""Human-readable presentation for internal EventBus events.

This layer never renames backend events. It only produces display text for
Dashboard/Bot Log surfaces while preserving the original event identifier.
"""

from __future__ import annotations

from typing import Any


def payload_value(payload: dict[str, Any], *keys: str) -> Any:
    metadata = payload.get("metadata") if isinstance(payload.get("metadata"), dict) else {}
    for key in keys:
        if key in payload and payload[key] not in (None, ""):
            return payload[key]
        if key in metadata and metadata[key] not in (None, ""):
            return metadata[key]
    return None


def format_reason(payload: dict[str, Any]) -> str:
    reasons = payload_value(payload, "reasons", "reason", "error")
    if isinstance(reasons, list):
        return "; ".join(str(item) for item in reasons if item not in (None, ""))
    return str(reasons) if reasons not in (None, "") else ""


def format_event_message(event_type: str, payload: dict[str, Any]) -> str:
    symbol = str(payload_value(payload, "symbol", "underlying") or "").strip()
    strike = payload_value(payload, "strike", "strike_price")
    option_type = payload_value(payload, "option_type", "optionType", "side")
    expiry = payload_value(payload, "expiry")
    changed = payload_value(payload, "changed", "changed_count", "instrument_count", "count")
    reason = format_reason(payload)
    probability = payload_value(payload, "probability", "score")
    confidence = payload_value(payload, "confidence", "strength")

    instrument = " ".join(str(part) for part in (symbol, strike, option_type) if part not in (None, ""))
    suffix = f" {instrument}" if instrument else f" {symbol}" if symbol else ""

    if event_type == "TICK_UPDATE_EVENT":
        return f"{symbol or 'Instrument'} updated"
    if event_type in {"MARKET_CONNECTED", "WEBSOCKET_CONNECTED"}:
        return "Market feed connected"
    if event_type == "MARKET_OPEN":
        return "Market opened"
    if event_type == "MARKET_CLOSE":
        return "Market closed"
    if event_type == "OPTION_CHAIN_UPDATED_EVENT":
        details = []
        if changed is not None:
            details.append(f"{changed} instruments changed")
        if expiry is not None:
            details.append(f"Expiry {expiry}")
        details_str = f" - {', '.join(details)}" if details else ""
        return f"{symbol or 'Option chain'} refreshed{details_str}"
    if event_type == "SCANNER_CANDIDATE_EVENT":
        return f"Evaluating{suffix}".strip()
    if event_type in {"SCANNER_PROGRESS_EVENT", "SCANNER_STAGE_EVENT"}:
        stage = payload_value(payload, "scanner_stage", "stage")
        return f"Scanner evaluating{f' - {stage}' if stage else suffix}".strip()
    if event_type == "SCANNER_REJECT_EVENT":
        return f"Scanner rejected{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type == "FEATURE_VECTOR_UPDATED_EVENT":
        return f"Feature vector updated{suffix}".strip()
    if event_type == "PROBABILITY_UPDATED_EVENT":
        details = []
        if probability is not None:
            details.append(f"probability {probability}")
        if confidence is not None:
            details.append(f"confidence {confidence}")
        details_str = f" - {', '.join(details)}" if details else suffix
        return f"Calculating confidence{details_str}".strip()
    if event_type == "PROBABILITY_ENGINE_FAILED":
        return f"Probability failed{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type == "SIGNAL_GENERATED_EVENT":
        action = payload_value(payload, "action", "signal")
        return f"Computing decision{f' - {action}' if action else suffix}".strip()
    if event_type == "RISK_ENGINE_INVOKED":
        return f"Checking exposure{suffix}".strip()
    if event_type == "RISK_APPROVED_EVENT":
        return f"Risk approved{suffix}".strip()
    if event_type == "RISK_BLOCKED_EVENT":
        return f"Risk blocked{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type in {"ADAPTIVE_FILTER_PASS", "ADAPTIVE_FILTER_FAIL"}:
        return f"Checking regime{suffix}".strip()
    if event_type == "AUTO_TRADING_APPROVED_EVENT":
        return f"Auto trading approved{suffix}".strip()
    if event_type == "AUTO_TRADING_BLOCKED_EVENT":
        return f"Auto trading blocked{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type == "ORDER_BUILD_STARTED":
        return f"Building order{suffix}".strip()
    if event_type == "ORDER_VALIDATED":
        return f"Order validated{suffix}".strip()
    if event_type == "ORDER_SUBMITTED":
        return f"Submitting order{suffix}".strip()
    if event_type == "ORDER_REJECTED":
        return f"Order rejected{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type == "EXECUTION_CREATED_EVENT":
        return f"Execution created{suffix}".strip()
    if event_type == "ORDER_EXECUTED_EVENT":
        return f"Broker execution received{suffix}".strip()
    if event_type == "POSITION_OPENED":
        return f"Position opened{suffix}".strip()
    if event_type == "POSITION_CLOSED":
        return f"Position closed{suffix}{f' - {reason}' if reason else ''}".strip()
    if event_type == "TRADE_RECORDED":
        return f"Trade recorded{suffix}".strip()
    if event_type == "EDGE_RECALCULATED":
        return f"Winning Edge recalculated{suffix}".strip()
    if event_type == "SYSTEM_HEARTBEAT":
        return "Backend heartbeat"
    return "Runtime event received"

