from __future__ import annotations

import math
import time
import uuid
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts import Signal
from backend_v2.core.event_bus import event_bus
from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.core.logger import get_logger

from .signal_engine import SignalEngine
from backend_v2.layer19_capital.ev_engine import EVEngine

logger = get_logger(__name__)


class SignalManager:
    """Subscribe to Layer 6 probability events and publish Layer 7 signals.

    B5: Injects the canonical EVEngine so that DecisionTrace identity can be
    propagated downstream. The EVEngine is used to enrich the signal with
    expected value (EV) and decision trace, but not to replace the signal
    generation logic.

    B5 entry-price contract: this manager only RECEIVES and VALIDATES a
    strategy-defined ``payload["entry_price"]`` (numeric, finite, > 0). It
    never calculates entry price and never falls back to ltp/spot/entry. A
    missing or invalid entry_price, OR a non-positive/non-numeric probability,
    means NO ``decision_artifact_id``, NO EV invocation and NO DecisionTrace
    for that payload.

    B5 propagation contract: the authoritative upstream
    ``payload["entry_price"]`` is preserved UNCHANGED into
    ``SIGNAL_GENERATED_EVENT["entry_price"]`` and is never replaced by
    ltp / spot / entry / strike / probability / scanner_score / brain_score /
    timestamp. Downstream ``decision_artifact_id`` / ``decision_trace_id`` are
    published ONLY when the EVEngine actually produced a DecisionTrace (no
    orphan artifacts).
    """

    def __init__(
        self,
        bus: Any = None,
        signal_engine: SignalEngine | None = None,
        ev_engine: EVEngine | None = None,
    ) -> None:
        self.bus = bus or event_bus
        if signal_engine is None:
            raise RuntimeError(
                "SignalManager requires injected SignalEngine from LifecycleManager."
            )

        self.signal_engine = signal_engine
        self.ev_engine = ev_engine  # may be None in legacy setups

        self._initialized = False
        # Cache: use a composite key (symbol + candidate_id) to support multiple candidates
        self._cache: dict[str, Signal] = {}
        self._signal_count = 0
        self._signals_received = 0
        self._signals_generated = 0
        self._signals_rejected = 0
        self._signals_published = 0
        self._last_symbol = None
        self._last_candidate_id = None
        self._last_trace_id = None
        self._last_timestamp = None

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        logger.info(
            "TRACE stage=%s count=%s last_symbol=%s timestamp=%s",
            stage,
            count,
            symbol or "-",
            timestamp or datetime.now(timezone.utc).isoformat(),
        )

    def initialize(self) -> None:
        if self._initialized:
            return
        self.bus.subscribe("PROBABILITY_UPDATED_EVENT", self.handle_probability)
        self._initialized = True
        logger.info(
            "SignalManager initialized (engine_id=%s, ev_engine=%s, subscriber_count=1)",
            id(self.signal_engine),
            self.ev_engine is not None,
        )

    def handle_probability(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return

        self._signals_received += 1

        # ── Extract identifiers ──────────────────────────────────────
        instrument = payload.get("instrument")
        symbol = instrument.get("symbol", "UNKNOWN") if instrument else payload.get("symbol", "UNKNOWN")
        candidate_id = payload.get("candidate_id")
        trace_id = payload.get("trace_id") or trace_id_service.ensure_id()

        self._last_symbol = symbol
        self._last_candidate_id = candidate_id
        self._last_trace_id = trace_id
        self._last_timestamp = payload.get("timestamp") or payload.get("metadata", {}).get("timestamp")
        self._trace_pipeline_event("layer7.probability_received", self._signals_received, symbol, self._last_timestamp)

        _t0 = time.perf_counter()
        signal = self.signal_engine.generate_signal(payload)
        signal_latency = round((time.perf_counter() - _t0) * 1000.0, 3)

        self._signals_generated += 1

        # ── Determine cache key ──────────────────────────────────────
        cache_key = f"{symbol}:{candidate_id}" if candidate_id else symbol
        self._cache[cache_key] = signal

        self._trace_pipeline_event("layer7.signal_generated", self._signals_generated, symbol, self._last_timestamp)

        # ── Extract rejection metadata ─────────────────────────────
        rejection = None
        meta = getattr(signal, "metadata", None) or {}
        if isinstance(meta, dict):
            rejection = meta.get("rejection")
            if rejection is not None:
                self._signals_rejected += 1

        # ── Enriched fields from probability payload ──────────────
        prob_meta = payload.get("metadata") or {}
        brain_score = float(payload.get("brain_score") or prob_meta.get("brain_score") or 0.0)

        scanner_name = payload.get("scanner_name") or prob_meta.get("scanner_name")
        pattern_type = prob_meta.get("pattern_type")
        regime = prob_meta.get("regime")

        specialist_model = payload.get("specialist_model") or prob_meta.get("specialist_model")
        scoring_models = payload.get("scoring_models") or prob_meta.get("scoring_models")

        # ── Build intelligence grouping ────────────────────────────
        intelligence = {
            "scanner": scanner_name,
            "scanner_score": payload.get("scanner_score"),
            "strategy": prob_meta.get("strategy"),
            "pattern": pattern_type,
            "regime": regime,
            "probability": payload.get("probability"),
            "confidence": payload.get("confidence"),
            "brain_score": brain_score,
            "specialist_model": specialist_model,
            "scoring_models": scoring_models,
        }

        # ---- B5: Strategy-defined entry price contract ----
        # entry_price is ONLY accepted from payload["entry_price"], validated
        # numeric/finite/>0, and NEVER derived from ltp / spot / entry / any
        # other field. If it is missing or invalid there is NO decision_artifact
        # allocation, NO EV invocation and NO DecisionTrace for this payload.
        entry_raw = payload.get("entry_price")
        try:
            _parsed_entry = float(entry_raw) if entry_raw is not None else None
        except (TypeError, ValueError):
            _parsed_entry = None
        if _parsed_entry is not None and math.isfinite(_parsed_entry) and _parsed_entry > 0:
            validated_entry_price = _parsed_entry
        else:
            validated_entry_price = None

        # ---- B5: probability gate ----
        # A non-positive or non-numeric probability means NO EV decision is
        # allocated even when entry_price is valid.
        prob_raw = payload.get("probability")
        try:
            _parsed_probability = float(prob_raw) if prob_raw is not None else None
        except (TypeError, ValueError):
            _parsed_probability = None
        valid_probability = (
            _parsed_probability is not None
            and math.isfinite(_parsed_probability)
            and _parsed_probability > 0
        )

        decision_artifact_id = None
        decision_trace_id = None

        if (
            validated_entry_price is not None
            and valid_probability
            and self.ev_engine is not None
        ):
            # Allocate exactly once: a fresh UUID, never derived from
            # candidate_id / opportunity_id / lifecycle_trace_id / timestamp.
            allocated_artifact_id = str(uuid.uuid4())
            try:
                # The B5 invocation receives the validated explicit value;
                # ltp / spot / entry can never substitute for it.
                ev_result = self.ev_engine.compute_ev(
                    payload,
                    allocated_artifact_id,
                    entry_price=validated_entry_price,
                )
                decision_trace = ev_result.decision_trace
                if decision_trace:
                    # ONLY a real DecisionTrace produced by the EVEngine can
                    # publish identity downstream (no orphan artifacts). The
                    # published id IS the DecisionTrace.trace_id (== the
                    # allocated UUID), never the lifecycle trace.
                    decision_artifact_id = decision_trace.trace_id
                    decision_trace_id = decision_trace.trace_id
                    meta["decision_trace"] = (
                        decision_trace.to_dict()
                        if hasattr(decision_trace, "to_dict")
                        else decision_trace
                    )
                    meta["decision_trace_id"] = decision_trace_id
                meta["expected_value"] = ev_result.ev
                meta["ev_decision"] = ev_result.decision
                meta["ev_decision_state"] = ev_result.decision_state
            except Exception:
                logger.exception(
                    "EV enrichment failed for symbol %s", symbol
                )

        # ── Build published payload ──────────────────────────────────
        payload_out: dict[str, Any] = {
            "symbol": getattr(signal, "symbol", None) or symbol,
            "action": getattr(signal, "action", None),
            "strength": getattr(signal, "strength", None),
            "confidence": payload.get("confidence"),
            "timestamp": getattr(signal, "timestamp", None) or payload.get("timestamp"),
            "score": payload.get("score"),
            "probability": payload.get("probability"),
            "brain_score": brain_score,
            "scanner": scanner_name,
            "pattern": pattern_type,
            "regime": regime,
            "intelligence": intelligence,
            "metadata": meta,
            "scanner_score": payload.get("scanner_score"),
            "specialist_model": specialist_model,
            "scoring_models": scoring_models,
            "trace_id": trace_id,
            "latency_ms": signal_latency,
        }

        # ---- B5: preserve the authoritative upstream entry_price UNCHANGED ----
        # The raw payload["entry_price"] value is propagated verbatim (never
        # derived from ltp / spot / entry / strike / probability /
        # scanner_score / brain_score / timestamp). The key is only added when
        # upstream supplied it — a value is never invented.
        if "entry_price" in payload:
            payload_out["entry_price"] = payload["entry_price"]

        # ---- B5: propagate explicit decision identity (only when created) ----
        # decision_artifact_id / decision_trace_id exist ONLY when the EVEngine
        # produced a real DecisionTrace (valid probability > 0 AND valid
        # strategy-defined entry_price AND successful EV). A failed EV or a
        # missing DecisionTrace never publishes an orphan artifact id.
        if decision_artifact_id is not None:
            payload_out["decision_artifact_id"] = decision_artifact_id
        if decision_trace_id is not None:
            payload_out["decision_trace_id"] = decision_trace_id

        # ── Propagate candidate_id ──────────────────────────────────
        if candidate_id is not None:
            payload_out["candidate_id"] = candidate_id

        # ── Propagate instrument ────────────────────────────────────
        if instrument is not None:
            payload_out["instrument"] = instrument
        signal_instrument = getattr(signal, "instrument", None)
        if signal_instrument is not None and "instrument" not in payload_out:
            payload_out["instrument"] = signal_instrument

        # ── Propagate metadata ─────────────────────────────────────
        for key in ("underlying_metadata", "feature_metadata"):
            if key in payload:
                payload_out[key] = payload[key]

        # ── Rejection flags ─────────────────────────────────────────
        if rejection is not None:
            payload_out["rejection"] = rejection
            payload_out["rejected"] = True
            payload_out["confirmed"] = False
        else:
            payload_out["rejected"] = False
            payload_out["confirmed"] = bool(getattr(signal, "confirmed", False))

        # ── Propagate observability metadata ──────────────────────
        payload_out["signal_version"] = getattr(signal, "signal_version", "1.0")
        if isinstance(meta, dict):
            for key in ("confirmation_reason", "conflict_resolution", "signal_quality", "decision_trace"):
                if key in meta:
                    payload_out[key] = meta[key]

        # ── Latency breakdown ──────────────────────────────────────
        if isinstance(meta, dict):
            for key in ("risk_filter_latency_ms", "confirmation_latency_ms", "entry_evaluation_latency_ms"):
                if key in meta:
                    payload_out[key] = meta[key]

        self._signals_published += 1
        self.bus.publish_threadsafe("SIGNAL_GENERATED_EVENT", payload_out)
        self._trace_pipeline_event("layer7.SIGNAL_GENERATED_EVENT_published", self._signals_published, symbol, self._last_timestamp)

    def get_latest(self, symbol: str, candidate_id: str | None = None) -> Signal | None:
        """Retrieve a cached signal by symbol (and optional candidate_id)."""
        cache_key = f"{symbol}:{candidate_id}" if candidate_id else symbol
        return self._cache.get(cache_key)

    def get_signals_for_symbol(self, symbol: str) -> list[dict[str, Any]]:
        """Return all cached signals for a symbol (across candidates)."""
        results = []
        for key, signal in self._cache.items():
            if key.startswith(f"{symbol}:"):
                results.append({
                    "symbol": signal.symbol,
                    "signal": getattr(signal, "signal", None) or getattr(signal, "action", None),
                    "confidence": getattr(signal, "confidence", 0.0),
                    "timestamp": getattr(signal, "timestamp", None),
                })
        return results

    def get_runtime(self) -> dict[str, Any]:
        """Return pipeline metrics for production observability."""
        return {
            "signals_received": self._signals_received,
            "signals_generated": self._signals_generated,
            "signals_rejected": self._signals_rejected,
            "signals_published": self._signals_published,
            "last_symbol": self._last_symbol,
            "last_candidate_id": self._last_candidate_id,
            "last_trace_id": self._last_trace_id,
            "cache_size": len(self._cache),
            "ev_engine_present": self.ev_engine is not None,
        }
