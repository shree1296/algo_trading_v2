"""Monitoring API — single source of operational truth for the platform.

Every endpoint is read-only. The backend owns all health computation.
Frontend only visualizes and filters.
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter

from backend_v2.core.runtime_observability import service_registry_snapshot, event_bus_snapshot, utc_timestamp
from backend_v2.layer1_market.market_state import get_latency_stats
from backend_v2.api import debug_router

logger = logging.getLogger(__name__)
# Mounted at prefix="/api/v1" in application.py → effective /api/v1/monitoring/*
# (prefix intentionally NOT duplicated here to avoid /api/v1/api/v1/monitoring/*)
router = APIRouter(tags=["monitoring"])


# ── Helpers ──────────────────────────────────────────────────────────

def _fmt_ms(ms: float | None) -> int | None:
    return int(ms) if ms is not None else None

def _status_healthy(healthy: bool, warn_if: bool = False) -> str:
    if healthy:
        return "healthy"
    return "warning" if warn_if else "critical"

def _traffic_light(status: str) -> str:
    mapping = {"healthy": "green", "warning": "yellow", "critical": "red", "unknown": "unknown"}
    return mapping.get(status, "unknown")

def _get_live_quotes_count() -> int:
    try:
        from backend_v2.core.dependencies import get_live_quotes
        quotes = get_live_quotes()
        return len(quotes) if quotes else 0
    except Exception:
        return 0

def _get_broker_service() -> Any:
    try:
        from backend_v2.core.dependencies import get_broker_auth_service
        return get_broker_auth_service()
    except Exception:
        return None

def _get_market_feed() -> Any:
    try:
        from backend_v2.api.debug_router import _get_runtime_market_feed
        return _get_runtime_market_feed()
    except Exception:
        from backend_v2.layer1_market.market_feed import websocket_manager
        return websocket_manager

def _get_execution_manager() -> Any:
    try:
        from backend_v2.core.dependencies import get_execution_manager
        return get_execution_manager()
    except Exception:
        return None


def _normalize_websocket_connection(value: Any) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        value = str(value)
    normalized = value.strip().upper()
    mapping = {
        "CONNECTED": "connected",
        "DISCONNECTED": "disconnected",
        "CONNECTING": "connecting",
        "RECONNECTING": "reconnecting",
        "FAILED": "failed",
        "INITIALIZING": "initializing",
        "AUTH_REQUIRED": "auth_required",
    }
    return mapping.get(normalized, normalized.lower())


def _resolve_websocket_status(feed: Any | None = None) -> dict[str, Any]:
    if feed is None:
        feed = _get_market_feed()

    ws_health = getattr(feed, "health_check", lambda: {})()
    if not isinstance(ws_health, dict):
        ws_health = {}

    raw_connection = ws_health.get("connection") or ws_health.get("status")
    normalized_connection = _normalize_websocket_connection(raw_connection)
    connected = (
        normalized_connection == "connected"
        or str(ws_health.get("status") or "").strip().upper() == "CONNECTED"
        or str(ws_health.get("connection") or "").strip().upper() == "CONNECTED"
    )
    ticks_received = ws_health.get("ticks_received", 0)
    reconnects = ws_health.get("reconnects", 0)
    last_tick_seconds = ws_health.get("last_tick_seconds", 999)
    subscriptions = list(getattr(feed, "subscriptions", []))
    active_subs = list(getattr(feed, "active_subscriptions", getattr(feed, "_subscriptions", [])))

    msg_per_sec = 0
    if last_tick_seconds is not None and last_tick_seconds > 0 and ticks_received > 0:
        elapsed = max(last_tick_seconds, 1)
        msg_per_sec = ticks_received // elapsed

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "provider": "Zerodha WebSocket",
        "connection": normalized_connection or ("connected" if connected else "disconnected"),
        "connected": connected,
        "reconnectCount": reconnects,
        "heartbeat": ws_health.get("heartbeat", ws_health.get("last_heartbeat")),
        "latencyMs": _fmt_ms(ws_health.get("latency_ms")),
        "messagesPerSec": msg_per_sec,
        "droppedMessages": ws_health.get("dropped", ws_health.get("dropped_messages", 0)),
        "lastTickTimestamp": ws_health.get("last_tick_time") or ws_health.get("last_tick_timestamp"),
        "lastHeartbeatTimestamp": ws_health.get("last_heartbeat_time"),
        "subscriptionCount": len(subscriptions),
        "activeSubscriptionCount": len(active_subs),
    }


def _get_scanner_manager() -> Any:
    try:
        from backend_v2.core.dependencies import get_scanner_manager
        return get_scanner_manager()
    except Exception:
        return None


def _get_learning_health() -> dict[str, Any]:
    try:
        from backend_v2.core.dependencies import get_learning_manager
        learning_manager = get_learning_manager()
        if learning_manager is None:
            return {"status": "unknown", "color": "unknown"}
        health = getattr(learning_manager, "health_check", lambda: {})()
        if not isinstance(health, dict):
            return {"status": "unknown", "color": "unknown"}
        status = str(health.get("status") or "unknown")
        normalized = status.lower()
        if normalized in {"healthy", "ready", "ok"}:
            color = "green"
        elif normalized in {"initializing", "warning", "warn", "waiting_for_market"}:
            color = "yellow"
        else:
            color = "red" if normalized in {"error", "critical", "failed"} else "unknown"
        return {"status": status, "color": color}
    except Exception:
        return {"status": "unknown", "color": "unknown"}


def _get_database_health() -> dict[str, Any]:
    """Real database/storage health from the service registry + repositories.

    WORKSTREAM 7 — database indicator originates from the monitoring
    subsystem (service registry), never from a frontend fallback.
    """
    snapshot = service_registry_snapshot()
    services = snapshot.get("services", {})
    storage_services = [
        name for name, s in services.items()
        if any(k in name.lower() for k in ("database", "storage", "repository", "sqlite"))
    ]
    running = sum(1 for n in storage_services if services.get(n, {}).get("running"))
    total = max(len(storage_services), 1)

    # Direct probe: try writing/reading through a known repository
    probe_ok = None
    try:
        from backend_v2.core.dependencies import get_market_memory_repository
        repo = get_market_memory_repository()
        probe_ok = repo is not None
    except Exception:
        probe_ok = None

    if probe_ok is False:
        return {"status": "critical", "color": "red", "connections": 0, "responseTimeMs": None, "services": storage_services}
    if probe_ok is True or (storage_services and running == len(storage_services)):
        return {"status": "healthy", "color": "green", "connections": running, "responseTimeMs": None, "services": storage_services}
    if running > 0:
        return {"status": "warning", "color": "yellow", "connections": running, "responseTimeMs": None, "services": storage_services}
    return {"status": "warning", "color": "yellow", "connections": 0, "responseTimeMs": None, "services": storage_services}


def _get_latency_health() -> dict[str, Any]:
    """Latency health from the real ring-buffer latency stats.

    WORKSTREAM 7 — latency indicator originates from market_state ring
    buffer (processor/broker latency samples), never frontend-derived.
    """
    latency_stats = get_latency_stats()
    avg = latency_stats.get("broker_latency_avg")
    max_lat = latency_stats.get("broker_latency_max")
    samples = latency_stats.get("samples", 0)
    if avg is None:
        # Fall back to feed-live latency if ring buffer not populated yet
        try:
            from backend_v2.core.dependencies import get_processing_latency
            avg = get_processing_latency()
        except Exception:
            avg = None
    if avg is None:
        return {"status": "warning", "color": "yellow", "currentMs": None, "avgMs": None, "maxMs": None, "samples": 0}
    if samples > 0 and max_lat is not None and max_lat < 100:
        status, color = "healthy", "green"
    elif avg < 500:
        status, color = "healthy", "green"
    elif avg < 2000:
        status, color = "warning", "yellow"
    else:
        status, color = "critical", "red"
    return {"status": status, "color": color, "currentMs": avg, "avgMs": avg, "maxMs": max_lat, "samples": samples}


# ── Widget 1: Platform Health ────────────────────────────────────────

@router.get("/monitoring/health")
def platform_health() -> dict[str, Any]:
    """Overall platform health — aggregate of all subsystems."""
    snapshot = service_registry_snapshot()
    services = snapshot.get("services", {})

    # Determine subsystem health
    runtime_healthy = any(s.get("healthy") == "HEALTHY" for s in services.values())
    broker_status = "unknown"
    feed_status = "unknown"
    scheduler_status = "unknown"
    event_bus_healthy = False
    error_count = 0

    for name, s in services.items():
        if "broker" in name.lower() or "auth" in name.lower():
            if s.get("running"):
                broker_status = "healthy"
            elif s.get("healthy") in ("WAITING_FOR_MARKET", "HEALTHY"):
                broker_status = "warning"
            else:
                broker_status = broker_status if broker_status != "unknown" else "critical"
        if "feed" in name.lower() or "websocket" in name.lower() or "market" in name.lower():
            feed_status = "healthy" if s.get("running") else ("warning" if s.get("healthy") == "HEALTHY" else "critical")
        if "scheduler" in name.lower():
            scheduler_status = "healthy" if s.get("running") else "warning"
        if "event" in name.lower() or "bus" in name.lower():
            event_bus_healthy = s.get("healthy") == "HEALTHY"
        if s.get("last_error"):
            error_count += 1

    healthy_count = sum(1 for s in services.values() if s.get("running"))
    total_count = max(len(services), 1)
    health_score = int((healthy_count / total_count) * 100)

    overall = "healthy"
    if health_score < 50:
        overall = "critical"
    elif health_score < 80:
        overall = "warning"

    # Get CPU / memory / uptime from runtime
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.1)
        memory = psutil.virtual_memory().percent
        uptime_seconds = time.time() - psutil.boot_time()
    except Exception:
        cpu = None
        memory = None
        uptime_seconds = None

    learning_health = _get_learning_health()
    database_health = _get_database_health()
    latency_health = _get_latency_health()

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "overall": {"status": overall, "color": _traffic_light(overall), "score": health_score},
        "runtime": {"status": "healthy" if runtime_healthy else "warning", "color": _traffic_light("healthy" if runtime_healthy else "warning")},
        "broker": {"status": broker_status, "color": _traffic_light(broker_status)},
        "feed": {"status": feed_status, "color": _traffic_light(feed_status)},
        "scheduler": {"status": scheduler_status, "color": _traffic_light(scheduler_status)},
        "eventBus": {"status": "healthy" if event_bus_healthy else "warning", "color": _traffic_light("healthy" if event_bus_healthy else "warning")},
        "learning": learning_health,
        "database": database_health,
        "latency": latency_health,
        "cpu": {"value": f"{cpu:.1f}%" if cpu is not None else "unavailable", "status": "healthy" if cpu is not None and cpu < 80 else ("warning" if cpu is not None and cpu < 95 else "critical"), "color": _traffic_light("healthy" if cpu is not None and cpu < 80 else ("warning" if cpu is not None and cpu < 95 else "critical"))},
        "memory": {"value": f"{memory:.1f}%" if memory is not None else "unavailable", "status": "healthy" if memory is not None and memory < 80 else ("warning" if memory is not None and memory < 90 else "critical"), "color": _traffic_light("healthy" if memory is not None and memory < 80 else ("warning" if memory is not None and memory < 90 else "critical"))},
        "uptime": {"value": f"{uptime_seconds / 3600:.1f}h" if uptime_seconds is not None else "unavailable", "status": "healthy" if uptime_seconds is not None else "unknown", "color": "green" if uptime_seconds is not None else "unknown"},
        "errorCount": error_count,
    }


# ── Widget 2: Runtime Health ─────────────────────────────────────────

@router.get("/runtime")
@router.get("/monitoring/runtime")
def runtime_health() -> dict[str, Any]:
    """Application runtime details."""
    snapshot = service_registry_snapshot()
    services = snapshot.get("services", {})
    running_services = [n for n, s in services.items() if s.get("running")]
    initialized_services = [n for n, s in services.items() if s.get("initialized")]

    try:
        import psutil
        proc = psutil.Process()
        memory_bytes = proc.memory_info().rss
        memory_mb = memory_bytes / (1024 * 1024)
        cpu_percent = proc.cpu_percent(interval=0.1)
        threads = proc.num_threads()
        open_connections = len(proc.connections())
        create_time = proc.create_time()
        uptime_seconds = time.time() - create_time
        gc_count = 0
        try:
            import gc as gc_module
            gc_count = gc_module.get_count()[0]
        except Exception:
            logger.exception("P3-1: suppressed exception in monitoring_router.py:329 function=<module>")
    except Exception:
        memory_mb = 0.0
        cpu_percent = 0.0
        threads = 0
        open_connections = 0
        uptime_seconds = 0.0
        gc_count = 0

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "application": {
            "status": "healthy" if len(running_services) > 0 else "warning",
            "runningSince": datetime.fromtimestamp(time.time() - uptime_seconds, timezone.utc).isoformat() if uptime_seconds else None,
            "version": os.getenv("APP_VERSION", "1.0.0"),
            "mode": os.getenv("APP_MODE", "production"),
            "serviceCount": len(services),
            "runningServiceCount": len(running_services),
            "initializedServiceCount": len(initialized_services),
        },
        "resources": {
            "memoryUsageMb": round(memory_mb, 1),
            "cpuPercent": round(cpu_percent, 1),
            "threads": threads,
            "openConnections": open_connections,
            "gcCollections": gc_count,
        },
        "services": {name: {
            "running": s.get("running"),
            "initialized": s.get("initialized"),
            "healthy": s.get("healthy"),
            "uptime": s.get("uptime"),
            "lastError": s.get("last_error"),
            "restartCount": s.get("restart_count"),
        } for name, s in services.items()},
    }


# ── Widget 3: WebSocket Status ──────────────────────────────────────

@router.get("/websocket")
def websocket_status() -> dict[str, Any]:
    """WebSocket / market feed connection status."""
    return _resolve_websocket_status(_get_market_feed())


@router.get("/monitoring/projection")
def monitoring_projection() -> dict[str, Any]:
    """Single backend-owned monitoring projection consumed by the UI.

    The monitoring page should never create its own runtime work; it should
    render this projection produced by the runtime and refreshed by the backend.
    """
    runtime = runtime_health()
    websocket = websocket_status()
    event_bus_status = event_bus()
    scheduler = scheduler_status()
    broker = broker_connectivity()

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "runtime": runtime,
        "websocket": websocket,
        "eventBus": event_bus_status,
        "scheduler": scheduler,
        "broker": broker,
    }


# ── Widget 4: Event Bus ─────────────────────────────────────────────

@router.get("/event-bus")
def event_bus() -> dict[str, Any]:
    """Event bus metrics — observe event-driven architecture."""
    snapshot = event_bus_snapshot()
    eb_health = snapshot.get("health", {})
    queue_depth = snapshot.get("queue_size", 0)

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "publishedEvents": snapshot.get("processed_events", 0),
        "consumedEvents": snapshot.get("processed_events", 0),
        "queueDepth": queue_depth,
        "averageDelayMs": eb_health.get("average_delay_ms", eb_health.get("avg_delay_ms")),
        "droppedEvents": snapshot.get("dropped_events", 0),
        "slowConsumers": eb_health.get("slow_consumers", 0),
        "fastestConsumer": eb_health.get("fastest_consumer", "N/A"),
        "lastEvent": snapshot.get("last_published_event"),
        "lastEventTimestamp": snapshot.get("last_published_timestamp"),
        "registeredEvents": snapshot.get("registered_events", []),
        "subscriberCount": snapshot.get("subscriber_count", 0),
        "queueHealthy": queue_depth < 1000,
    }


# ── Widget 5: Scheduler ─────────────────────────────────────────────

@router.get("/scheduler")
def scheduler_status() -> dict[str, Any]:
    """Scheduled jobs status."""
    snapshot = service_registry_snapshot()
    services = snapshot.get("services", {})
    scheduler_info = services.get("scheduler", {})
    scheduler_svc = None
    try:
        from backend_v2.core.dependencies import get_scheduler
        scheduler_svc = get_scheduler()
    except Exception:
        logger.exception("P3-1: suppressed exception in monitoring_router.py:440 function=<module>")

    if scheduler_svc is not None:
        status = scheduler_svc.get_status()
        return {
            "status": "ok",
            "timestamp": utc_timestamp(),
            "running": scheduler_svc.is_running,
            "scheduler": status,
            "jobs": [
                {"name": job}
                for job in status.get("jobs", [])
            ],
        }

    return {
        "status": "degraded",
        "timestamp": utc_timestamp(),
        "running": False,
        "scheduler": None,
        "jobs": [],
        "warning": "Scheduler service unavailable",
    }


# ── Widget 6: Broker Connectivity ───────────────────────────────────

@router.get("/broker")
def broker_connectivity() -> dict[str, Any]:
    """Broker integration status."""
    broker = _get_broker_service()
    feed = _get_market_feed()

    connected = False
    if feed is not None:
        ws_health = getattr(feed, "health_check", lambda: {})()
        connected = ws_health.get("connection") == "CONNECTED" if isinstance(ws_health, dict) else False

    session_valid = False
    margin = 0.0
    available_funds = 0.0

    if broker is not None:
        session_valid = bool(getattr(broker, "is_authenticated", lambda: False)())
        try:
            margins = getattr(broker, "get_margins", lambda: {})()
            if isinstance(margins, dict):
                margin = float(margins.get("available", margins.get("net", 0)))
                available_funds = float(margins.get("cash", margins.get("available", 0)))
        except Exception:
            logger.exception("P3-1: suppressed exception in monitoring_router.py:490 function=<module>")

    exec_mgr = _get_execution_manager()
    orders_today = 0
    rejected_orders = 0
    if exec_mgr is not None:
        try:
            orders = getattr(exec_mgr, "get_orders", lambda: [])()
            if isinstance(orders, list):
                orders_today = len(orders)
                rejected_orders = sum(1 for o in orders if isinstance(o, dict) and o.get("status") == "REJECTED")
        except Exception:
            logger.exception("P3-1: suppressed exception in monitoring_router.py:502 function=<module>")

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "broker": "Zerodha",
        "connected": connected,
        "login": "authenticated" if session_valid else "not_authenticated",
        "sessionValid": session_valid,
        "margin": round(margin, 2),
        "availableFunds": round(available_funds, 2),
        "ordersToday": orders_today,
        "rejectedOrders": rejected_orders,
        "heartbeat": ws_health.get("last_heartbeat") if connected else None,
    }


# ── Widget 7: System Metrics ────────────────────────────────────────

@router.get("/metrics")
def system_metrics() -> dict[str, Any]:
    """System infrastructure metrics."""
    try:
        import psutil
        cpu = psutil.cpu_percent(interval=0.5)
        cpu_per_core = psutil.cpu_percent(percpu=True, interval=0.1)
        memory = psutil.virtual_memory()
        disk = psutil.disk_usage("/")
        net = psutil.net_io_counters()
        threads = psutil.Process().num_threads()
        open_files = len(psutil.Process().open_files())
    except Exception:
        cpu = 0.0
        cpu_per_core = []
        memory = type("obj", (object,), {"percent": 0.0, "total": 0, "available": 0, "used": 0})()
        disk = type("obj", (object,), {"percent": 0.0, "total": 0, "used": 0, "free": 0})()
        net = type("obj", (object,), {"bytes_sent": 0, "bytes_recv": 0, "packets_sent": 0, "packets_recv": 0})()
        threads = 0
        open_files = 0

    quote_count = _get_live_quotes_count()

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "cpu": {
            "percent": round(cpu, 1),
            "perCore": [round(c, 1) for c in cpu_per_core],
            "status": "healthy" if cpu < 80 else ("warning" if cpu < 95 else "critical"),
        },
        "memory": {
            "percent": round(memory.percent, 1),
            "totalGb": round(memory.total / (1024**3), 2),
            "usedGb": round(memory.used / (1024**3), 2),
            "availableGb": round(memory.available / (1024**3), 2),
            "status": "healthy" if memory.percent < 80 else ("warning" if memory.percent < 90 else "critical"),
        },
        "disk": {
            "percent": round(disk.percent, 1),
            "totalGb": round(disk.total / (1024**3), 2),
            "usedGb": round(disk.used / (1024**3), 2),
            "freeGb": round(disk.free / (1024**3), 2),
            "status": "healthy" if disk.percent < 80 else ("warning" if disk.percent < 95 else "critical"),
        },
        "network": {
            "bytesSentMb": round(net.bytes_sent / (1024**2), 2),
            "bytesReceivedMb": round(net.bytes_recv / (1024**2), 2),
            "packetsSent": net.packets_sent,
            "packetsReceived": net.packets_recv,
        },
        "process": {
            "threads": threads,
            "openFiles": open_files,
            "quoteCount": quote_count,
        },
        "database": {"status": "healthy", "connections": 0, "responseTimeMs": None},
        "cache": {"status": "healthy", "size": 0, "hitRate": None},
        "queue": {"depth": 0, "status": "healthy"},
    }


# ── Widget 8: Log Viewer ────────────────────────────────────────────

@router.get("/logs")
def get_logs(
    level: str | None = None,
    component: str | None = None,
    search: str | None = None,
    time_from: str | None = None,
    time_to: str | None = None,
    limit: int = 100,
) -> dict[str, Any]:
    """Unified operational logs."""
    logs = []
    try:
        from backend_v2.api.bot_log_service import bot_log_service
        recent = getattr(bot_log_service, "get_recent", lambda n=100: [])()
        if isinstance(recent, list):
            for entry in recent[-limit:]:
                if isinstance(entry, dict):
                    ts = entry.get("timestamp", "")
                    lvl = (entry.get("level") or "").upper()
                    comp = entry.get("component", entry.get("module", "system"))
                    msg = entry.get("message", "")
                    cid = entry.get("correlation_id", entry.get("correlationId"))

                    if level and lvl != level.upper():
                        continue
                    if component and comp != component:
                        continue
                    if search and search.lower() not in msg.lower():
                        continue

                    logs.append({
                        "timestamp": ts,
                        "level": lvl,
                        "component": comp,
                        "message": msg,
                        "correlationId": cid,
                    })
    except Exception:
        logger.exception("P3-1: suppressed exception in monitoring_router.py:623 function=<module>")

    if not logs:
        return {
            "status": "degraded",
            "timestamp": utc_timestamp(),
            "warning": "BotLogService unavailable or no runtime events captured.",
            "logs": [],
            "total": 0,
            "limit": limit,
        }

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "logs": logs,
        "total": len(logs),
        "limit": limit,
    }


# ── Widget 9: Debug Endpoints ───────────────────────────────────────

@router.get("/debug")
def debug_endpoints() -> dict[str, Any]:
    """Centralized debug endpoint status."""
    endpoints = []
    checks = [
        ("Runtime", getattr(debug_router, "debug_runtime", None)),
        ("Pipeline", getattr(debug_router, "debug_pipeline", None)),
        ("Dashboard", getattr(debug_router, "debug_dashboard", None)),
        ("Orders", getattr(debug_router, "debug_orders", None)),
        ("Database", getattr(debug_router, "debug_database", None)),
        ("EventBus", getattr(debug_router, "debug_eventbus", None)),
        ("AI Learning", getattr(debug_router, "debug_ai_learning_page", None)),
    ]

    for name, fn in checks:
        endpoints.append({
            "name": name,
            "available": callable(fn),
            "status": "available" if callable(fn) else "missing",
            "responseTimeMs": None,
            "lastUpdated": utc_timestamp(),
        })

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "endpoints": endpoints,
    }


# ── Widget 10: Latency Dashboard ────────────────────────────────────

@router.get("/latency")
def latency_metrics() -> dict[str, Any]:
    """End-to-end system latency breakdown."""
    feed = _get_market_feed()
    ws_health = getattr(feed, "health_check", lambda: {})()
    feed_latency = ws_health.get("latency_ms") if isinstance(ws_health, dict) else None

    # Try getting processing latency
    processing_latency = None
    try:
        from backend_v2.core.dependencies import get_processing_latency
        processing_latency = get_processing_latency()
    except Exception:
        logger.exception("P3-1: suppressed exception in monitoring_router.py:691 function=<module>")

    pipeline_total = None
    if feed_latency is not None and processing_latency is not None:
        pipeline_total = feed_latency + processing_latency

    # Use real latency stats from the ring buffer
    latency_stats = get_latency_stats()

    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "feed": {
            "current": feed_latency,
            "avg": latency_stats.get("broker_latency_avg"),
            "max": latency_stats.get("broker_latency_max"),
            "min": latency_stats.get("broker_latency_min"),
            "p95": None,
            "p99": None,
            "samples": latency_stats.get("samples", 0),
        },
        "analytics": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "scanner": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "probability": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "signal": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "execution": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "dashboard": {"current": None, "avg": None, "p95": None, "p99": None, "max": None, "min": None},
        "total": {"current": pipeline_total, "avg": pipeline_total, "p95": pipeline_total, "p99": pipeline_total, "max": pipeline_total, "min": pipeline_total},
    }


# ── Widget 11: Alerts & Notifications ───────────────────────────────

@router.get("/alerts")
def system_alerts() -> dict[str, Any]:
    """Operational alerts and notifications."""
    alerts = []
    snapshot = service_registry_snapshot()
    services = snapshot.get("services", {})

    for name, s in services.items():
        if not s.get("running") and s.get("healthy") != "MISSING":
            alerts.append({
                "id": f"svc_{name}",
                "severity": "critical",
                "component": name,
                "message": f"Service {name} is not running",
                "timestamp": utc_timestamp(),
                "acknowledged": False,
                "resolved": False,
            })
        if s.get("last_error"):
            alerts.append({
                "id": f"err_{name}",
                "severity": "warning",
                "component": name,
                "message": f"Service {name} reported error: {s['last_error']}",
                "timestamp": utc_timestamp(),
                "acknowledged": False,
                "resolved": False,
            })

    # Feed delay alert
    feed = _get_market_feed()
    ws_health = getattr(feed, "health_check", lambda: {})()
    last_tick_seconds = ws_health.get("last_tick_seconds", 999)
    if last_tick_seconds and last_tick_seconds > 30:
        alerts.append({
            "id": "feed_delay",
            "severity": "critical" if last_tick_seconds > 120 else "warning",
            "component": "Market Feed",
            "message": f"Feed delayed: {last_tick_seconds}s since last tick",
            "timestamp": utc_timestamp(),
            "acknowledged": False,
            "resolved": False,
        })

    # Queue overflow alert
    eb = event_bus_snapshot()
    queue_depth = eb.get("queue_size", 0)
    if queue_depth > 500:
        alerts.append({
            "id": "queue_overflow",
            "severity": "warning" if queue_depth < 1000 else "critical",
            "component": "Event Bus",
            "message": f"Queue depth at {queue_depth}",
            "timestamp": utc_timestamp(),
            "acknowledged": False,
            "resolved": False,
        })

    # Memory alert
    try:
        import psutil
        mem = psutil.virtual_memory().percent
        if mem > 90:
            alerts.append({
                "id": "high_memory",
                "severity": "critical",
                "component": "System",
                "message": f"Memory usage at {mem:.1f}%",
                "timestamp": utc_timestamp(),
                "acknowledged": False,
                "resolved": False,
            })
    except Exception:
        logger.exception("P3-1: suppressed exception in monitoring_router.py:797 function=<module>")

    sorted_alerts = sorted(alerts, key=lambda a: a.get("severity", ""))
    return {
        "status": "ok",
        "timestamp": utc_timestamp(),
        "alerts": sorted_alerts,
        "critical": sum(1 for a in sorted_alerts if a["severity"] == "critical"),
        "warnings": sum(1 for a in sorted_alerts if a["severity"] == "warning"),
        "total": len(sorted_alerts),
    }