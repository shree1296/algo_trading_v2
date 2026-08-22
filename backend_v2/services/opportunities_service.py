from __future__ import annotations

import logging
logger = logging.getLogger(__name__)
"""OpportunitiesService — authoritative read-model for the Opportunities page.

ARCHITECTURE
------------
This service is a PURE PROJECTION of runtime pipeline state. It subscribes to
EventBus events emitted by the authoritative layer managers:

    SCANNER_CANDIDATE_EVENT   (Layer 5  — ScannerManager)
    PROBABILITY_UPDATED_EVENT (Layer 6  — ProbabilityManager)
    SIGNAL_GENERATED_EVENT    (Layer 7  — SignalManager)
    RISK_APPROVED_EVENT       (Layer 8  — RiskManager)
    EXECUTION_CREATED_EVENT   (Layer 9  — ExecutionManager)
    OUTCOME_RESOLVED_EVENT    (Layer 10 — OutcomeManager)

It NEVER computes opportunity scores, confidence, probability, risk, or EV.
It NEVER ranks opportunities. Those calculations are owned by their respective
backend engines:

  - ranking + expected_value  -> OpportunityAllocator (Layer 19)
  - probability               -> ProbabilityEngine (Layer 6)
  - confidence / brain score  -> ConfidenceEngine / BrainScoreEngine (Layer 6)
  - risk metrics              -> RiskEngine / RiskManager (Layer 8)
  - technical snapshot        -> OptionChain Analytics (Layer 3)
  - AI explanation            -> ExplainabilityEngine (Layer 16)
  - execution readiness       -> ExecutionManager / BrokerStatusService (Layer 9)
  - historical performance    -> OutcomeManager / Analytics (Layer 10/11)

This service stores the LAST-KNOWN authoritative payload per opportunity and
projects it into the exact frontend contract consumed by the Opportunities page.
"""


import threading
import time
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.logger import get_logger
from backend_v2.layer19_capital.opportunity_allocator import OpportunityAllocator

logger = get_logger(__name__)

# Subscribed runtime event types (authoritative producers)
_EVENTS = (
    "SCANNER_CANDIDATE_EVENT",
    "PROBABILITY_UPDATED_EVENT",
    "SIGNAL_GENERATED_EVENT",
    "RISK_APPROVED_EVENT",
    "RISK_BLOCKED_EVENT",
    "EXECUTION_CREATED_EVENT",
    "OUTCOME_RESOLVED_EVENT",
)

# Session lifecycle events — MARKET_CLOSE clears the read-model (stale
# opportunities must not survive into the next session), MARKET_OPEN starts a
# fresh session (empty universe, re-populated by the runtime pipeline).
_SESSION_EVENTS = (
    "MARKET_CLOSE",
    "MARKET_OPEN",
)


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value) if value is not None else default
    except (TypeError, ValueError):
        return default


def _instrument_field(instrument: Any, key: str, default: Any = None) -> Any:
    if isinstance(instrument, dict):
        return instrument.get(key, default)
    if instrument is not None and hasattr(instrument, key):
        return getattr(instrument, key, default)
    return default


# Runtime instrument type -> frontend contract instrument label.
# The Opportunities filter bar offers: Index Options, Stock Options, Stocks,
# Futures, ETF. Raw runtime types must be projected to these labels so the
# presentation-only filter can match. Ownership stays with the runtime source.
_INSTRUMENT_LABELS = {
    "OPTIDX": "Index Options",
    "INDEX": "Index Options",
    "OPTSTK": "Stock Options",
    "STOCK": "Stocks",
    "EQ": "Stocks",
    "FUT": "Futures",
    "FUTIDX": "Futures",
    "FUTSTK": "Futures",
    "FUTURE": "Futures",
    "ETF": "ETF",
}


def _instrument_label(instrument: Any) -> str:
    raw = _instrument_field(instrument, "instrument_type") or _instrument_field(instrument, "segment")
    if raw:
        return _INSTRUMENT_LABELS.get(str(raw).upper(), str(raw))
    return "OPTION"


class OpportunitiesService:
    """Singleton read-model. Start once; observes the full pipeline."""

    def __init__(self, bus: Any = None, allocator: OpportunityAllocator | None = None) -> None:
        self._bus = bus or event_bus
        self._allocator = allocator or OpportunityAllocator()
        self._lock = threading.RLock()
        # opportunity_id -> latest authoritative projection
        self._opportunities: dict[str, dict[str, Any]] = {}
        # opportunity_id -> last update timestamp (iso)
        self._updated_at: dict[str, str] = {}
        # Track the last-seen raw runtime payloads for detail projection
        self._raw_payloads: dict[str, dict[str, Any]] = {}
        self._initialized = False
        self._events_seen = 0
        self._market_session = "UNKNOWN"
        self._last_reset_event = "NONE"
        self._pipeline_states: dict[str, int] = {}
        self._trace_ids: list[str] = []
        self._recent_opportunities: list[dict[str, Any]] = []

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
            "OpportunitiesService started — subscribed to %d event types + %d session events",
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
                logger.exception("P3-1: suppressed exception in opportunities_service.py:152 function=<module>")
        for session_event in _SESSION_EVENTS:
            try:
                self._bus.unsubscribe(session_event, self._handle_session_event)
            except Exception:
                logger.exception("P3-1: suppressed exception in opportunities_service.py:157 function=<module>")
        self._initialized = False
        logger.info("OpportunitiesService stopped")

    # ──────────────────────────────────────────────────────────────
    # Event handlers (projection only — NO calculations)
    # ──────────────────────────────────────────────────────────────

    def _handle_event(self, payload: Any) -> None:
        # Normalise dataclass payloads (e.g. EXECUTION_CREATED_EVENT publishes
        # an `Execution` dataclass) so the projection can always read a dict.
        if not isinstance(payload, dict):
            if hasattr(payload, "__dataclass_fields__"):
                from dataclasses import asdict

                try:
                    payload = asdict(payload)
                except Exception:
                    logger.exception("OpportunitiesService failed to asdict payload")
                    return
            else:
                return
        self._events_seen += 1
        try:
            self._project(payload)
        except Exception:
            logger.exception("OpportunitiesService._project failed for %s", payload.get("symbol", "?"))

    def _handle_session_event(self, payload: Any) -> None:
        """Handle MARKET_CLOSE (clear universe) and MARKET_OPEN (fresh session)."""
        # The session events publish a small dict payload (e.g. {"source":
        # "scheduler"}); the event type is inferred from the payload's
        # event/type field if present, otherwise both handlers are safe
        # (clear is idempotent).
        event_name = ""
        if isinstance(payload, dict):
            event_name = str(payload.get("event") or payload.get("event_type") or "")
        self._reset_universe(event_name)

    def _reset_universe(self, event_name: str) -> None:
        """Clear the opportunity read-model.

        Called on MARKET_CLOSE (stale opportunities must not survive into the
        next session) and on MARKET_OPEN (start a fresh session that is
        re-populated by the runtime pipeline). The read-model is the ONLY
        in-memory state this service owns — the runtime producers (engines)
        are unaffected.
        """
        with self._lock:
            self._opportunities.clear()
            self._raw_payloads.clear()
            self._updated_at.clear()
            self._pipeline_states.clear()
            self._trace_ids.clear()
            self._recent_opportunities.clear()
            if event_name.upper() == "MARKET_CLOSE":
                self._market_session = "CLOSED"
            elif event_name.upper() == "MARKET_OPEN":
                self._market_session = "OPEN"
            else:
                self._market_session = "UNKNOWN"
            self._last_reset_event = event_name.upper() or "NONE"
        logger.info("OpportunitiesService cleared universe (event=%s)", event_name or "session")

    def _opportunity_id(self, payload: dict[str, Any]) -> str | None:
        """Derive a stable opportunity id from runtime identifiers."""
        instrument = payload.get("instrument")
        symbol = payload.get("symbol") or _instrument_field(instrument, "symbol")
        candidate_id = payload.get("candidate_id")
        if symbol:
            return candidate_id or str(symbol).upper()
        return None

    @staticmethod
    def _deep_merge(base: dict[str, Any], overlay: dict[str, Any]) -> dict[str, Any]:
        """Recursively merge ``overlay`` into ``base``.

        Nested dicts (``metadata``, ``intelligence``, ``liquidity_checks``,
        ``instrument``) are merged field-by-field instead of being replaced
        wholesale. This preserves partial updates published across pipeline
        stages — e.g. scanner metadata (entry / target / stop_loss) is NOT
        lost when a later probability or risk event publishes its own partial
        ``metadata`` dict.
        """
        result = dict(base)
        for key, value in overlay.items():
            if isinstance(value, dict) and isinstance(result.get(key), dict):
                result[key] = OpportunitiesService._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def _project(self, payload: dict[str, Any]) -> None:
        opp_id = self._opportunity_id(payload)
        if not opp_id:
            return

        with self._lock:
            # Deep-merge latest known raw payload (all events for the same id
            # share the snapshot). Nested dicts are merged so partial updates
            # across pipeline stages are preserved — no data loss.
            prev_raw = self._raw_payloads.get(opp_id, {})
            merged = self._deep_merge(prev_raw, payload)
            self._raw_payloads[opp_id] = merged
            self._updated_at[opp_id] = datetime.now(timezone.utc).isoformat()

            event_name = str(payload.get("event_type") or payload.get("event") or "UNKNOWN")
            self._pipeline_states[event_name] = self._pipeline_states.get(event_name, 0) + 1
            trace_id = payload.get("trace_id")
            if trace_id and trace_id not in self._trace_ids:
                self._trace_ids.append(str(trace_id))
                if len(self._trace_ids) > 25:
                    self._trace_ids = self._trace_ids[-25:]

            # Project into the frontend contract. Every value originates from a
            # runtime producer — this method only reads/selects existing fields.
            projected = self._project_row(opp_id, merged)
            self._opportunities[opp_id] = projected
            self._recent_opportunities = [
                item
                for item in self._recent_opportunities
                if item.get("id") != opp_id
            ]
            self._recent_opportunities.append(
                {
                    "id": opp_id,
                    "last_event": projected.get("last_event", event_name),
                    "last_stage": projected.get("last_stage", "UNKNOWN"),
                    "updated_at": projected.get("updated_at") or self._updated_at.get(opp_id),
                }
            )
            self._recent_opportunities = self._recent_opportunities[-10:]

    def _project_row(self, opp_id: str, p: dict[str, Any]) -> dict[str, Any]:
        instrument = p.get("instrument") or {}
        symbol = p.get("symbol") or _instrument_field(instrument, "symbol") or "UNKNOWN"
        intelligence = p.get("intelligence") or {}
        if not isinstance(intelligence, dict):
            intelligence = {}
        meta = p.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}

        # Availability-safe numeric projection. The EV/decision pipeline produces
        # None (not 0.0) when an authoritative value has not yet been emitted.
        # The frontend renders these as "N/A" — never 0. Layer 6 owns probability
        # and confidence; brain score is owned by BrainScoreEngine (Layer 6).
        probability = (
            _safe_float(p.get("probability"))
            if p.get("probability") is not None
            else (meta.get("probability") if isinstance(meta, dict) else None)
        )
        if probability is not None:
            try:
                probability = float(probability)
            except (TypeError, ValueError):
                probability = None

        confidence = (
            _safe_float(p.get("confidence"))
            if p.get("confidence") is not None
            else (meta.get("confidence") if isinstance(meta, dict) else None)
        )
        if confidence is not None:
            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                confidence = None

        brain_score = (
            _safe_float(p.get("brain_score") or meta.get("brain_score"))
            if (p.get("brain_score") is not None or meta.get("brain_score") is not None)
            else None
        )
        scanner_score = (
            _safe_float(p.get("scanner_score") or p.get("score"))
            if (p.get("scanner_score") is not None or p.get("score") is not None)
            else None
        )

        direction = str(p.get("action") or "NEUTRAL").upper()
        if direction == "BUY":
            direction_label = "Bullish"
        elif direction == "SELL":
            direction_label = "Bearish"
        else:
            direction_label = "Neutral"

        strategy = (
            p.get("strategy")
            or intelligence.get("strategy")
            or meta.get("strategy")
            or "UNKNOWN"
        )

        # Risk classification — RiskEngine owns the verdict
        approved = bool(p.get("approved", True))
        risk_label = "LOW"
        if approved is False:
            risk_label = "HIGH"
        elif p.get("rejected"):
            risk_label = "HIGH"
        elif p.get("risk") in ("MEDIUM", "HIGH", "LOW"):
            risk_label = str(p.get("risk")).upper()

        # Liquidity from RiskEngine liquidity_checks
        liquidity_checks = p.get("liquidity_checks") or {}
        liquidity = _safe_float(
            liquidity_checks.get("liquidity_score")
            if isinstance(liquidity_checks, dict)
            else None,
            default=_safe_float(meta.get("liquidity_score")),
        )

        entry = _safe_float(p.get("entry") or meta.get("entry"))
        target = _safe_float(p.get("target") or p.get("target1") or meta.get("target"))
        stop_loss = _safe_float(p.get("stop_loss") or p.get("stoploss") or p.get("stopLoss") or meta.get("stop_loss"))

        # Reward/Risk — single owner is RiskEngine / ExecutionManager rr_ratio.
        reward_risk = _safe_float(
            p.get("rr_ratio")
            or p.get("risk_reward")
            or p.get("reward_risk")
            or meta.get("rr_ratio")
        )

        # Recommended action — owner is SignalEngine (BUY/SELL) or Risk verdict.
        if approved is False or p.get("rejected"):
            action = "PASS"
        else:
            action = str(p.get("action") or "WATCH").upper()
            if action not in ("BUY", "SELL", "WATCH", "PASS"):
                action = "WATCH"

        # Badge — derived from runtime status only.
        badge = None
        status = str(p.get("status") or "").upper()
        if status in ("SUBMITTED", "FILLED", "OPEN", "EXECUTING"):
            badge = "EXECUTING"
        elif p.get("rejected") or status in ("REJECTED", "BLOCKED", "EXPIRED"):
            badge = "EXPIRED"

        expiry = p.get("expiry") or _instrument_field(instrument, "expiry") or ""
        current_price = _safe_float(p.get("ltp") or p.get("current_price") or meta.get("ltp"))

        # Projection metadata — for debugging / lineage. UI does not display
        # these but they make runtime ownership traceable end-to-end.
        last_event = str(p.get("event_type") or p.get("event") or "UNKNOWN")
        last_stage = str(p.get("stage") or p.get("layer") or last_event.split("_")[0] if last_event != "UNKNOWN" else "unknown")

        return {
            "rank": 0,  # assigned by OpportunityAllocator at read time
            "id": opp_id,
            "symbol": symbol,
            "instrument": _instrument_label(instrument),
            "direction": direction_label,
            "strategy": strategy,
            "probability": probability,
            "confidence": confidence,
            "expectedValue": 0.0,  # assigned by OpportunityAllocator at read time
            "brainScore": brain_score,
            "risk": risk_label,
            "liquidity": liquidity,
            "rewardRisk": reward_risk,
            "action": action,
            "expiry": expiry,
            "currentPrice": current_price,
            "entry": entry,
            "stopLoss": stop_loss,
            "target1": target,
            "target2": _safe_float(p.get("target2") or meta.get("target2")),
            "target3": _safe_float(p.get("target3") or meta.get("target3")),
            "badge": badge,
            "lastEvaluated": self._updated_at.get(opp_id) or datetime.now(timezone.utc).isoformat(),
            "pinned": False,
            # Lineage
            "trace_id": p.get("trace_id"),
            "candidate_id": p.get("candidate_id"),
            "scanner": p.get("scanner") or intelligence.get("scanner"),
            "scannerScore": scanner_score,
            "pattern": p.get("pattern") or intelligence.get("pattern"),
            "regime": p.get("regime") or intelligence.get("regime"),
            "marketRegime": p.get("regime") or intelligence.get("regime") or meta.get("market_regime") or "UNKNOWN",
            # Projection metadata (debugging / traceability)
            "updated_at": self._updated_at.get(opp_id) or datetime.now(timezone.utc).isoformat(),
            "last_event": last_event,
            "last_stage": last_stage,
        }

    # ──────────────────────────────────────────────────────────────
    # Read API — single owner: OpportunityAllocator for EV + rank
    # ──────────────────────────────────────────────────────────────

    def get_opportunities(self) -> list[dict[str, Any]]:
        """Return the backend-ranked opportunity list.

        Ranking + EV are computed by OpportunityAllocator (single owner).
        This service performs NO re-ranking and NO EV calculation.
        """
        with self._lock:
            rows = list(self._opportunities.values())
        if not rows:
            return []
        ranked = self._allocator.rank_all({"opportunities": rows})
        # Assign authoritative rank positions
        for idx, row in enumerate(ranked, start=1):
            row["rank"] = idx
        return ranked

    def get_summary(self) -> dict[str, Any]:
        """Compute the KPI summary from the ranked universe.

        The averages are simple aggregates of backend-owned scalar values —
        this is aggregation, not derivation. All inputs (confidence, EV,
        decision_state) are produced by backend engines.

        Dashboard Top KPI Enhancement:
          - ``expectedValue``  : aggregate of EV Engine outputs. When the
            universe has no live EV yet, values are ``None`` and status is
            ``WAITING_FOR_LIVE_DATA`` (the frontend renders "N/A" — never 0).
          - ``decisionEngine`` : aggregate of canonical ``decision_state``
            values (ACCEPT/REJECT/WATCH/WAIT). When no decision has been
            emitted yet, counts are ``None`` and status is ``OFFLINE``.
        """
        rows = self.get_opportunities()
        total = len(rows)
        tradable = sum(1 for r in rows if r["action"] in ("BUY", "SELL"))
        watchlist = sum(1 for r in rows if r["action"] == "WATCH")
        confidences = [r["confidence"] for r in rows if r["confidence"] > 0]
        # EV is None when the EV Engine could not emit an authoritative value.
        evs = [r["expectedValue"] for r in rows if r.get("expectedValue") is not None]
        strategies = sorted({str(r["strategy"]) for r in rows if r["strategy"]})

        avg_conf = round(sum(confidences) / len(confidences), 1) if confidences else 0.0
        avg_ev = round(sum(evs) / len(evs), 2) if evs else None

        # Market bias — owner: Layer 3 OptionChain analytics (pcr_sentiment).
        # Aggregate over the universe if signals agree; else derive from the
        # dominant direction label. This is presentation aggregation only.
        bullish = sum(1 for r in rows if r["direction"] == "Bullish")
        bearish = sum(1 for r in rows if r["direction"] == "Bearish")
        if bullish > bearish:
            market_bias = "Bullish"
        elif bearish > bullish:
            market_bias = "Bearish"
        else:
            market_bias = "Neutral"

        # ── Expected Value block (EV Engine is the single owner) ────────────
        # average: mean of emitted EV (0-100 scale). portfolio: placeholder
        # reserved for the weighted portfolio EV (not emitted yet). changePct:
        # delta vs the previous session (not emitted yet). All are None until
        # live data exists — the frontend renders "N/A", never 0.
        expected_value_block: dict[str, Any] = {
            "average": avg_ev,
            "portfolio": None,
            "changePct": None,
            "status": "WAITING_FOR_LIVE_DATA" if avg_ev is None else "LIVE",
        }

        # ── Decision Engine block (DecisionState is the canonical contract) ─
        # Counts are derived from the authoritative decision_state emitted by
        # the EV Engine. ACCEPT -> "AI Accepted"; WATCH/WAIT -> "AI Watching".
        decision_state_counts: dict[str, int] = {}
        for r in rows:
            ds = r.get("decision_state")
            if ds:
                decision_state_counts[str(ds)] = decision_state_counts.get(str(ds), 0) + 1
        accepted = decision_state_counts.get("ACCEPT")
        watching = (decision_state_counts.get("WATCH", 0) or 0) + (decision_state_counts.get("WAIT", 0) or 0) or None
        rejected = decision_state_counts.get("REJECT")
        decision_engine_block: dict[str, Any] = {
            "accepted": accepted,
            "watching": watching,
            "waiting": decision_state_counts.get("WAIT"),
            "rejected": rejected,
            "status": "OFFLINE" if accepted is None else "LIVE",
        }

# ── Decision Trace (single owner: EV Engine / DecisionTrace Engine) ──
        # trackedCount = opportunities that have produced an authoritative
        # decision_state (ACCEPT/WATCH/WAIT/REJECT). coveragePercent is the
        # backend-owned ratio tracked/total — the frontend MUST NOT derive it.
        # When no live decision has been emitted, values are None (frontend
        # renders "N/A", never 0).
        decision_rows = [r for r in rows if r.get("decision_state")]
        tracked_count = len(decision_rows) if decision_rows else None
        coverage_percent = (
            round(tracked_count / total * 100.0, 1)
            if tracked_count is not None and total > 0
            else None
        )
        decision_trace_block = {
            "trackedCount": tracked_count,
            "totalDecisions": tracked_count,
            "coveragePercent": coverage_percent,
            "lastUpdated": (
                self._updated_at.get(next(iter(self._updated_at), ""))
                if self._updated_at else None
            ),
        }

# ── Top AI Reasoning (single owner: EV Engine / DecisionTrace) ──────
        # The backend aggregates + orders the reasoning. The frontend only
        # renders the final ordered list (max 5 by presentation contract). No
        # frontend sorting/assembly. When no live reasoning exists -> [].
        # Polarity is derived from the authoritative decision_state so the
        # frontend can render a positive/warning icon — never frontend-derived.
        top_reasoning: list[dict[str, Any]] = []
        for r in rows:
            if len(top_reasoning) >= 5:
                break
            ds = str(r.get("decision_state") or "").upper()
            if ds == "ACCEPT":
                polarity = "positive"
                text = f"Positive EV {r.get('expectedValue')}R"
            elif ds == "REJECT":
                polarity = "warning"
                text = f"Rejected (EV {r.get('expectedValue')}R)"
            elif ds in ("WATCH", "WAIT"):
                polarity = "warning"
                text = f"Watching {r.get('symbol')} (EV {r.get('expectedValue')}R)"
            else:
                continue
            top_reasoning.append({"text": text, "polarity": polarity})

        return {
            "totalOpportunities": total,
            "tradable": tradable,
            "watchlist": watchlist,
            "averageConfidence": avg_conf,
            "averageEV": avg_ev,
            "expectedValue": expected_value_block,
            "decisionEngine": decision_engine_block,
            "marketBias": market_bias,
            "activeStrategies": strategies,
            "statistics": {"decisionTrace": decision_trace_block},
            "topReasoning": top_reasoning,
        }

    def get_detail(self, opportunity_id: str) -> dict[str, Any] | None:
        """Return the full detail projection for the drawer.

        The drawer must always reflect the authoritative ranked snapshot:
        rank + EV are resolved through ``get_opportunities()`` (single owner
        OpportunityAllocator) so the summary never shows placeholder #0 / 0.0.
        """
        with self._lock:
            raw = self._raw_payloads.get(opportunity_id)
            cached_row = self._opportunities.get(opportunity_id)
        if cached_row is None:
            return None
        # Resolve authoritative ranked row (rank + EV from OpportunityAllocator)
        ranked = self.get_opportunities()
        row = next((r for r in ranked if r["id"] == opportunity_id), cached_row)

        p = raw or {}
        meta = p.get("metadata") or {}
        if not isinstance(meta, dict):
            meta = {}

        instrument = p.get("instrument") or {}
        technical = {
            "currentTrend": p.get("trend") or meta.get("trend") or "Neutral",
            "vwap": _safe_float(p.get("vwap") or meta.get("vwap")),
            "emaAlignment": p.get("ema_alignment") or meta.get("ema_alignment") or "Neutral",
            "rsi": _safe_float(p.get("rsi") or meta.get("rsi")),
            "atr": _safe_float(p.get("atr") or meta.get("atr")),
            "ivRank": _safe_float(p.get("iv_rank") or meta.get("iv_rank")),
            "pcr": _safe_float(p.get("pcr") or meta.get("pcr") or instrument.get("pcr")),
            "maxPain": _safe_float(p.get("max_pain") or meta.get("max_pain") or instrument.get("max_pain")),
            "oiConcentration": _safe_float(p.get("oi_concentration") or meta.get("oi_concentration")),
        }

        liquidity_checks = p.get("liquidity_checks") or {}
        if not isinstance(liquidity_checks, dict):
            liquidity_checks = {}
        risk_metrics = {
            "entry": row["entry"],
            "stopLoss": row["stopLoss"],
            "target1": row["target1"],
            "target2": row["target2"],
            "target3": row["target3"],
            "risk": _safe_float(p.get("max_risk") or meta.get("max_risk")),
            "reward": _safe_float(p.get("max_reward") or meta.get("max_reward")),
            "rewardRisk": row["rewardRisk"],
            "kellyPercent": _safe_float(p.get("kelly_percent") or meta.get("kelly_percent")),
            "suggestedCapital": _safe_float(p.get("suggested_capital") or meta.get("suggested_capital")),
            "holdingTime": p.get("holding_time") or meta.get("holding_time") or "Intraday",
        }

        explanation = {
            "marketRegime": row["marketRegime"],
            "supportingFactors": meta.get("supporting_factors") or p.get("supporting_factors") or [],
            "pattern": row.get("pattern") or "Unknown",
            "flow": p.get("flow") or meta.get("flow") or "Neutral",
            "gamma": p.get("gamma") or meta.get("gamma") or "Neutral",
            "oiShift": p.get("oi_shift") or meta.get("oi_shift") or "Neutral",
            "momentum": p.get("momentum") or meta.get("momentum") or "Neutral",
            "volume": p.get("volume") or meta.get("volume") or "Neutral",
            "pcr": p.get("pcr") or meta.get("pcr") or "Neutral",
            "liquidity": "High" if row["liquidity"] >= 80 else "Medium" if row["liquidity"] >= 40 else "Low",
            "confidence": row["confidence"],
        }

        supporting = {
            "scannerAgreement": _safe_float(p.get("scanner_agreement") or meta.get("scanner_agreement")),
            "brainScore": row["brainScore"],
            "probability": row["probability"],
            "featureCount": int(_safe_float(p.get("feature_count") or meta.get("feature_count"))),
            "patternMatch": row.get("pattern") or "Unknown",
            "confidenceDrivers": meta.get("confidence_drivers") or p.get("confidence_drivers") or [],
        }

        contradicting = {
            "highIv": bool(p.get("high_iv") or meta.get("high_iv")),
            "weakBreadth": bool(p.get("weak_breadth") or meta.get("weak_breadth")),
            "resistance": bool(p.get("resistance") or meta.get("resistance")),
            "lowLiquidity": bool(p.get("low_liquidity") or meta.get("low_liquidity")),
            "negativeDivergence": bool(p.get("negative_divergence") or meta.get("negative_divergence")),
            "explanation": p.get("contradicting_explanation") or meta.get("contradicting_explanation") or "",
        }

        history = {
            "pastSimilarSetups": int(_safe_float(p.get("past_similar_setups") or meta.get("past_similar_setups"))),
            "winRate": _safe_float(p.get("win_rate") or meta.get("win_rate") or p.get("historical_win_rate")),
            "averageWin": _safe_float(p.get("average_win") or meta.get("average_win")),
            "averageLoss": _safe_float(p.get("average_loss") or meta.get("average_loss")),
            "maxDrawdown": _safe_float(p.get("max_drawdown") or meta.get("max_drawdown")),
            "profitFactor": _safe_float(p.get("profit_factor") or meta.get("profit_factor")),
            "sharpe": _safe_float(p.get("sharpe") or meta.get("sharpe")),
            "numberOfTrades": int(_safe_float(p.get("number_of_trades") or meta.get("number_of_trades"))),
        }

        execution = {
            "brokerReady": bool(p.get("broker_ready") or p.get("order_id") or p.get("execution_status")),
            "riskApproved": bool(p.get("approved", False)) and not p.get("rejected"),
            "marginAvailable": bool(p.get("margin_available") or p.get("capital_ok")),
            "orderType": p.get("order_type") or meta.get("order_type") or "MARKET",
            "positionSize": int(_safe_float(p.get("quantity") or p.get("position_size") or meta.get("quantity"))),
            "executionStatus": p.get("execution_status") or p.get("status") or ("Ready" if p.get("approved") else "Pending"),
        }

        summary = {
            "symbol": row["symbol"],
            "instrument": row["instrument"],
            "expiry": row["expiry"],
            "currentPrice": row["currentPrice"],
            "direction": row["direction"],
            "strategy": row["strategy"],
            "rank": row["rank"],
            "recommendation": row["action"],
            "confidence": row["confidence"],
            "expectedValue": row["expectedValue"],
        }

        return {
            "id": opp_id if (opp_id := opportunity_id) else opportunity_id,
            "summary": summary,
            "aiExplanation": explanation,
            "risk": risk_metrics,
            "technical": technical,
            "supportingSignals": supporting,
            "contradictingSignals": contradicting,
            "history": history,
            "execution": execution,
        }

    def get_risk(self, opportunity_id: str) -> dict[str, Any] | None:
        detail = self.get_detail(opportunity_id)
        return detail["risk"] if detail else None

    def get_technical(self, opportunity_id: str) -> dict[str, Any] | None:
        detail = self.get_detail(opportunity_id)
        return detail["technical"] if detail else None

    def get_history(self, opportunity_id: str) -> dict[str, Any] | None:
        detail = self.get_detail(opportunity_id)
        return detail["history"] if detail else None

    def get_execution(self, opportunity_id: str) -> dict[str, Any] | None:
        detail = self.get_detail(opportunity_id)
        return detail["execution"] if detail else None

    def get_runtime(self) -> dict[str, Any]:
        with self._lock:
            return {
                "events_seen": self._events_seen,
                "opportunities_cached": len(self._opportunities),
                "initialized": self._initialized,
                "market_session": self._market_session,
                "last_reset_event": self._last_reset_event,
                "last_updated_at": self._updated_at.get(next(iter(self._updated_at), "")) if self._updated_at else None,
                "pipeline_states": dict(self._pipeline_states),
                "trace_ids": list(self._trace_ids),
                "recent_opportunities": list(self._recent_opportunities),
            }


# Global singleton (mirrors dashboard_header_service / current_decision_service)
opportunities_service = OpportunitiesService()
