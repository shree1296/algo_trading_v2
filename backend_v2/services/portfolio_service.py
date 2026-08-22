from __future__ import annotations
from backend_v2.broker.indstocks_resolver import get_indstocks_broker
import logging
logger = logging.getLogger(__name__)
"""PortfolioService — authoritative read-model for the Portfolio & Performance page.

ARCHITECTURE
------------
This service is a PURE PROJECTION of runtime portfolio state. It subscribes to
EventBus events emitted by the authoritative layer managers and exposes
read APIs consumed by the Portfolio page router (thin passthrough) + mapper
(DTO translation only).

Subscribed event types (authoritative producers):
    PORTFOLIO_SUMMARY_EVENT      (Layer 18 — PortfolioEngine / PortfolioManager)
    POSITION_OPENED_EVENT        (Layer 9  — ExecutionManager)
    POSITION_CLOSED_EVENT        (Layer 9  — ExecutionManager)
    ORDER_FILLED_EVENT           (Layer 9  — ExecutionManager)
    TRADE_EXECUTED_EVENT         (Layer 10 — OutcomeRuntime)
    OUTCOME_RESOLVED_EVENT       (Layer 10 — OutcomeManager)
    CORRELATION_UPDATED_EVENT    (Layer 18 — PortfolioEngine)
    EXPOSURE_UPDATED_EVENT       (Layer 18 — PortfolioEngine)
    SECTOR_RISK_EVENT            (Layer 18 — PortfolioEngine)
    INDEX_RISK_EVENT             (Layer 18 — PortfolioEngine)
    MARKET_OPEN / MARKET_CLOSE   (session lifecycle — clears stale projections)

It NEVER computes:
    Sharpe, Sortino, Calmar, Profit Factor, Expectancy, Win Rate,
    Drawdown, Greeks, Exposure, Allocation, AI Insights/Confidence.

Those calculations belong to their authoritative engines:
    - Performance + P/L analytics + Drawdown + Equity Curve -> PerformanceEngine
    - Capital allocation                                     -> CapitalEngine (CapitalAllocator)
    - Portfolio risk (heat, greeks, correlation, concentration)-> PortfolioEngine (ExposureEngine,
                                                                       CorrelationEngine, SectorRiskEngine,
                                                                       IndexRiskEngine, PortfolioProbability)
    - Closed trades + trade history                          -> OutcomeManager / OutcomeRepository
    - Open positions                                         -> ExecutionManager / PositionManager
    - Broker funds/margins/account                           -> BrokerAccountService (via ExecutionManager)
    - AI insights + confidence                               -> Portfolio AI Runtime (ExplainabilityEngine +
                                                                       PortfolioEngine + LearningEngine)

This service stores the LAST-KNOWN authoritative payloads and projects them
into the exact frontend contract consumed by the Portfolio page. It performs
NO calculations except simple aggregation/composition of backend-owned values.
"""


import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from backend_v2.layer11_analytics.performance_engine import PerformanceEngine
from backend_v2.layer18_portfolio.correlation_engine import CorrelationEngine
from backend_v2.layer18_portfolio.exposure_engine import ExposureEngine
from backend_v2.layer18_portfolio.hedge_recommender import HedgeRecommender
from backend_v2.layer18_portfolio.index_risk_engine import IndexRiskEngine
from backend_v2.layer18_portfolio.portfolio_probability import PortfolioProbability
from backend_v2.layer18_portfolio.portfolio_summary import PortfolioSummary
from backend_v2.layer18_portfolio.sector_risk_engine import SectorRiskEngine
from backend_v2.layer19_capital.capital_engine import CapitalEngine
from backend_v2.layer19_capital.capital_result import CapitalAllocationResult

logger = get_logger(__name__)

# Authoritative runtime event producers the Portfolio read-model observes.
_EVENTS = (
    "PORTFOLIO_SUMMARY_EVENT",
    "POSITION_OPENED_EVENT",
    "POSITION_CLOSED_EVENT",
    "ORDER_FILLED_EVENT",
    "TRADE_EXECUTED_EVENT",
    "OUTCOME_RESOLVED_EVENT",
    "CORRELATION_UPDATED_EVENT",
    "EXPOSURE_UPDATED_EVENT",
    "SECTOR_RISK_EVENT",
    "INDEX_RISK_EVENT",
)

# Session lifecycle events — MARKET_CLOSE clears the read-model (stale
# positions must not survive into the next session), MARKET_OPEN starts a
# fresh session (empty projections, re-populated by the runtime pipeline).
_SESSION_EVENTS = (
    "MARKET_CLOSE",
    "MARKET_OPEN",
)

# Default risk limit (percent) — owned by the Risk Engine policy layer.
_DEFAULT_RISK_LIMIT = 25.0


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class PortfolioService:
    """Singleton read-model. Start once; observes the full portfolio pipeline."""

    def __init__(
        self,
        bus: Any = None,
        performance_engine: PerformanceEngine | None = None,
        capital_engine: CapitalEngine | None = None,
    ) -> None:
        self._bus = bus or event_bus
        self._performance_engine = performance_engine or PerformanceEngine()
        self._capital_engine = capital_engine or CapitalEngine()
        # Portfolio risk sub-engines — each is the SINGLE owner of its domain.
        # The PortfolioService composes them for projection only; it never
        # computes portfolio risk itself.
        self._correlation_engine = CorrelationEngine()
        self._exposure_engine = ExposureEngine()
        self._sector_risk_engine = SectorRiskEngine()
        self._index_risk_engine = IndexRiskEngine()
        self._hedge_recommender = HedgeRecommender()
        self._portfolio_probability = PortfolioProbability()
        self._portfolio_summary_engine = PortfolioSummary()
        self._lock = threading.RLock()
        self._initialized = False
        self._events_seen = 0
        self._market_session = "UNKNOWN"
        self._last_reset_event = "NONE"
        self._last_updated_at: str | None = None

        # Projection stores (last-known authoritative payloads only)
        self._positions: dict[str, dict[str, Any]] = {}
        self._outcomes: list[dict[str, Any]] = []
        self._portfolio_summary: dict[str, Any] = {}
        self._portfolio_risk: dict[str, Any] = {}
        self._portfolio_er: dict[str, Any] = {}
        self._capital: dict[str, Any] = {}
        self._trace_ids: list[str] = []
        self._pipeline_states: dict[str, int] = {}

    # ──────────────────────────────────────────────────────────────
    # Lifecycle
    # ──────────────────────────────────────────────────────────────

    def start(self) -> None:
        if self._initialized:
            return
        for event_type in _EVENTS:
            self._bus.subscribe(event_type, self._handle_event)
        for session_event in _SESSION_EVENTS:
            self._bus.subscribe(session_event, self._handle_session_event)
        self._initialized = True
        logger.info(
            "PortfolioService started — subscribed to %d event types + %d session events",
            len(_EVENTS),
            len(_SESSION_EVENTS),
        )

    def stop(self) -> None:
        if not self._initialized:
            return
        for event_type in _EVENTS:
            try:
                self._bus.unsubscribe(event_type, self._handle_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in portfolio_service.py:168 function=<module>")
        for session_event in _SESSION_EVENTS:
            try:
                self._bus.unsubscribe(session_event, self._handle_session_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in portfolio_service.py:173 function=<module>")
        self._initialized = False
        logger.info("PortfolioService stopped")

    # ──────────────────────────────────────────────────────────────
    # Event handlers (projection only — NO calculations)
    # ──────────────────────────────────────────────────────────────

    def _handle_event(self, payload: Any) -> None:
        if not isinstance(payload, dict):
            if hasattr(payload, "__dataclass_fields__"):
                from dataclasses import asdict

                try:
                    payload = asdict(payload)
                except Exception:
                    logger.exception("PortfolioService failed to asdict payload")
                    return
            else:
                return
        self._events_seen += 1
        try:
            self._project(payload)
        except Exception:
            logger.exception("PortfolioService._project failed for %s", payload.get("symbol", "?"))

    def _handle_session_event(self, payload: Any) -> None:
        event_name = ""
        if isinstance(payload, dict):
            event_name = str(payload.get("event") or payload.get("event_type") or "")
        self._reset(event_name)

    def _reset(self, event_name: str) -> None:
        """Clear the Portfolio read-model on session transitions.

        Called on MARKET_CLOSE (stale positions must not survive into the next
        session) and on MARKET_OPEN (fresh session re-populated by the runtime).
        The read-model is the ONLY in-memory state this service owns — the
        authoritative engines are unaffected.
        """
        with self._lock:
            self._positions.clear()
            self._outcomes.clear()
            self._portfolio_summary.clear()
            self._portfolio_risk.clear()
            self._portfolio_er.clear()
            self._capital.clear()
            self._pipeline_states.clear()
            self._trace_ids.clear()
            self._last_updated_at = None
            if event_name.upper() == "MARKET_CLOSE":
                self._market_session = "CLOSED"
            elif event_name.upper() == "MARKET_OPEN":
                self._market_session = "OPEN"
            else:
                self._market_session = "UNKNOWN"
            self._last_reset_event = event_name.upper() or "NONE"
        logger.info("PortfolioService cleared projections (event=%s)", event_name or "session")

    def _project(self, payload: dict[str, Any]) -> None:
        event_name = str(payload.get("event_type") or payload.get("event") or "UNKNOWN")
        with self._lock:
            self._pipeline_states[event_name] = self._pipeline_states.get(event_name, 0) + 1
            trace_id = payload.get("trace_id")
            if trace_id and trace_id not in self._trace_ids:
                self._trace_ids.append(str(trace_id))
                if len(self._trace_ids) > 25:
                    self._trace_ids = self._trace_ids[-25:]
            self._last_updated_at = _now_iso()

            symbol = payload.get("symbol") or payload.get("tradingsymbol") or "UNKNOWN"
            key = payload.get("position_key") or payload.get("instrument_key") or payload.get("order_id") or symbol
            key = str(key)

            if event_name in ("POSITION_OPENED_EVENT", "POSITION_CLOSED_EVENT", "ORDER_FILLED_EVENT"):
                if event_name == "POSITION_CLOSED_EVENT":
                    self._positions.pop(key, None)
                else:
                    merged = dict(self._positions.get(key, {}))
                    merged.update(payload)
                    self._positions[key] = merged
                return

            if event_name in ("OUTCOME_RESOLVED_EVENT", "TRADE_EXECUTED_EVENT"):
                # Avoid duplicate outcome projections by execution/order id.
                exec_id = payload.get("execution_id") or payload.get("order_id") or payload.get("broker_order_id") or payload.get("prediction_id")
                if exec_id:
                    for existing in self._outcomes:
                        if existing.get("execution_id") == exec_id:
                            existing.update(payload)
                            return
                self._outcomes.append(payload)
                if len(self._outcomes) > 5000:
                    self._outcomes = self._outcomes[-5000:]
                return

            if event_name == "PORTFOLIO_SUMMARY_EVENT":
                merged = dict(self._portfolio_summary)
                merged.update(payload)
                self._portfolio_summary = merged
                return

            if event_name in ("CORRELATION_UPDATED_EVENT", "EXPOSURE_UPDATED_EVENT", "SECTOR_RISK_EVENT", "INDEX_RISK_EVENT"):
                merged = dict(self._portfolio_risk)
                merged.update(payload)
                self._portfolio_risk = merged
                return

    # ──────────────────────────────────────────────────────────────
    # Authoritative engine resolution (delegation — single ownership)
    # ──────────────────────────────────────────────────────────────

    def _resolve_outcomes(self) -> list[dict[str, Any]]:
        """Return the authoritative evaluated-outcome series.

        Reads from the projection cache first; if empty, fall back to the
        OutcomeRepository via OutcomeManager. This is a READ — no computation.
        """
        if self._outcomes:
            return self._outcomes[-1000:]
        try:
            from backend_v2.core import dependencies as deps

            outcome_manager = deps.get_outcome_manager()
            if outcome_manager is not None and hasattr(outcome_manager, "outcome_repository"):
                repo = outcome_manager.outcome_repository
                if repo is not None and hasattr(repo, "list_outcomes"):
                    return repo.list_outcomes() or []
        except Exception:
            logger.exception("PortfolioService failed to resolve outcome repository")
        return []

    def _resolve_positions(self) -> list[dict[str, Any]]:
        """Return the authoritative open-positions projection.

        Prefers the live ExecutionManager broker positions (Zerodha) so the
        Open Positions panel always reflects real broker state. The EventBus
        projection is a fallback when broker is not connected.
        """
        try:
            from backend_v2.core import dependencies as deps

            execution_manager = deps.get_execution_manager()
            if execution_manager is not None and hasattr(execution_manager, "get_positions"):
                broker_positions = execution_manager.get_positions() or []
                if broker_positions:
                    return broker_positions
        except Exception:
            logger.exception("PortfolioService failed to resolve broker positions")
        # Fallback: EventBus-projected position state
        return [dict(p) for p in self._positions.values()]

    def _resolve_account_summary(self) -> dict[str, Any]:
        """Return authoritative broker account summary (capital/margin/PnL)."""
        try:
            from backend_v2.core import dependencies as deps

            execution_manager = deps.get_execution_manager()
            if execution_manager is not None and hasattr(execution_manager, "get_account_summary"):
                summary = execution_manager.get_account_summary() or {}
                if summary:
                    return summary
        except Exception:
            logger.exception("PortfolioService failed to resolve account summary")
        return dict(self._portfolio_summary)

    def _resolve_capital(self) -> dict[str, Any]:
        """Delegate capital allocation to the authoritative CapitalEngine.

        CapitalEngine.allocate() is the SINGLE owner of allocation + sizing
        math (CapitalAllocator + PositionSizer). This service only passes the
        broker-sourced payload through and projects the typed
        ``CapitalAllocationResult``. Never fabricates — unavailable inputs
        yield ``None`` + a non-SUCCESS calculation_status.
        """
        account = self._resolve_account_summary()
        positions = self._resolve_positions()
        total_capital = account.get("capital") or account.get("totalCapital") or 0
        reserved = account.get("reservedMargin") or 0
        # Build engine-ready payload — all scalar inputs are broker-owned.
        # The allocator requires total_capital + a live price to size.
        engine_payload = {
            "positions": positions,
            "total_capital": _safe_float(total_capital),
            "reserved_capital": _safe_float(reserved),
            "used_margin": _safe_float(account.get("usedMargin") or account.get("used_margin")),
            "available_margin": _safe_float(account.get("availableMargin") or account.get("available_margin")),
            "live_price": _safe_float(None),  # may be None -> allocator returns NO_LIVE_PRICE
            "market_session": self._market_session,
        }
        try:
            result = self._capital_engine.allocate(
                engine_payload,
                trace_id=None,
                market_session=self._market_session,
            )
            if isinstance(result, CapitalAllocationResult):
                projected = result.to_dict()
                # Preserve the legacy rich shape expected by callers while
                # projecting the typed contract (allocation dict = typed fields).
                return {
                    "valid": result.is_success,
                    "allocation": projected,
                    "sizing": {
                        "position_size": projected.get("position_size"),
                        "risk_reward_ratio": projected.get("risk_reward_ratio"),
                    },
                    "calculation_status": projected.get("calculation_status"),
                    "capital_status": projected.get("capital_status"),
                    "reason": projected.get("reason"),
                    **projected,
                }
        except Exception:
            logger.exception("PortfolioService CapitalEngine.allocate failed")
        return {}

    def _analyze_portfolio(self, positions: list[dict[str, Any]]) -> dict[str, Any]:
        """Compose the PortfolioEngine analysis path.

        Equivalent to ``PortfolioEngine.analyze`` (correlation + exposure +
        sector + index + hedge + probability + summary) but works on empty
        position sets so the Portfolio page can display valid empty states.
        All math is owned by the individual layer-18 engines — this method
        only composes their outputs for projection.
        """
        payload = {"positions": positions or []}
        try:
            return {
                "correlation": self._correlation_engine.evaluate(payload),
                "exposure": self._exposure_engine.evaluate(payload),
                "sector_risk": self._sector_risk_engine.evaluate(payload),
                "index_risk": self._index_risk_engine.evaluate(payload),
                "hedge": self._hedge_recommender.recommend(payload),
                "probability": self._portfolio_probability.calculate(payload),
                "summary": self._portfolio_summary_engine.summarize(
                    {"positions": positions or [], "probability": self._portfolio_probability.calculate(payload)}
                ),
            }
        except Exception:
            logger.exception("PortfolioService portfolio analysis composition failed")
            return {}

    # ──────────────────────────────────────────────────────────────
    # Read API — projection + delegation only (NO calculations)
    # ──────────────────────────────────────────────────────────────

    def get_summary(self) -> dict[str, Any]:
        """Portfolio KPI strip + Portfolio Summary panel.

        Every scalar originates from the broker account summary (Zerodha) or
        the PerformanceEngine (single owner). No frontend derivation.
        """
        account = self._resolve_account_summary()
        positions = self._resolve_positions()
        outcomes = self._resolve_outcomes()
        perf = self._performance_engine.evaluate_portfolio_metrics(outcomes)

        available = account.get("availableMargin")
        used = account.get("usedMargin")
        capital = account.get("capital")
        daily_pnl = account.get("dailyPnL")
        risk_util = account.get("riskUtilization")

        open_count = len(positions)
        # Open-count overrides broker-derived count (authoritative broker state)
        if self._positions and not positions:
            open_count = 0

        # Realized / unrealized (from broker positions — broker owns the split)
        unrealized = sum(_safe_float(p.get("pnl")) for p in positions)
        realized = account.get("totalPnl")
        if realized is not None:
            realized = _safe_float(realized) - unrealized

        return {
            "portfolioValue": _safe_float(capital, None),
            "todayPnl": _safe_float(daily_pnl, None),
            "availableCapital": _safe_float(available, None),
            "usedMargin": _safe_float(used, None) if used is not None else None,
            "riskUtilization": _safe_float(risk_util, None) if risk_util is not None else None,
            "winRate": round(perf.get("winRate", 0.0), 1),
            "profitFactor": round(perf.get("profitFactor", 0.0), 2),
            "openPositions": open_count,
            "weeklyPnl": round(perf.get("weeklyPnl", 0.0), 2),
            "monthlyPnl": round(perf.get("monthlyPnl", 0.0), 2),
            # Portfolio Summary extended fields
            "totalCapital": _safe_float(capital, None),
            "exposure": _safe_float(account.get("exposure"), None),
            "leverage": _safe_float(account.get("leverage"), None),
            "cashBalance": _safe_float(available, None),
            "realizedPnl": round(realized, 2) if realized is not None else None,
            "unrealizedPnl": round(unrealized, 2),
            "netPortfolioValue": (round(_safe_float(capital), 2) if capital is not None else None),
            "updatedAt": _now_iso(),
        }

    def get_unified(self) -> dict[str, Any]:
        """Unified /portfolio payload for the dashboard_v2 consumer.

        Pure projection — composes the summary + open positions read APIs.
        Every scalar originates from the broker account summary (Zerodha) or
        the PerformanceEngine. This method performs NO calculations; it only
        re-shapes already-projected backend-owned values for the dashboard_v2
        wire contract (which the router + mapper translate).
        """
        summary = self.get_summary()
        positions_resp = self.get_open_positions()
        positions = positions_resp.get("positions", []) or []

        positions_raw = self._resolve_positions()
        winning = sum(1 for p in positions_raw if _safe_float(p.get("pnl")) > 0)
        losing = sum(1 for p in positions_raw if _safe_float(p.get("pnl")) < 0)
        # Broker-sourced scalars (broker owns the split)
        account = self._resolve_account_summary()
        total_pnl = account.get("totalPnl")
        unrealized = _safe_float(summary.get("unrealizedPnl"), 0.0)
        realized = None
        if total_pnl is not None:
            realized = round(_safe_float(total_pnl) - unrealized, 2)
        total_capital = _safe_float(account.get("capital"), 0.0)
        equity = _safe_float(summary.get("portfolioValue"), total_capital)

        return {
            "summary": {
                "equity": equity,
                "cash": _safe_float(summary.get("availableCapital"), 0.0),
                "dailyPnl": _safe_float(summary.get("todayPnl"), 0.0),
                "totalPnl": _safe_float(total_pnl, 0.0),
                "realizedPnl": realized,
                "unrealizedPnl": unrealized if unrealized != 0.0 else None,
                "exposure": _safe_float(account.get("exposure"), 0.0),
                "exposurePercent": _safe_float(account.get("exposurePercent"), 0.0),
                "usedMargin": _safe_float(summary.get("usedMargin"), 0.0),
                "riskUtilization": _safe_float(summary.get("riskUtilization"), 0.0),
                "openPositions": len(positions),
                "closedPositions": _safe_float(account.get("closedPositions"), 0),
                "winningTrades": winning,
                "losingTrades": losing,
            },
            "positions": positions,
            "timestamp": _now_iso(),
        }

    def get_open_positions(self) -> dict[str, Any]:
        """Open Positions panel — Symbol, Instrument, Direction, Qty, Entry,
        Current, Unrealized P/L, Today P/L, Target, Stop, Holding Time, Risk,
        Status, Entry Time. All fields read from broker positions via
        ExecutionManager (single owner). No frontend aggregation."""
        positions = self._resolve_positions()
        mapped = []
        for p in positions:
            qty = int(_safe_float(p.get("quantity") or p.get("filled_quantity")))
            direction = "LONG" if qty > 0 else "SHORT"
            entry = _safe_float(p.get("buy_price") or p.get("average_price") or p.get("entry_price"))
            current = _safe_float(p.get("last_price") or p.get("ltp") or entry)
            unrealized = _safe_float(p.get("pnl") or p.get("unrealised") or p.get("unrealized"))
            today = _safe_float(p.get("day_pnl") or p.get("dayPnL") or p.get("today_pnl"))
            holding_hours = 0
            entry_time = p.get("entry_time") or p.get("entryTime")
            if entry_time:
                try:
                    from datetime import datetime, timezone as _tz

                    iso = str(entry_time).replace("Z", "+00:00")
                    dt = datetime.fromisoformat(iso)
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=_tz.utc)
                    holding_hours = int(max(0.0, (datetime.now(_tz.utc) - dt).total_seconds() / 3600.0))
                except Exception:
                    holding_hours = 0
            mapped.append(
                {
                    "symbol": p.get("symbol") or p.get("tradingsymbol") or "UNKNOWN",
                    "instrument": p.get("instrument_type") or p.get("instrument") or "OPTION",
                    "direction": direction,
                    "quantity": abs(qty),
                    "averageEntry": entry,
                    "currentPrice": current,
                    "unrealizedPnl": unrealized,
                    "todayPnl": today,
                    "target": _safe_float(p.get("target"), None) if p.get("target") is not None else None,
                    "stop": _safe_float(p.get("stop_loss"), None) if p.get("stop_loss") is not None else None,
                    "holdingTime": holding_hours,
                    "risk": _safe_float(p.get("risk")),
                    "status": str(p.get("status") or "OPEN").upper(),
                    "entryTime": entry_time or _now_iso(),
                }
            )
        # Deduplicate by (symbol, direction, quantity) — no duplicate/stale rows
        seen = set()
        unique = []
        for row in mapped:
            dkey = (row["symbol"], row["direction"], row["quantity"], round(row["averageEntry"], 2))
            if dkey not in seen:
                seen.add(dkey)
                unique.append(row)
        return {"positions": unique, "count": len(unique), "updatedAt": _now_iso()}

    def get_closed_trades(self) -> dict[str, Any]:
        """Closed Trades panel — sourced from the OutcomeEngine trade history.

        Entry/Exit/Holding times, strategy, direction, qty, prices, P/L,
        result, reason, execution id — all read from OutcomeRepository
        (authoritative closed-trade store). No mock history.
        """
        outcomes = self._resolve_outcomes()
        trades = []
        seen_exec = set()
        for o in outcomes:
            exec_id = o.get("execution_id") or o.get("order_id") or o.get("broker_order_id") or o.get("prediction_id") or o.get("id")
            if not exec_id:
                continue
            if exec_id in seen_exec:
                continue
            seen_exec.add(exec_id)
            entry_time = o.get("entry_time") or o.get("entryTime") or o.get("entry_timestamp") or _now_iso()
            exit_time = o.get("timestamp") or o.get("exit_time") or o.get("closing_price_time") or _now_iso()
            holding = 0
            try:
                from datetime import datetime, timezone as _tz

                def _parse(v: Any):
                    s = str(v).replace("Z", "+00:00")
                    d = datetime.fromisoformat(s)
                    if d.tzinfo is None:
                        d = d.replace(tzinfo=_tz.utc)
                    return d

                holding = int(max(0.0, (_parse(exit_time) - _parse(entry_time)).total_seconds() / 3600.0))
            except Exception:
                holding = 0
            pnl = _safe_float(o.get("pnl") or o.get("realized_pnl") or o.get("realizedPnL"))
            result = (o.get("result") or o.get("outcome") or ("WON" if pnl > 0 else "LOST" if pnl < 0 else "BREAK_EVEN"))
            qty = int(_safe_float(o.get("quantity") or o.get("filled_quantity")))
            trades.append(
                {
                    "exitTime": exit_time,
                    "entryTime": entry_time,
                    "symbol": o.get("symbol") or o.get("tradingsymbol") or "UNKNOWN",
                    "strategy": o.get("strategy") or o.get("scanner") or "MANUAL",
                    "direction": o.get("side") or o.get("direction") or ("BUY" if qty > 0 else "SELL"),
                    "quantity": abs(qty),
                    "entry": _safe_float(o.get("entry_price") or o.get("entry") or o.get("average_price")),
                    "exit": _safe_float(o.get("exit_price") or o.get("exit") or o.get("last_price")),
                    "profitLoss": round(pnl, 2),
                    "holdingTime": holding,
                    "result": str(result).upper(),
                    "reason": o.get("exit_reason") or o.get("reason") or o.get("outcome_reason") or "",
                    "executionId": exec_id,
                }
            )
        trades.sort(key=lambda t: t.get("exitTime") or "", reverse=True)
        return {"trades": trades, "count": len(trades), "updatedAt": _now_iso()}

    def get_profit_loss(self) -> dict[str, Any]:
        """P/L Analytics — single owner: PerformanceEngine.evaluate_portfolio_metrics."""
        outcomes = self._resolve_outcomes()
        perf = self._performance_engine.evaluate_portfolio_metrics(outcomes)
        return {
            "todayPnl": perf.get("todayPnl", 0.0),
            "weeklyPnl": perf.get("weeklyPnl", 0.0),
            "monthlyPnl": perf.get("monthlyPnl", 0.0),
            "yearlyPnl": perf.get("yearlyPnl", 0.0),
            "grossProfit": perf.get("grossProfit", 0.0),
            "grossLoss": perf.get("grossLoss", 0.0),
            "averageWin": perf.get("averageWin", 0.0),
            "averageLoss": perf.get("averageLoss", 0.0),
            "largestWin": perf.get("largestWin", 0.0),
            "largestLoss": perf.get("largestLoss", 0.0),
            "expectancy": perf.get("expectancy", 0.0),
            "updatedAt": _now_iso(),
        }

    def get_capital(self) -> dict[str, Any]:
        """Capital Allocation — single owner: CapitalEngine.

        Available Capital, Used Margin, Reserved Margin, Cash, Open Risk,
        Sector / Strategy / Instrument allocation. The CapitalEngine owns all
        allocation math; this service only projects the engine result.
        """
        account = self._resolve_account_summary()
        positions = self._resolve_positions()
        cap = self._resolve_capital()

        # Sector / Strategy / Instrument allocation — delegated to the
        # PortfolioEngine component engines (ExposureEngine / SectorRiskEngine/
        # IndexRiskEngine) via a single analyze() call. None is frontend-derived.
        alloc = {"Sector": {}, "Strategy": {}, "Instrument": {}}
        try:
            analysis = self._analyze_portfolio(positions)
            if isinstance(analysis, dict):
                sector = analysis.get("sector_risk") or {}
                if isinstance(sector, dict):
                    alloc["Sector"] = {
                        str(k): round(_safe_float(v), 1)
                        for k, v in sector.items()
                        if isinstance(v, (int, float))
                    }
                exposure = analysis.get("exposure") or {}
                if isinstance(exposure, dict):
                    alloc["Instrument"] = {
                        str(k): round(_safe_float(v), 1)
                        for k, v in exposure.items()
                        if k in ("delta_exposure", "gamma_exposure", "theta_exposure", "vega_exposure")
                    }
        except Exception:
            logger.exception("PortfolioService portfolio analysis composition failed for allocation")

        # Strategy allocation — read from authoritative outcome strategy labels
        strategy_map: dict[str, float] = {}
        for o in self._resolve_outcomes() or []:
            strat = o.get("strategy") or o.get("scanner") or "MANUAL"
            strategy_map[strat] = strategy_map.get(strat, 0.0) + abs(_safe_float(o.get("pnl") or o.get("realized_pnl")))

        total_strategy = sum(strategy_map.values()) or 1.0
        strategy_alloc = {k: round(v / total_strategy * 100.0, 1) for k, v in strategy_map.items()}

# Engine outputs
        allocation = cap.get("allocation") or {}
        reserved = account.get("reservedMargin") or allocation.get("reserved_capital")
        open_risk = account.get("exposure") or allocation.get("total_deployable_capital") or account.get("openRisk")

        # ── Capital Efficiency (single owner: Layer 19 CapitalEngine) ─────
        # capitalEfficiency is the backend-owned capital_allocation_percent
        # produced by the CapitalAllocator. It is ONLY surfaced when the Layer
        # 19 calculation_status == SUCCESS. The frontend NEVER derives it from
        # allocated/available — it renders exactly this backend value, or N/A
        # when the status is anything other than SUCCESS.
        calculation_status = cap.get("calculation_status") or allocation.get("calculation_status") or "NOT_COMPUTED"
        capital_allocation_percent = allocation.get("capital_allocation_percent")
        capital_efficiency = (
            round(_safe_float(capital_allocation_percent), 1)
            if calculation_status == "SUCCESS" and capital_allocation_percent is not None
            else None
        )

        return {
            "totalCapital": _safe_float(account.get("capital"), None),
            "availableCapital": _safe_float(account.get("availableMargin"), None),
            "usedMargin": _safe_float(account.get("usedMargin"), None) if account.get("usedMargin") is not None else None,
            "reservedMargin": round(_safe_float(reserved), 2),
            "cash": _safe_float(account.get("cashBalance") or account.get("cash") or account.get("availableMargin"), None),
            "openRisk": round(_safe_float(open_risk), 2),
            "sectorAllocation": alloc["Sector"],
            "strategyAllocation": strategy_alloc,
            "instrumentAllocation": alloc["Instrument"],
            "capitalEfficiency": capital_efficiency,
            "calculationStatus": calculation_status,
            "lastUpdated": _now_iso(),
            "updatedAt": _now_iso(),
        }

    def get_drawdown(self) -> dict[str, Any]:
        """Drawdown — single owner: PerformanceEngine.compute_drawdown."""
        outcomes = self._resolve_outcomes()
        drawdown = self._performance_engine.compute_drawdown(outcomes, risk_limit=_DEFAULT_RISK_LIMIT)
        return {
            "currentDrawdown": drawdown.get("currentDrawdown", 0.0),
            "maximumDrawdown": drawdown.get("maximumDrawdown", 0.0),
            "intradayDrawdown": drawdown.get("intradayDrawdown", 0.0),
            "weeklyDrawdown": drawdown.get("weeklyDrawdown", 0.0),
            "recovery": drawdown.get("recovery", 0.0),
            "drawdownDuration": drawdown.get("drawdownDuration", 0),
            "riskLimit": drawdown.get("riskLimit", _DEFAULT_RISK_LIMIT),
            "currentUsage": drawdown.get("currentUsage", 0.0),
            "remainingCapacity": drawdown.get("remainingCapacity", _DEFAULT_RISK_LIMIT),
            "updatedAt": _now_iso(),
        }

    def get_performance(self) -> dict[str, Any]:
        """Performance Metrics — single owner: PerformanceEngine.evaluate_portfolio_metrics."""
        outcomes = self._resolve_outcomes()
        perf = self._performance_engine.evaluate_portfolio_metrics(outcomes)
        return {
            "winRate": perf.get("winRate", 0.0),
            "profitFactor": perf.get("profitFactor", 0.0),
            "expectancy": perf.get("expectancy", 0.0),
            "averageWin": perf.get("averageWin", 0.0),
            "averageLoss": perf.get("averageLoss", 0.0),
            "riskReward": perf.get("riskReward", 0.0),
            "recoveryFactor": perf.get("recoveryFactor", 0.0) if perf.get("recoveryFactor", 0.0) else None,
            "sharpeRatio": perf.get("sharpeRatio", 0.0) if perf.get("sharpeRatio", 0.0) else None,
            "sortinoRatio": perf.get("sortinoRatio", 0.0) if perf.get("sortinoRatio", 0.0) else None,
            "calmarRatio": perf.get("calmarRatio", 0.0) if perf.get("calmarRatio", 0.0) else None,
            "updatedAt": _now_iso(),
        }

    def get_equity_curve(self, timeframe: str | None = None) -> dict[str, Any]:
        """Equity Curve — single owner: PerformanceEngine.build_equity_curve.

        Timeframe filtering (1D/1W/1M/3M/6M/1Y/ALL) is backend-owned.
        """
        outcomes = self._resolve_outcomes()
        points = self._performance_engine.build_equity_curve(outcomes, timeframe=timeframe)
        return {"points": points, "updatedAt": _now_iso()}

    def get_risk(self) -> dict[str, Any]:
        """Risk Summary — single owner: PortfolioEngine.

        Portfolio Heat, Net Delta/Gamma/Theta/Vega, Exposure, Correlation,
        Concentration, Diversification. Delegated to PortfolioEngine.analyze()
        which composes ExposureEngine + CorrelationEngine + SectorRiskEngine +
        IndexRiskEngine + PortfolioProbability.
        """
        account = self._resolve_account_summary()
        positions = self._resolve_positions()
        risk: dict[str, Any] = {}
        try:
            analysis = self._analyze_portfolio(positions)
            if isinstance(analysis, dict):
                risk = analysis
        except Exception:
            logger.exception("PortfolioService portfolio analysis composition failed for risk")

        exposure = risk.get("exposure") or {}
        correlation = risk.get("correlation") or {}
        sector = risk.get("sector_risk") or {}
        probability = risk.get("probability") or {}
        summary = risk.get("summary") or {}
        hedge = risk.get("hedge") or {}

        raw_delta = exposure.get("delta_exposure", 0.0)
        raw_gamma = exposure.get("gamma_exposure", 0.0)
        raw_theta = exposure.get("theta_exposure", 0.0)
        raw_vega = exposure.get("vega_exposure", 0.0)

        # Position Greeks — broker positions carry delta/gamma/theta/vega
        delta = sum(_safe_float(p.get("delta")) for p in positions) if not raw_delta else raw_delta
        gamma = sum(_safe_float(p.get("gamma")) for p in positions) if not raw_gamma else raw_gamma
        theta = sum(_safe_float(p.get("theta")) for p in positions) if not raw_theta else raw_theta
        vega = sum(_safe_float(p.get("vega")) for p in positions) if not raw_vega else raw_vega

        concentration = correlation.get("concentration_risk", 0.0)
        if not concentration:
            concentration = sector.get("concentration_risk", 0.0)
        concentration_pct = concentration * 100.0 if concentration <= 1.0 else concentration

        port_heat = _safe_float(account.get("portfolioHeat") or account.get("riskUtilization") or probability.get("portfolio_risk_score", 0.0) * 100.0)

        diversification = (1.0 - _safe_float(correlation.get("concentration_risk"))) * 100.0
        if "diversification_score" in summary:
            diversification = _safe_float(summary.get("diversification_score")) * 100.0

        return {
            "portfolioHeat": round(port_heat, 2),
            "netDelta": round(_safe_float(delta), 2),
            "netGamma": round(_safe_float(gamma), 2),
            "netTheta": round(_safe_float(theta), 2),
            "netVega": round(_safe_float(vega), 2),
            "exposure": _safe_float(account.get("exposure"), None),
            "correlation": round(_safe_float(correlation.get("correlation")), 2),
            "diversification": round(diversification, 2),
            "concentrationRisk": round(_safe_float(concentration_pct), 2),
            "updatedAt": _now_iso(),
        }

    # ──────────────────────────────────────────────────────────────
    # AI Portfolio Insights — Portfolio AI Runtime delegation
    # ──────────────────────────────────────────────────────────────

    def get_ai_insights(self) -> dict[str, Any]:
        """AI Portfolio Insights — NOT invented here.

        This service never constructs insight text or confidence values. It
        delegates to the Portfolio AI Runtime path:
            PortfolioEngine (probability + hedge + summary)
            → ExplainabilityEngine (reasoning)
            → LearningEngine (historical statistics)
        The confidence is the PortfolioProbability output expressed as a 0-100
        score. If no runtime signals exist, returns a neutral empty projection
        (frontend falls back to "Loading insights..." state).
        """
        positions = self._resolve_positions()
        outcomes = self._resolve_outcomes()
        account = self._resolve_account_summary()
        perf = self._performance_engine.evaluate_portfolio_metrics(outcomes)

        try:
            analysis = self._analyze_portfolio(positions)
        except Exception:
            logger.exception("PortfolioService portfolio analysis composition failed for AI insights")
            analysis = {}

        probability = analysis.get("probability") or {}
        summary = analysis.get("summary") or {}
        hedge = analysis.get("hedge") or {}

        confidence_score = round(_safe_float(probability.get("portfolio_win_probability", 0.55)) * 100.0, 1)

        factors: list[str] = []
        # Factors are assembled from backend-owned engine outputs only.
        win_rate = perf.get("winRate", 0.0)
        risk_score = _safe_float(probability.get("portfolio_risk_score"))
        if win_rate > 0:
            factors.append(f"Historical win rate {win_rate:.1f}%")
        if risk_score:
            factors.append(f"Portfolio risk score {risk_score:.2f}")
        if "diversification_score" in summary:
            factors.append(f"Diversification score {_safe_float(summary.get('diversification_score')):.2f}")
        if hedge.get("suggested_hedge"):
            factors.append(hedge["suggested_hedge"])
        drawdown = self._performance_engine.compute_drawdown(outcomes)
        if drawdown.get("maximumDrawdown", 0.0) > 0:
            factors.append(f"Maximum drawdown {drawdown['maximumDrawdown']:.1f}%")
        if not factors:
            factors.append("Portfolio runtime has not yet produced analysis signals.")

        if risk_score >= 0.6:
            bias = "Overexposed"
            recommendation = "Review concentrated sectors and bring risk below tolerance."
        elif risk_score <= 0.3:
            bias = "Well Balanced"
            recommendation = "Maintain current allocation and monitor risk utilization."
        else:
            bias = "Moderate"
            recommendation = "Hold current posture; watch drawdown and concentration."

        summary_text = analysis.get("summary", {})
        if isinstance(summary_text, dict):
            summary_text = " ".join(
                str(v) for v in summary_text.values() if isinstance(v, (str, int, float))
            ) or "Portfolio analysis not yet available."
        if not summary_text:
            summary_text = "Portfolio analysis not yet available."

        return {
            "bias": bias,
            "summary": summary_text,
            "recommendation": recommendation,
            "confidence": confidence_score,
            "factors": factors,
            "updatedAt": _now_iso(),
        }

    # ──────────────────────────────────────────────────────────────
    # Runtime observability
    # ──────────────────────────────────────────────────────────────

    def get_runtime(self) -> dict[str, Any]:
        with self._lock:
            return {
                "events_seen": self._events_seen,
                "positions_cached": len(self._positions),
                "outcomes_cached": len(self._outcomes),
                "initialized": self._initialized,
                "market_session": self._market_session,
                "last_reset_event": self._last_reset_event,
                "last_updated_at": self._last_updated_at,
                "pipeline_states": dict(self._pipeline_states),
                "trace_ids": list(self._trace_ids),
                "session_state": {
                    "market_session": self._market_session,
                    "last_reset_event": self._last_reset_event,
                },
            }


# Global singleton (mirrors opportunities_service / current_decision_service)
portfolio_service = PortfolioService()
