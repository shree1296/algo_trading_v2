from __future__ import annotations

import logging
import time

from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException




from backend_v2.core import dependencies as deps
from backend_v2.layer1_market.market_feed import websocket_manager
from backend_v2.storage.prediction_repository import PredictionRepository

try:
    from backend_v2.core.dependencies import get_subscription_manager
except Exception:
    get_subscription_manager = None

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_broker_auth_service() -> Any:
    return deps.get_broker_auth_service()


def _get_execution_manager() -> Any:
    try:
        return deps.get_execution_manager()
    except Exception:
        return None


def _get_scanner_manager() -> Any:
    return deps.get_scanner_manager()


def _get_feature_manager() -> Any | None:
    try:
        return deps.get_feature_manager()
    except Exception:
        return None


def _get_feature_service() -> Any | None:
    try:
        return deps.get_feature_service()
    except Exception:
        return None


def _get_runtime_market_feed() -> Any:
    try:
        feed = deps.get_market_feed()
        if feed is not None:
            return feed
    except Exception:
        logger.exception("P3-1: suppressed exception in debug_router.py:61 function=<module>")
    return websocket_manager


def _extract_numeric_value(value: Any) -> float | None:
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, dict):
        for key in ("live_balance", "cash", "available", "net", "funds", "opening_balance", "adhoc_margin", "intraday_payin", "available_margin", "available_capital"):
            nested = value.get(key)
            parsed = _extract_numeric_value(nested)
            if parsed is not None:
                return parsed
        for nested in value.values():
            parsed = _extract_numeric_value(nested)
            if parsed is not None:
                return parsed
    return None


def _extract_available_margin(margins: Any) -> float:
    if not isinstance(margins, dict):
        return 0.0

    for key in ("equity", "commodity"):
        nested = margins.get(key)
        if isinstance(nested, dict):
            parsed = _extract_numeric_value(nested)
            if parsed is not None:
                return parsed

    parsed = _extract_numeric_value(margins)
    if parsed is not None:
        return parsed

    available = margins.get("available") if isinstance(margins, dict) else None
    if isinstance(available, dict):
        nested = _extract_numeric_value(available)
        if nested is not None:
            return nested

    return 0.0


@router.get("/debug/dashboard")
def debug_dashboard() -> dict[str, Any]:
    """Dashboard for frontend KPIs.
    Key requirement: do NOT hardcode zeros—derive values from repositories/managers.
    """
    try:
        scanner_status: dict[str, Any] = {}
        try:
            scanner_manager = _get_scanner_manager()
            if scanner_manager is not None:
                status_fn = getattr(scanner_manager, "get_status", None)
                if callable(status_fn):
                    scanner_status = status_fn() or {}
        except Exception:
            logger.exception("scanner status retrieval failed")

        repo = PredictionRepository()
        captured = len(repo.get_all())
        waiting = len(repo.get_waiting_predictions())
        evaluated = len(repo.get_evaluated_predictions())
        learned = len(repo.get_learned_predictions())
        archived = len(repo.get_archived_predictions())

        pattern_library_size = 0
        patterns_learned = 0
        try:
            from backend_v2.layer12_patterns.pattern_manager import PatternManager
            pm = None
            try:
                pm = getattr(deps, "get_pattern_manager", lambda: None)()
            except Exception:
                pm = None
            if isinstance(pm, PatternManager):
                cache = pm.get_cache()
                pattern_library_size = len(cache)
                patterns_learned = len([p for p in cache if p.get("state") in ("LEARNED", "PROMOTED")])
            else:
                repository_patterns = getattr(pm, "repository", None)
                if repository_patterns is not None:
                    pattern_library_size = len(repository_patterns.list("PATTERN_LIBRARY"))
        except Exception:
            logger.exception("P3-1: suppressed exception in debug_router.py:146 function=<module>")

        model_version = "v0"
        learning_progress = 0
        accuracy = None
        estimated_completion_days = 20
        try:
            lm = getattr(deps, "get_learning_manager", lambda: None)()
            version_manager = getattr(lm, "version_manager", None) if lm is not None else None
            if version_manager is not None:
                active = version_manager.get_active_version()
                if active and isinstance(active, dict):
                    model_version = str(active.get("version") or model_version)
                total = max(1, captured)
                learning_progress = int(min(100, ((learned + archived) / total) * 100)) if total else 0
                try:
                    wins = 0
                    for item in repo.get_evaluated_predictions():
                        ev = item.get("evaluation_result")
                        if isinstance(ev, dict) and ev.get("outcome") == "WIN":
                            wins += 1
                    evaluated_count = max(1, evaluated)
                    accuracy = (wins / evaluated_count) if evaluated_count else None
                except Exception:
                    accuracy = None
        except Exception:
            logger.exception("P3-1: suppressed exception in debug_router.py:172 function=<module>")

        available_capital: float | str = "UNAVAILABLE"
        try:
            broker_service = _get_broker_auth_service()
            if broker_service is not None and hasattr(broker_service, "get_margins"):
                margins_payload = broker_service.get_margins()
                if margins_payload:
                    available_capital = float(_extract_available_margin(margins_payload))
                else:
                    available_capital = "UNAVAILABLE"
            else:
                available_capital = "UNAVAILABLE"
        except Exception:
            available_capital = "UNAVAILABLE"

        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "capital": {"available": available_capital},
            "scanner": {
                "scanned": int(scanner_status.get("symbols_scanned") or scanner_status.get("scanned_count") or 0),
                "rejected": int(len(getattr(scanner_manager, "_scanner_rejections", []) or [])),
                "watchlist": int(len((getattr(scanner_manager, "_diagnostic_watchlist", None) or []) if scanner_manager is not None else [])),
                "tradeable": int(len((getattr(scanner_manager, "_diagnostic_tradeable", None) or []) if scanner_manager is not None else [])),
            },
            "predictions": {
                "captured": int(captured),
                "waiting": int(waiting),
                "evaluated": int(evaluated),
                "learned": int(learned),
                "archived": int(archived),
            },
            "patterns": {"learned": int(patterns_learned), "library_size": int(pattern_library_size)},
            "learning": {
                "model_version": str(model_version),
                "learning_progress": int(learning_progress),
                "accuracy": accuracy,
                "estimated_completion_days": int(estimated_completion_days),
            },
        }
    except Exception as exc:
        logger.exception("debug dashboard failed")
        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "scanner": {"scanned": 0, "rejected": 0, "watchlist": 0, "tradeable": 0},
            "predictions": {"captured": 0, "waiting": 0, "evaluated": 0, "learned": 0, "archived": 0},
            "patterns": {"learned": 0, "library_size": 0},
            "learning": {"model_version": "v0", "learning_progress": 0, "accuracy": None, "estimated_completion_days": 20},
        }


@router.get("/debug/live-quotes")
def debug_live_quotes() -> dict[str, Any]:
    try:
        try:
            quotes = deps.get_live_quotes()
        except Exception:
            quotes = LIVE_QUOTES

        now = time.time()
        count = len(quotes)
        sample = []
        newest_ts: float | None = None
        oldest_ts: float | None = None
        source_hint: str = "UNKNOWN"

        for k, v in list(quotes.items())[:20]:
            try:
                ltp = v.get("ltp") if isinstance(v, dict) else None
                ts = v.get("timestamp") if isinstance(v, dict) else None
            except Exception:
                ltp = None
                ts = None
            sample.append({"key": k, "ltp": ltp, "timestamp": ts})
            # Track timestamps for age computation
            if isinstance(ts, (int, float)):
                if oldest_ts is None or ts < oldest_ts:
                    oldest_ts = ts
                if newest_ts is None or ts > newest_ts:
                    newest_ts = ts

        # Derive feed age and source
        feed_age_ms: int | None = None
        last_quote_timestamp: str | None = None
        if newest_ts is not None:
            feed_age_ms = int((now - newest_ts) * 1000)
            try:
                last_quote_timestamp = datetime.fromtimestamp(newest_ts, timezone.utc).isoformat()
            except Exception:
                last_quote_timestamp = str(newest_ts)

        # Infer source — if we have any quotes with timestamps, it's "live"
        if newest_ts is not None:
            source_hint = "WEBSOCKET"
        elif quotes:
            source_hint = "SNAPSHOT"
        else:
            source_hint = "NONE"

        return {
            "count": count,
            "sample": sample,
            "feed_age_ms": feed_age_ms,
            "last_quote_timestamp": last_quote_timestamp,
            "live_quote_source": source_hint,
        }
    except Exception as exc:
        logger.exception("debug live quotes failed")
        return {"count": 0, "sample": [], "feed_age_ms": None, "last_quote_timestamp": None, "live_quote_source": "ERROR"}


@router.get("/debug/subscriptions")
def debug_subscriptions() -> dict[str, Any]:
    try:
        market_feed = _get_runtime_market_feed()
        buffered = list(getattr(market_feed, "subscriptions", []))
        active = list(getattr(market_feed, "active_subscriptions", getattr(market_feed, "_subscriptions", [])))
        pending = list(getattr(market_feed, "pending_subscriptions", getattr(market_feed, "_pending", [])))
        subs = {
            "websocket_ticks_received": getattr(market_feed, "ticks_received", 0),
            "websocket_running": getattr(market_feed, "running", False),
            "buffered_subscription_count": len(buffered),
            "active_subscription_count": len(active),
            "pending_subscription_count": len(pending),
            "websocket_buffered_subscriptions": buffered,
            "websocket_active_subscriptions": active,
            "websocket_pending_subscriptions": pending,
        }
        try:
            mgr = deps.get_subscription_manager()
            managed_tokens = list(getattr(mgr, "managed_tokens", []))
            subs["subscription_manager_managed_tokens"] = managed_tokens
            subs["managed_token_count"] = len(managed_tokens)
            subs["subscription_manager_last_atm"] = getattr(mgr, "last_atm_strikes", {})
            subs["subscription_manager_indices"] = getattr(mgr, "indices", {})
        except Exception:
            subs["subscription_manager_managed_tokens"] = []
            subs["managed_token_count"] = 0
        return {"status": "ok", "data": subs}
    except Exception as exc:
        logger.exception("debug subscriptions failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/websocket-status")
def debug_websocket_status() -> dict[str, Any]:
    try:
        market_feed = _get_runtime_market_feed()
        status = market_feed.health_check()
        return {"status": "ok", "data": status}
    except Exception as exc:
        logger.exception("debug websocket status failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.post("/debug/start-market")
def debug_start_market() -> dict[str, Any]:
    """Trigger start of market feed and subscription manager (debug helper)."""
    try:
        feed = _get_runtime_market_feed()
        try:
            sub_mgr = deps.get_subscription_manager()
        except Exception:
            sub_mgr = None
        try:
            if feed is not None:
                if hasattr(feed, "connect"):
                    feed.connect()
                elif hasattr(feed, "start"):
                    feed.start()
        except Exception:
            logger.exception("Failed to start market feed")
        try:
            if sub_mgr is not None:
                if hasattr(sub_mgr, "startup"):
                    sub_mgr.startup()
        except Exception:
            logger.exception("Failed to start subscription manager")
        return {"status": "ok", "message": "start invoked"}
    except Exception as exc:
        logger.exception("start market failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/start-market")
def debug_start_market_get() -> dict[str, Any]:
    """GET wrapper to trigger start of market feed and subscription manager (debug helper)."""
    return debug_start_market()


@router.get("/debug/orders")
def debug_orders() -> list[dict[str, Any]]:
    try:
        manager = _get_execution_manager()
        if manager is None:
            return []
        orders_fn = getattr(manager, "get_orders", None)
        if callable(orders_fn):
            orders = orders_fn()
            if isinstance(orders, list):
                return [
                    {
                        "order_id": item.get("order_id") if isinstance(item, dict) else None,
                        "symbol": item.get("symbol") if isinstance(item, dict) else None,
                        "status": item.get("status") if isinstance(item, dict) else "UNKNOWN",
                        "quantity": item.get("quantity") if isinstance(item, dict) else None,
                        "price": item.get("price") if isinstance(item, dict) else None,
                        "side": item.get("side") if isinstance(item, dict) else None,
                        "timestamp": item.get("timestamp") if isinstance(item, dict) else None,
                    }
                    for item in orders
                    if isinstance(item, dict)
                ]
        return []
    except Exception as exc:
        logger.exception("debug orders failed")
        return []


@router.get("/debug/eventbus")
def debug_eventbus() -> dict[str, Any]:
    try:
        bus = deps.get_event_bus()
        if bus is None:
            return {"status": "error", "message": "event_bus not registered"}
        health = bus.health_check() if hasattr(bus, "health_check") else {}
        subscribers = getattr(bus, "subscribers", getattr(bus, "_subscribers", {}))
        subscriber_counts = {
            str(event_name): len(callbacks)
            for event_name, callbacks in getattr(subscribers, "items", lambda: [])()
        }
        return {"status": "ok", "event_bus_id": id(bus), "health": health, "subscriber_counts": subscriber_counts}
    except Exception as exc:
        logger.exception("debug eventbus failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/learning-runtime")
def debug_learning_runtime() -> dict[str, Any]:
    try:
        from backend_v2.services.learning_service import learning_service

        runtime = learning_service.get_runtime()
        bus = deps.get_event_bus()
        subscription_state = {
            "initialized": runtime.get("initialized", False),
            "events_seen": runtime.get("events_seen", 0),
            "outcomes_cached": runtime.get("outcomes_cached", 0),
            "has_analytics": runtime.get("has_analytics", False),
            "has_pattern_library": runtime.get("has_pattern_library", False),
            "has_learning_progress": runtime.get("has_learning_progress", False),
            "has_learning_quality": runtime.get("has_learning_quality", False),
            "has_model_update": runtime.get("has_model_update", False),
            "subscription_health": runtime.get("subscription_health", "stopped"),
            "replay_status": runtime.get("replay_status", "idle"),
            "subscriber_count": runtime.get("subscriber_count", 0),
        }
        return {
            "status": "ok",
            "service": "learning_service",
            "runtime": {
                "initialized": runtime.get("initialized", False),
                "started_at": runtime.get("started_at"),
                "uptime_seconds": runtime.get("uptime_seconds", 0.0),
                "subscription_state": subscription_state,
                "events_processed": runtime.get("events_seen", 0),
                "last_event_timestamp": runtime.get("last_event_timestamp"),
                "cache_age_seconds": None if runtime.get("last_event_timestamp") is None else int(time.time() - float(runtime.get("last_event_timestamp") or 0)),
                "snapshot_counts": runtime.get("snapshot_counts", {}),
                "last_event_times": runtime.get("last_event_times", {}),
            },
            "event_bus": {
                "registered": bus is not None,
                "processed_events": getattr(bus, "_processed_events", None) if bus is not None else None,
                "dropped_events": getattr(bus, "_dropped_events", None) if bus is not None else None,
                "last_published_event": getattr(bus, "_last_published_event", None) if bus is not None else None,
            },
        }
    except Exception as exc:
        logger.exception("debug learning runtime failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/ai-learning-page")
def debug_ai_learning_page() -> dict[str, Any]:
    try:
        repository = PredictionRepository()
        predictions = repository.get_all()
        total_predictions = len(predictions)
        evaluated = [item for item in predictions if item.get("state") == "EVALUATED"]
        learned = [item for item in predictions if item.get("state") == "LEARNED"]
        archived = [item for item in predictions if item.get("state") == "ARCHIVED"]
        waiting = [item for item in predictions if item.get("state") == "WAITING_FOR_EVALUATION"]
        active = [item for item in predictions if item.get("state") == "ACTIVE"]
        wins = [item for item in evaluated if isinstance(item.get("evaluation_result"), dict) and item["evaluation_result"].get("outcome") == "WIN"]

        accuracy = (len(wins) / len(evaluated) * 100.0) if evaluated else 0.0
        average_confidence = 0.0
        if predictions:
            confidences = [float(item.get("confidence", 0.0) or 0.0) for item in predictions if item.get("confidence") is not None]
            average_confidence = sum(confidences) / len(confidences) if confidences else 0.0

        regime_accuracy: dict[str, float] = {}
        regime_counts: dict[str, int] = {}
        for item in evaluated:
            regime = item.get("market_regime") or "unknown"
            regime_counts[regime] = regime_counts.get(regime, 0) + 1
            if isinstance(item.get("evaluation_result"), dict) and item["evaluation_result"].get("outcome") == "WIN":
                regime_accuracy[regime] = regime_accuracy.get(regime, 0.0) + 1.0
        for regime, win_count in regime_accuracy.items():
            regime_accuracy[regime] = round((win_count / regime_counts.get(regime, 1)) * 100.0, 2)

        progress_pct = int(min(100.0, ((len(evaluated) + len(learned) + len(archived)) / max(1, total_predictions)) * 100.0)) if total_predictions else 0
        status = "RUNNING" if total_predictions else "INITIALIZING"
        last_cycle_stats = {"date": "-", "dataset_growth": total_predictions, "patterns_promoted": len(learned), "accuracy": round(accuracy, 2)}

        return {
            "status": "success",
            "version": "v4.3",
            "learning_confidence": round(average_confidence * 100.0, 2),
            "learning_quality": {
                "score": round(accuracy, 2),
                "dataset_coverage": total_predictions,
                "pattern_stability": 100.0 if len(learned) else 0.0,
                "regime_coverage": float(len({item.get("market_regime") for item in predictions if item.get("market_regime")})),
                "outcome_confidence": round(average_confidence * 100.0, 2),
            },
            "live_progress": {
                "current_phase": "Prediction collection",
                "status": status,
                "progress_pct": progress_pct,
                "eta_minutes": 0,
                "phases": {
                    "Prediction Collection": {"observed": total_predictions, "coverage_pct": 100 if total_predictions else 0},
                    "Evaluation": {"observed": len(evaluated), "coverage_pct": int((len(evaluated) / max(1, total_predictions)) * 100.0) if total_predictions else 0},
                    "Learning": {"observed": len(learned) + len(archived), "coverage_pct": int(((len(learned) + len(archived)) / max(1, total_predictions)) * 100.0) if total_predictions else 0},
                },
                "last_cycle_stats": last_cycle_stats,
            },
            "report": {"total_records": total_predictions, "regime_accuracy": regime_accuracy, "overall_accuracy": round(accuracy, 2)},
            "suggestions": [],
            "learning_curve": [{"timestamp": datetime.utcnow().isoformat(), "cumulative_accuracy": round(accuracy, 2)}] if total_predictions else [],
        }
    except Exception as exc:
        logger.exception("debug ai learning page failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/scanner")
def debug_scanner() -> dict[str, Any]:
    """Expose scanner pipeline diagnostics without changing scanner behavior."""
    try:
        scanner_manager = _get_scanner_manager()
        diagnostics_fn = getattr(scanner_manager, "get_debug_diagnostics", None)
        if callable(diagnostics_fn):
            diagnostics = diagnostics_fn()
            feature_manager = _get_feature_manager()
            if feature_manager is not None:
                layer4_fn = getattr(feature_manager, "get_debug_diagnostics", None)
                if callable(layer4_fn):
                    diagnostics["layer4"] = layer4_fn()
            return diagnostics
        raise RuntimeError("ScannerManager does not provide get_debug_diagnostics")
    except Exception as exc:
        logger.exception("debug scanner failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/runtime")
def debug_runtime() -> dict[str, Any]:
    """Phase-1 verification counters for per-option feature-vector publishing."""
    try:
        scanner_manager = _get_scanner_manager()
        layer5_received = getattr(scanner_manager, "_event_count", 0)
        layer5_scans_executed = getattr(scanner_manager, "_scan_count", 0)
        layer5_candidates_published = getattr(scanner_manager, "_published_count", 0)

        feature_manager = _get_feature_manager()
        feature_vectors_created = None
        feature_vectors_published = None
        option_contracts_received = None

        if feature_manager is not None:
            feature_vectors_created = getattr(feature_manager, "feature_vectors_created", None)
            feature_vectors_published = getattr(feature_manager, "feature_vectors_published", None)
            option_contracts_received = getattr(feature_manager, "option_contracts_received", None)

        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "counters": {
                "option_contracts_received": option_contracts_received,
                "feature_vectors_created": feature_vectors_created,
                "feature_vectors_published": feature_vectors_published,
                "scanner_events_received": layer5_received,
                "candidates": layer5_candidates_published,
            },
        }
    except Exception as exc:
        logger.exception("debug runtime failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/scanner-event-history")
def debug_scanner_event_history() -> dict[str, Any]:
    """Phase-1: rolling in-memory scanner event history (last 5,000)."""
    try:
        scanner_manager = _get_scanner_manager()
        history = getattr(scanner_manager, "_scanner_event_history", None)
        if history is None:
            return {"status": "ok", "events": [], "maxlen": 0}
        return {"status": "ok", "events": list(history), "maxlen": getattr(history, "maxlen", 0)}
    except Exception as exc:
        logger.exception("debug scanner event history failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/database")
def debug_database() -> dict[str, Any]:
    """Expose runtime database schema diagnostics."""
    try:
        feature_service = _get_feature_service()
        if feature_service is None:
            return {"status": "ok", "message": "feature service not registered"}
        diagnostics_fn = getattr(feature_service, "get_database_diagnostics", None)
        if callable(diagnostics_fn):
            return diagnostics_fn()
        raise RuntimeError("FeatureEngineeringService does not provide get_database_diagnostics")
    except Exception as exc:
        logger.exception("debug database failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/pipeline-trace")
def debug_pipeline_trace() -> dict[str, Any]:
    """Run a deterministic mock pipeline once and return per-layer timing trace data."""
    try:
        return run_pipeline_trace({
            "symbol": "NIFTY",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        })
    except Exception as exc:
        logger.exception("debug pipeline trace failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@router.get("/debug/pipeline")
def debug_pipeline() -> dict[str, Any]:
    """
    Comprehensive diagnostic of the entire market data pipeline.
    Returns structured data about each stage of data flow from WebSocket
    through to API response for debugging and health monitoring.
    """
    try:
        market_feed = _get_runtime_market_feed()
        ws_status = market_feed.health_check()
        websocket_data = {
            "connected": ws_status.get("connection") == "CONNECTED",
            "ticks_per_second": ws_status.get("ticks_received", 0),
            "last_tick_seconds_ago": ws_status.get("last_tick_seconds", 999),
            "reconnect_count": ws_status.get("reconnects", 0),
        }

        index_count = 0
        option_count = 0
        future_count = 0
        for symbol in LIVE_QUOTES.keys():
            if isinstance(symbol, str):
                if symbol in ("NIFTY", "BANKNIFTY", "FINNIFTY"):
                    index_count += 1
                elif "CE" in symbol or "PE" in symbol:
                    option_count += 1
                elif "FUT" in symbol or symbol.endswith("FUT"):
                    future_count += 1

        market_state_data = {
            "total_symbols": len(LIVE_QUOTES),
            "index_symbols": index_count,
            "option_symbols": option_count,
            "future_symbols": future_count,
        }

        token_mapping_data = {
            "token_symbol_map_size": len(TOKEN_SYMBOL_MAP),
            "nifty_token_mapped": 256265 in TOKEN_SYMBOL_MAP,
            "banknifty_token_mapped": 260105 in TOKEN_SYMBOL_MAP,
        }

        analytics_data = {"option_symbols_found": 0, "missing_symbols": 0}
        option_chain_data: dict[str, Any] = {
            "active_expiry": None,
            "non_zero_ce": 0,
            "non_zero_pe": 0,
            "total_strikes": 0,
        }
        try:
            option_chain_mgr = deps.get_option_chain_manager()
            if option_chain_mgr is not None:
                analytics_srv = getattr(option_chain_mgr, "analytics_service", None)
                if analytics_srv is not None:
                    cache = getattr(analytics_srv, "option_chain_cache", {})
                    analytics_data["option_symbols_found"] = len(cache)
                    # Populate option_chain_data from the NIFTY cache entry
                    nifty_snapshot = cache.get("NIFTY", {})
                    if nifty_snapshot:
                        active_expiry = nifty_snapshot.get("expiry")
                        if active_expiry:
                            option_chain_data["active_expiry"] = str(active_expiry)
                        chain = nifty_snapshot.get("chain", [])
                        if chain:
                            option_chain_data["total_strikes"] = len(chain)
                            non_zero_ce = sum(
                                1 for row in chain
                                if float(row.get("ce_ltp", 0) or 0) > 0
                            )
                            non_zero_pe = sum(
                                1 for row in chain
                                if float(row.get("pe_ltp", 0) or 0) > 0
                            )
                            option_chain_data["non_zero_ce"] = non_zero_ce
                            option_chain_data["non_zero_pe"] = non_zero_pe
        except Exception:
            logger.exception("P3-1: suppressed exception in debug_router.py:696 function=<module>")

        api_data: dict[str, Any] = {"dashboard_nifty_spot": None, "dashboard_banknifty_spot": None}
        try:
            from backend_v2.layer1_market.market_status_service import market_status_service
            status = market_status_service.get_market_status()
            api_data["dashboard_nifty_spot"] = status.get("nifty")
            api_data["dashboard_banknifty_spot"] = status.get("banknifty")
        except Exception:
            logger.exception("P3-1: suppressed exception in debug_router.py:705 function=<module>")

        pipeline_health = "HEALTHY"
        if websocket_data["ticks_per_second"] == 0:
            pipeline_health = "DISCONNECTED"
        elif market_state_data["total_symbols"] == 0:
            pipeline_health = "NO_DATA"
        elif api_data["dashboard_nifty_spot"] == 0:
            pipeline_health = "DEGRADED"

        return {
            "status": "ok",
            "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
            "pipeline_health": pipeline_health,
            "websocket": websocket_data,
            "market_state": market_state_data,
            "token_mapping": token_mapping_data,
            "analytics": analytics_data,
            "option_chain": option_chain_data,
            "api": api_data,
        }
    except Exception as exc:
        logger.exception("debug pipeline failed")
        raise HTTPException(status_code=500, detail=str(exc)) from exc
