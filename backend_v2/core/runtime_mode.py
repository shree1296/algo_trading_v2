"""Runtime mode configuration for backend_v2.

Determines which runtime layers/services are ENABLED for a given mode.

Architecture principle:
  - LIVE_TRADING is the production mode. Only the critical trading path is
    instantiated and started. Non-trading layers (research, learning,
    promotion, backtesting, replay, pattern discovery, etc.) are NOT
    instantiated at all: they do not allocate memory, subscribe to the
    EventBus, create timers, spawn threads, or open WebSockets.
  - Other modes (POST_MARKET, RESEARCH, BACKTEST, MAINTENANCE) enable the
    relevant additional layers for their specific purpose.

Constraints:
  - We never change business logic or AI algorithms.
  - We never delete code. We gate via runtime mode so services remain
    importable and can be enabled in the appropriate mode.
"""

from __future__ import annotations

import os
from enum import Enum
from typing import Any


class RuntimeMode(str, Enum):
    """Supported runtime modes for the platform."""

    LIVE_TRADING = "LIVE_TRADING"
    POST_MARKET = "POST_MARKET"
    RESEARCH = "RESEARCH"
    BACKTEST = "BACKTEST"
    MAINTENANCE = "MAINTENANCE"


# All valid runtime modes.
ALL_RUNTIME_MODES: set[str] = {mode.value for mode in RuntimeMode}

# Default mode when not configured.
DEFAULT_RUNTIME_MODE = RuntimeMode.LIVE_TRADING.value


def _normalize_mode(value: str | None) -> str:
    """Normalize a raw runtime mode string to a valid RuntimeMode."""
    if not value:
        return DEFAULT_RUNTIME_MODE
    normalized = value.strip().upper()
    if normalized in ALL_RUNTIME_MODES:
        return normalized
    # Fall back to LIVE_TRADING for unknown values.
    return DEFAULT_RUNTIME_MODE


def get_runtime_mode() -> str:
    """Return the currently configured runtime mode (from env RUNTIME_MODE)."""
    return _normalize_mode(os.getenv("RUNTIME_MODE"))


def set_runtime_mode(mode: str) -> str:
    """Set the runtime mode via env var (for tests / runtime switching)."""
    normalized = _normalize_mode(mode)
    os.environ["RUNTIME_MODE"] = normalized
    return normalized


def is_live_trading() -> bool:
    """Return True if the current runtime mode is LIVE_TRADING."""
    return get_runtime_mode() == RuntimeMode.LIVE_TRADING.value


# ──────────────────────────────────────────────────────────────────
# Layer enablement matrix
# ──────────────────────────────────────────────────────────────────

# Layers that are ALWAYS part of the core trading path.
# These are the layers required for live decision making and execution.
_CORE_TRADING_LAYERS: set[str] = {
    "layer0",          # guard / infra
    "layer0_system",   # storage lifecycle
    "layer1_market",   # market feed, cache, subscription manager
    "layer2_runtime",  # runtime manager, scheduler, heartbeat, service monitor
    "layer3_optionchain",  # option chain intelligence
    "layer4_features",     # feature engineering
    "layer5_scanners",     # scanner
    "layer6_probability",  # probability engine
    "layer7_signals",      # signal engine
    "layer8_risk",         # risk engine
    "layer9_execution",    # execution engine
    "layer10_outcomes",    # outcome tracking (needed for risk/execution loop)
    "layer18_portfolio",   # portfolio intelligence (Trading Cockpit consumer)
    "layer19_capital",     # capital allocation
    "layer23_monitoring",  # health monitoring
}

# Post-market / offline processing layers.
_POST_MARKET_LAYERS: set[str] = {
    "layer11_analytics",
    "layer12_patterns",
    "layer13_library",
    "layer14_learning",
    "layer15_governance",
    "layer16_explainability",
    "layer17_strategy",
    "layer20_market_memory",
    "layer21_research",
    "layer22_promotion",
}

# Research-focused layers.
_RESEARCH_LAYERS: set[str] = {
    "layer11_analytics",
    "layer12_patterns",
    "layer13_library",
    "layer14_learning",
    "layer15_governance",
    "layer16_explainability",
    "layer20_market_memory",
    "layer21_research",
}

# Backtest-focused layers.
_BACKTEST_LAYERS: set[str] = {
    "layer11_analytics",
    "layer12_patterns",
    "layer13_library",
    "layer14_learning",
    "layer15_governance",
    "layer16_explainability",
    "layer17_strategy",
    "layer20_market_memory",
    "layer21_research",
    "layer22_promotion",
}

# Maintenance: keep everything minimal (core + monitoring).
_MAINTENANCE_LAYERS: set[str] = {
    "layer0",
    "layer0_system",
    "layer1_market",
    "layer2_runtime",
    "layer23_monitoring",
}


# Map of runtime mode -> enabled layers.
MODE_ENABLED_LAYERS: dict[str, set[str]] = {
    RuntimeMode.LIVE_TRADING.value: _CORE_TRADING_LAYERS,
    RuntimeMode.POST_MARKET.value: _CORE_TRADING_LAYERS | _POST_MARKET_LAYERS,
    RuntimeMode.RESEARCH.value: _CORE_TRADING_LAYERS | _RESEARCH_LAYERS,
    RuntimeMode.BACKTEST.value: _CORE_TRADING_LAYERS | _BACKTEST_LAYERS,
    RuntimeMode.MAINTENANCE.value: _MAINTENANCE_LAYERS,
}


def is_layer_enabled(layer_name: str) -> bool:
    """Return whether a layer is enabled in the current runtime mode."""
    return layer_name in MODE_ENABLED_LAYERS.get(get_runtime_mode(), _CORE_TRADING_LAYERS)


def enabled_layers() -> set[str]:
    """Return the set of enabled layers for the current runtime mode."""
    return set(MODE_ENABLED_LAYERS.get(get_runtime_mode(), _CORE_TRADING_LAYERS))


def layer_id_to_name(layer_id: str) -> str:
    """Map a layer init id (e.g., '_layer12_initialized') to a layer name."""
    if layer_id.startswith("_") and layer_id.endswith("_initialized"):
        return layer_id[1:-len("_initialized")]
    return layer_id


# ──────────────────────────────────────────────────────────────────
# Scheduler job enablement
# ──────────────────────────────────────────────────────────────────

# Scheduler jobs that belong to the shadow/research/learning pipeline.
# These are NOT run in LIVE_TRADING mode.
_SHADOW_JOBS: set[str] = {
    "shadow_prediction_creation",
    "shadow_evaluation",
    "shadow_learning_queue",
    "shadow_daily_report",
    "shadow_research_queue",
    "shadow_promotion_queue",
    "shadow_monitoring_queue",
}

# Jobs that are part of the core live trading schedule.
_CORE_JOBS: set[str] = {
    "market_open",
    "prediction_cycle",
    "option_chain_refresh",
    "feature_refresh",
    "scanner_cycle",
    "probability_cycle",
    "signal_cycle",
    "risk_cycle",
    "execution_cycle",
    "portfolio_refresh",
    "capital_refresh",
    "monitoring_refresh",
    "market_snapshot",
    "market_close",
    "end_of_day",
}


def is_scheduler_job_enabled(job_name: str) -> bool:
    """Return whether a scheduler job is enabled in the current runtime mode."""
    mode = get_runtime_mode()
    if mode == RuntimeMode.LIVE_TRADING.value:
        return job_name not in _SHADOW_JOBS
    return True


# ──────────────────────────────────────────────────────────────────
# Runtime singleton registry (Phase 11)
# ──────────────────────────────────────────────────────────────────

# Canonical singleton keys that must be registered exactly once.
AUTHORITATIVE_SINGLETON_KEYS: set[str] = {
    "event_bus",
    "market_cache",
    "market_feed",
    "market_state",
    "live_quotes",
    "market_state_lock",
    "client_websocket",
    "subscription_manager",
    "option_chain_service",
    "runtime_state",
    "scheduler",
    "service_monitor",
    "heartbeat",
    "runtime_manager",
    "opportunities_service",
    "portfolio_service",
    "learning_service",
    "current_decision_service",
    "dashboard_header_service",
}


def runtime_mode_metadata() -> dict[str, Any]:
    """Return runtime-mode metadata for observability / reports."""
    return {
        "mode": get_runtime_mode(),
        "is_live_trading": is_live_trading(),
        "enabled_layers": sorted(enabled_layers()),
        "disabled_layers": sorted(
            # All known layer names (based on the layer directories).
            {
                "layer1_market",
                "layer2_runtime",
                "layer3_optionchain",
                "layer4_features",
                "layer5_scanners",
                "layer6_probability",
                "layer7_signals",
                "layer8_risk",
                "layer9_execution",
                "layer10_outcomes",
                "layer11_analytics",
                "layer12_patterns",
                "layer13_library",
                "layer14_learning",
                "layer15_governance",
                "layer16_explainability",
                "layer17_strategy",
                "layer18_portfolio",
                "layer19_capital",
                "layer20_market_memory",
                "layer21_research",
                "layer22_promotion",
                "layer23_monitoring",
            }
            - enabled_layers()
        ),
    }
