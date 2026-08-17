import logging
from __future__ import annotations

import time
import uuid
from collections import deque
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from typing import Any

from backend_v2.core.contracts import Instrument, ScannerCandidate
from backend_v2.core.event_bus import event_bus
from backend_v2.core.pipeline_logger import PipelineLogger
from backend_v2.core import pipeline_events as events
from backend_v2.core.logger import get_logger
from backend_v2.core.trace_id_service import trace_id_service
from backend_v2.layer1_market.market_status_service import market_status_service
from backend_v2.layer1_market.market_state import LIVE_QUOTES

from .candidate_ranker import CandidateRanker
from .scanner_registry import ScannerRegistry
from .scanner_enhancer import ScannerEnhancer


logger = logging.getLogger(__name__)
logger = get_logger(__name__)


class ScannerManager:
    """Coordinate Layer 5 scanner execution.

    Layer 5 emits only scanner-owned events:
      - SCANNER_PROGRESS_EVENT
      - SCANNER_STAGE_EVENT
      - SCANNER_REJECT_EVENT
      - SCANNER_CANDIDATE_EVENT

    It must not emit downstream probability/signal/risk/execution events.
    """

    @staticmethod
    def _to_float(value: Any, default: float = 0.0) -> float:
        try:
            return float(value if value is not None else default)
        except (TypeError, ValueError):
            return default

    @staticmethod
    def _serialize_execution_result(execution_result: Any) -> dict[str, Any] | Any:
        if isinstance(execution_result, dict):
            return dict(execution_result)
        if is_dataclass(execution_result):
            return asdict(execution_result)
        if hasattr(execution_result, "__dict__"):
            return dict(execution_result.__dict__)
        return execution_result

    def __init__(
        self,
        bus: Any = None,
        registry: ScannerRegistry | None = None,
        ranker: CandidateRanker | None = None,
        enhancer: ScannerEnhancer | None = None,
    ) -> None:
        self.bus = bus or event_bus
        self.registry = registry or ScannerRegistry()
        self.ranker = ranker or CandidateRanker()
        self.enhancer = enhancer or ScannerEnhancer()

        self._initialized = False
        self._running = False
        self._event_count = 0
        self._scan_count = 0
        self._candidate_count = 0
        self._filtered_count = 0
        self._published_count = 0
        self._last_payload: dict[str, Any] | None = None
        self._last_symbol_received: str | None = None
        self._last_timestamp_received: str | None = None
        self._history: list[dict[str, Any]] = []
        self._results: list[dict[str, Any]] = []
        # Candidate storage: latest candidate per stable symbol/instrument identity
        self._candidates: dict[str, dict[str, Any]] = {}
        self._candidate_keys: dict[str, str] = {}
        self._diagnostic_rejections: list[dict[str, Any]] = []
        self._scanner_rejections: list[dict[str, Any]] = []
        self._diagnostic_watchlist: list[dict[str, Any]] = []
        self._diagnostic_tradeable: list[dict[str, Any]] = []
        self._last_decision_tree: list[dict[str, Any]] = []
        self._scanner_event_history: deque[dict[str, Any]] = deque(maxlen=5000)

        self._last_debug_snapshot: dict[str, Any] = {
            "symbols_loaded": 0,
            "scanner": {
                "symbols_scanned": 0,
                "passed_data_validation": 0,
                "passed_option_chain_validation": 0,
                "passed_liquidity_filter": 0,
                "passed_oi_filter": 0,
                "passed_volume_filter": 0,
                "passed_iv_filter": 0,
                "passed_pcr_filter": 0,
                "passed_gamma_filter": 0,
                "passed_market_regime_filter": 0,
                "passed_probability_engine": 0,
                "signals_generated": 0,
                "watchlist_created": 0,
                "tradeable_created": 0,
            },
            "stage_metrics": {},
            "scanner_rejections": [],
            "sample_rejections": [],
            "sample_watchlist": [],
            "sample_tradeable": [],
            "decision_tree": [],
        }

    def initialize(self) -> None:
        if self._initialized:
            return
        self.registry.initialize()
        self.bus.subscribe("FEATURE_VECTOR_UPDATED_EVENT", self.handle_feature_vector)
        self._initialized = True
        if not self._running:
            self._running = True
            logger.info("ScannerManager.initialize() activated Layer 5 runtime")

    def start(self, scanner_id: str | None = None) -> bool:
        try:
            self.initialize()
            self._running = True
            logger.info("ScannerManager.start() activated Layer 5 runtime")
            return True
        except Exception as exc:
            logger.exception("ScannerManager.start() failed: %s", exc)
            return False

    def stop(self, scanner_id: str | None = None) -> bool:
        try:
            self._running = False
            logger.info("ScannerManager.stop() deactivated Layer 5 runtime")
            return True
        except Exception as exc:
            logger.exception("ScannerManager.stop() failed: %s", exc)
            return False

    def get_status(self) -> dict[str, Any]:
        # Get real market status instead of hardcoding "OPEN"
        try:
            market_status = market_status_service.get_market_status()
            market_status_value = market_status.get("market_status") or market_status.get("status")
        except Exception:
            market_status_value = None

        return {
            "scanner_manager_id": id(self),
            "running": self._running,
            "status": "RUNNING" if self._running else "STOPPED",
            "candidates": list(self._candidates.values()),
            "history": self._history,
            "signals": [item for item in self._results if item.get("signal")],
            "market_status": market_status_value,
            "scanned_count": self._scan_count,
            "prediction_count": len(self._results),
            "runtime": self.get_runtime(),
        }

    def get_history(self) -> list[dict[str, Any]]:
        return self._history

    def get_results(self) -> list[dict[str, Any]]:
        return self._results

    def get_candidates(self) -> list[dict[str, Any]]:
        return list(self._candidates.values())

    def get_config(self) -> dict[str, Any]:
        return {}

    def get_runtime(self) -> dict[str, Any]:
        return {
            "running": self._running,
            "events_received": self._event_count,
            "scans_executed": self._scan_count,
            "candidates_generated": self._candidate_count,
            "candidates_filtered": self._filtered_count,
            "candidates_published": self._published_count,
        }

    def get_debug_diagnostics(self) -> dict[str, Any]:
        return {
            "scanner_manager_id": id(self),
            "layer5": {
                "events_received": self._event_count,
                "last_symbol_received": self._last_symbol_received,
                "last_timestamp_received": self._last_timestamp_received,
                "subscriber_event_bus_id": id(self.bus),
            },
            **self._last_debug_snapshot,
        }

    def _trace_pipeline_event(self, stage: str, count: int, symbol: Any = None, timestamp: Any = None) -> None:
        logger.info(
            "TRACE stage=%s count=%s last_symbol=%s timestamp=%s",
            stage,
            count,
            symbol or "-",
            timestamp or datetime.now(timezone.utc).isoformat(),
        )

    def _record_stage(self, stage_metrics: dict[str, Any], name: str, symbols_in: int, symbols_out: int, execution_time_ms: float) -> None:
        stage_metrics[name] = {
            "symbols_in": int(symbols_in),
            "symbols_out": int(symbols_out),
            "execution_time_ms": round(float(execution_time_ms), 3),
        }

    def _trace_stage(self, decision_tree: list[dict[str, Any]], symbol: str, stage: str, passed: bool, reason: str, condition: str, values: dict[str, Any]) -> None:
        trace = {
            "symbol": symbol,
            "stage": stage,
            "passed": bool(passed),
            "reason": reason,
            "condition": condition,
            "values": values,
        }
        decision_tree.append(trace)
        debug_layer5 = bool(__import__("os").getenv("DEBUG_LAYER5", "false").lower() in {"1","true","yes","y"})
        if debug_layer5:
            logger.info(
                "Layer5 trace symbol=%s manager=%s stage=%s result=%s reason=%s condition=%s values=%s",
                symbol,
                id(self),
                stage,
                "PASS" if passed else "FAIL",
                reason,
                condition,
                values,
            )

    def _record_rejection(self, symbol: str, stage: str, reason: str, condition: str, values: dict[str, Any]) -> None:
        self._diagnostic_rejections.append({
            "symbol": symbol,
            "stage": stage,
            "reason": reason,
            "condition": condition,
            "values": values,
        })

    def _diagnose_scanner_rejection(self, scanner_name: str, vector: dict[str, Any]) -> dict[str, Any]:
        return {
            "scanner": scanner_name,
            "reason": "scanner returned no candidate",
            "score": None,
            "required": None,
            "failed_threshold": None,
        }

    def _build_instrument(self, candidate: dict[str, Any], vector: dict[str, Any], underlying_metadata: dict[str, Any]) -> dict[str, Any]:
        """Construct canonical instrument dict using candidate and registry metadata."""
        symbol = candidate.get("symbol") or vector.get("symbol") or "UNKNOWN"
        instrument = Instrument.from_payload(
            {
                **candidate,
                "symbol": symbol,
                "exchange": vector.get("exchange", "NSE"),
                "expiry": vector.get("expiry"),
                "strike": vector.get("strike"),
                "option_type": vector.get("option_type"),
            },
            fallback_symbol=symbol,
        ).to_dict()

        # Use metadata if available; fallback to defaults
        instrument["segment"] = underlying_metadata.get("option_segment", instrument.get("segment", "NFO"))
        instrument["instrument_type"] = underlying_metadata.get("type", instrument.get("instrument_type", "OPTIDX"))
        return instrument

    def _candidate_store_key(self, candidate: dict[str, Any], instrument: dict[str, Any]) -> str:
        metadata = candidate.get("metadata") or {}
        for value in (
            instrument.get("trading_symbol"),
            instrument.get("symbol"),
            candidate.get("symbol"),
            candidate.get("instrument_id"),
            metadata.get("instrument_id"),
            metadata.get("token"),
            instrument.get("token"),
        ):
            if value not in (None, "", 0):
                return str(value)
        return str(uuid.uuid4())

    def _publish_candidate_event(
        self,
        candidate: dict[str, Any],
        vector: dict[str, Any],
        pipeline_trace_id: str,
        candidate_id: str,
        underlying_metadata: dict[str, Any],
        feature_metadata: dict[str, Any],
        decision_tree: list[dict[str, Any]],
        data_validation_start: float,
    ) -> None:
        """Publish a single SCANNER_CANDIDATE_EVENT."""
        metadata = candidate.get("metadata", {})
        instrument = self._build_instrument(candidate, vector, underlying_metadata)

        scanner_id = metadata.get("scanner_id")
        scanner_name = metadata.get("scanner_name")

        score = float(candidate.get("score", 0.0) or 0.0)

        # ---- FIX 4: Add candidate feature strength/completeness ----
        candidate["feature_strength"] = vector.get("feature_strength")
        candidate["feature_completeness"] = vector.get("completeness_score")

        # ---- FIX 1: Build complete feature vector for downstream ----
        feature_vector = dict(vector)
        feature_vector.setdefault("feature_strength", feature_metadata.get("feature_strength"))
        feature_vector.setdefault("completeness_score", feature_metadata.get("completeness_score"))
        feature_vector.setdefault("market_regime", feature_metadata.get("market_regime"))
        feature_vector.setdefault("_availability", feature_metadata.get("availability", feature_metadata.get("_availability", {})))

        # ---- FIX 3: Warm-up state fields ----
        feature_metadata = dict(feature_metadata)
        feature_metadata.setdefault("feature_state", feature_vector.get("feature_state"))
        feature_metadata.setdefault("history_status", feature_vector.get("history_status"))
        feature_metadata.setdefault("feature_available", feature_vector.get("feature_available"))

        # ── Live market context from Layer 1 LIVE_QUOTES (real-time WebSocket ticks) ──
        trading_symbol = instrument.get("trading_symbol") or instrument.get("symbol") or "UNKNOWN"
        live_quote = LIVE_QUOTES.get(trading_symbol) or LIVE_QUOTES.get(instrument.get("token")) or {}
        if not isinstance(live_quote, dict):
            live_quote = {}
        ltp = live_quote.get("ltp") if live_quote.get("ltp") not in (None, 0) else "--"
        oi = live_quote.get("oi") if live_quote.get("oi") not in (None, 0) else "--"

        # ── Trend from upstream FeatureEngine metadata ──
        trend = None
        if isinstance(feature_metadata, dict):
            trend = feature_metadata.get("trend")
        if trend is None and isinstance(vector, dict):
            trend = vector.get("trend")
        if trend is None:
            trend = "--"

        # ── Strength label from ScannerEnhancer ──
        strength_label = candidate.get("strength_label") or "--"

        candidate_key = self._candidate_store_key(candidate, instrument)
        previous_candidate_id = self._candidate_keys.get(candidate_key)
        if previous_candidate_id and previous_candidate_id in self._candidates:
            self._candidates.pop(previous_candidate_id, None)

        # ---- FIX 2 & FIX 9: Enriched metadata and brain_inputs ----
        enriched_metadata = {
            **metadata,
            "pattern_boost": candidate.get("pattern_boost", 0.0),
            "risk_reduction": candidate.get("risk_reduction", 0.0),
            "contribution_weight": candidate.get("contribution_weight", 1.0),
            "patterns": candidate.get("patterns", []),
            "risks": candidate.get("risks", []),
            "feature_strength": feature_vector.get("feature_strength"),
            "completeness_score": feature_vector.get("completeness_score"),
            "market_regime": feature_vector.get("market_regime"),
            "pcr": feature_vector.get("pcr"),
            "gamma": feature_vector.get("gamma"),
            "iv": feature_vector.get("iv"),
            "brain_score": score,
            "brainScore": score,
            "confidence": score,
            "strategy": scanner_name,
            "strategy_name": scanner_name,
            "strike": instrument.get("strike"),
            "option_type": instrument.get("option_type"),
            "side": instrument.get("option_type"),
            "expiry": instrument.get("expiry"),
            "instrumentId": instrument.get("trading_symbol") or instrument.get("token"),
            "instrument_id": instrument.get("trading_symbol") or instrument.get("token"),
            "brain_inputs": {
                "feature_strength": feature_vector.get("feature_strength"),
                "feature_completeness": feature_vector.get("completeness_score"),
                "market_structure": {
                    "max_pain_distance": feature_vector.get("max_pain_distance"),
                    "max_pain_distance_pct": feature_vector.get("max_pain_distance_pct"),
                    "magnet_strength": feature_vector.get("magnet_strength"),
                    "spread_pct": feature_vector.get("spread_pct"),
                },
                "oi": {
                    "oi_buildup": feature_vector.get("oi_buildup"),
                    "long_buildup": feature_vector.get("long_buildup"),
                    "short_buildup": feature_vector.get("short_buildup"),
                    "short_covering": feature_vector.get("short_covering"),
                    "long_unwinding": feature_vector.get("long_unwinding"),
                },
                "momentum": {
                    "price_acceleration": feature_vector.get("price_acceleration"),
                    "oi_acceleration": feature_vector.get("oi_acceleration"),
                    "volume_acceleration": feature_vector.get("volume_acceleration"),
                },
            },
        }

        payload_event = {
            "candidate_id": candidate_id,
            "candidate_key": candidate_key,
            "instrument": instrument,
            # ── scanner object enriched for frontend display ──
            "scanner": {
                "id": scanner_id,
                "name": scanner_name,
                "strike": instrument.get("strike"),
                "option_type": instrument.get("option_type"),
                "expiry": instrument.get("expiry"),
                "tradingsymbol": instrument.get("trading_symbol"),
                "tradingSymbol": instrument.get("trading_symbol"),
            },
            # ── Live market context (L1) ──────────────────────
            "ltp": ltp,
            "oi": oi,
            "trend": trend,
            "strength_label": strength_label,
            # ── Flattened fields for downstream access ────────────
            "scanner_id": scanner_id,
            "scanner_name": scanner_name,
            "score": score,
            "scanner_score": score,  # preserved for pipeline lineage / learning calibration
            "rank": candidate.get("rank"),
            "rank_score": candidate.get("rank_score") or score,
            "composite_score": candidate.get("composite_score") or score,
            "metadata": enriched_metadata,
            "symbol": instrument.get("symbol", "UNKNOWN"),
            "reason": candidate.get("reason"),
            "enhancement": candidate.get("enhancement_explanation"),
            "trace_id": pipeline_trace_id,
            "latency_ms": round((time.perf_counter() - data_validation_start) * 1000.0, 3),
            "underlying_metadata": underlying_metadata,
            "feature_metadata": feature_metadata,
            # ---- FIX 1: Pass full feature vector ----
            "features": feature_vector,
            "decision_tree": decision_tree,
        }

        self.bus.publish_threadsafe("SCANNER_CANDIDATE_EVENT", payload_event)
        self._published_count += 1
        # Store the latest candidate per stable symbol/instrument identity.
        self._candidate_keys[candidate_key] = candidate_id
        self._candidates[candidate_id] = payload_event
        self._results.append({"symbol": payload_event["symbol"], "score": payload_event["score"], "signal": True})
        self._history.append({"symbol": payload_event["symbol"], "score": payload_event["score"], "reason": candidate.get("reason")})

    def handle_feature_vector(self, payload: dict[str, Any]) -> None:
        if not self._running:
            return

        try:
            if not isinstance(payload, dict):
                return
            top_level_symbol = payload.get("symbol")
            raw_vector = payload.get("features") or payload
            normalized = payload.get("normalized_features")
            underlying_metadata = payload.get("underlying_metadata", {})
            # Dedicated feature_metadata channel (independent from contract metadata).
            feature_metadata = payload.get("feature_metadata") or payload.get("metadata", {})

            if not isinstance(raw_vector, dict):
                return

            # Normalise vector keys
            vector: dict[str, Any] = dict(raw_vector)
            if isinstance(normalized, dict):
                mapping = {
                    # Original mapping
                    "PRICE_ACCELERATION": "price_acceleration",
                    "VOLUME_ACCELERATION": "volume_acceleration",
                    "OI_ACCELERATION": "oi_acceleration",
                    "PCR": "pcr",
                    "GAMMA_PROXY": "gamma_proxy",
                    "MAX_PAIN_DISTANCE": "max_pain_distance",
                    "SPREAD_PCT": "spread_pct",
                    "LIQUIDITY_SCORE": "liquidity_score",
                    "CONFIDENCE": "completeness_score",
                    # ---- FIX 6: Expanded mapping ----
                    "OI_BUILDUP": "oi_buildup",
                    "LONG_BUILDUP": "long_buildup",
                    "SHORT_BUILDUP": "short_buildup",
                    "LONG_UNWINDING": "long_unwinding",
                    "SHORT_COVERING": "short_covering",
                    "OI_CHANGE_PCT": "oi_change_pct",
                    "DELTA_OI": "delta_oi",
                    "MAX_PAIN_DISTANCE_PCT": "max_pain_distance_pct",
                    "MAX_PAIN_DRIFT": "max_pain_drift",
                    "MAGNET_STRENGTH": "magnet_strength",
                    "DELTA": "delta",
                    "GAMMA": "gamma",
                    "THETA": "theta",
                    "VEGA": "vega",
                    "IV": "iv",
                }
                for src_key, dst_key in mapping.items():
                    if src_key in normalized:
                        normalized_value = normalized.get(src_key)
                        # Never overwrite a valid raw value with None.
                        if normalized_value is not None:
                            vector[dst_key] = normalized_value

            trace_symbol = top_level_symbol or vector.get("symbol") or "UNKNOWN"

            # ---- FIX 7: Add fallback fields from feature_metadata ----
            vector.setdefault("feature_strength", feature_metadata.get("feature_strength"))
            vector.setdefault("completeness_score", feature_metadata.get("completeness_score"))
            vector.setdefault("feature_state", feature_metadata.get("feature_state"))

            # ---- Warm-up guard: consume feature_metadata.feature_state ----
            # INITIALIZING means insufficient data for any meaningful scan.
            # WARMING_UP and READY both produce valid (if lower-confidence)
            # feature vectors, so we let them through and tag the candidate
            # so downstream layers can adjust confidence.
            feature_state = feature_metadata.get("feature_state") or vector.get("feature_state")
            if feature_state is None or feature_state == "INITIALIZING":
                logger.info("Skipping scanners: feature_state=%s for symbol %s", feature_state, trace_symbol)
                return

            # Tag every candidate with its warm-up status so downstream layers
            # (probability, risk, execution) can scale confidence accordingly.
            _is_warming = (feature_state == "WARMING_UP")

            decision_tree: list[dict[str, Any]] = []
            pipeline_trace_id = trace_id_service.next_id()

            self._event_count += 1
            self._last_payload = vector
            self._last_symbol_received = trace_symbol
            self._last_timestamp_received = vector.get("timestamp") or payload.get("timestamp")
            self._trace_pipeline_event("layer5.events_received", self._event_count, trace_symbol, self._last_timestamp_received)
            self._diagnostic_rejections = []
            self._scanner_rejections = []
            self._diagnostic_watchlist = []
            self._diagnostic_tradeable = []

            logger.info("FEATURE_VECTOR_UPDATED_EVENT received: %s", trace_symbol)
            try:
                PipelineLogger.log_event(event=events.SCANNER_EXECUTED, stage="Layer5", payload={"symbol": trace_symbol})
            except Exception:
                logger.exception("P3-1: suppressed exception in scanner_manager.py:545 function=<module>")

            market_data = payload.get("market_data")
            self._scan_count += 1

            # --- Stage pipeline (can be extracted later) ---
            stage_metrics: dict[str, Any] = {}
            data_validation_start = time.perf_counter()

            # Event helpers
            def _publish_scanner_event(event_type: str, payload: dict[str, Any]) -> None:
                try:
                    self._scanner_event_history.append({"event_type": event_type, "payload": payload})
                    self.bus.publish_threadsafe(event_type, payload)
                    logger.debug("[LAYER5] publish %s payload=%s", event_type, payload)
                except Exception as exc:
                    logger.exception("[LAYER5] failed publishing %s: %s", event_type, exc)

            option_symbol = trace_symbol
            underlying = payload.get("underlying")
            timestamp_iso = vector.get("timestamp") or datetime.now(timezone.utc).isoformat()
            total_processed = self._scan_count

            def publish_progress(stage: str, progress_index: int) -> None:
                _publish_scanner_event(
                    "SCANNER_PROGRESS_EVENT",
                    {
                        "symbol": option_symbol,
                        "underlying": underlying,
                        "timestamp": timestamp_iso,
                        "current_stage": stage,
                        "progress_index": progress_index,
                        "total_processed": total_processed,
                    },
                )

            def publish_stage(stage: str, status: str) -> None:
                _publish_scanner_event(
                    "SCANNER_STAGE_EVENT",
                    {
                        "symbol": option_symbol,
                        "stage": stage,
                        "status": status,
                        "timestamp": timestamp_iso,
                    },
                )

            def publish_reject(stage: str, reason: str) -> None:
                _publish_scanner_event(
                    "SCANNER_REJECT_EVENT",
                    {
                        "symbol": option_symbol,
                        "stage": stage,
                        "reason": reason,
                        "timestamp": timestamp_iso,
                    },
                )

            # DATA_VALIDATION
            publish_progress("DATA_VALIDATION", progress_index=self._scan_count)
            data_validation_passed = 1 if isinstance(vector, dict) and bool(vector.get("symbol")) else 0
            if data_validation_passed:
                publish_stage("DATA_VALIDATION", "PASSED")
            else:
                publish_reject("DATA_VALIDATION", "vector.get('symbol') is missing or false")
                return

            data_validation_values = {
                "is_dict": isinstance(vector, dict),
                "vector_symbol": vector.get("symbol"),
                "payload_symbol": top_level_symbol,
            }
            data_validation_reason = "vector contains symbol" if data_validation_passed else "vector.get('symbol') is missing or false"
            self._trace_stage(
                decision_tree,
                trace_symbol,
                "Data Validation",
                bool(data_validation_passed),
                data_validation_reason,
                "isinstance(vector, dict) and bool(vector.get('symbol'))",
                data_validation_values,
            )
            if not data_validation_passed:
                self._record_rejection(trace_symbol, "Data Validation", data_validation_reason, "isinstance(vector, dict) and bool(vector.get('symbol'))", data_validation_values)
            self._record_stage(stage_metrics, "Data Validation", 1, data_validation_passed, (time.perf_counter() - data_validation_start) * 1000.0)

            # OPTION_CHAIN_VALIDATION
            option_chain_start = time.perf_counter()
            option_chain_keys = ("volume", "oi", "iv", "pcr", "gamma", "market_data")
            option_chain_key_presence = {key: key in vector for key in option_chain_keys}
            option_chain_passed = 1 if data_validation_passed and (
                isinstance(market_data, dict) or any(option_chain_key_presence.values())
            ) else 0
            option_chain_values = {
                "data_validation_passed": data_validation_passed,
                "market_data_is_dict": isinstance(market_data, dict),
                "key_presence": option_chain_key_presence,
            }
            option_chain_reason = "market data or option-chain feature keys present" if option_chain_passed else "requires data_validation_passed and market_data dict or one option-chain key"
            self._trace_stage(
                decision_tree,
                trace_symbol,
                "Option Chain Validation",
                bool(option_chain_passed),
                option_chain_reason,
                "data_validation_passed and (isinstance(market_data, dict) or any(key in vector for key in option_chain_keys))",
                option_chain_values,
            )
            if not option_chain_passed:
                self._record_rejection(trace_symbol, "Option Chain Validation", option_chain_reason, "data_validation_passed and (isinstance(market_data, dict) or any(key in vector for key in option_chain_keys))", option_chain_values)
            self._record_stage(stage_metrics, "Option Chain Validation", data_validation_passed, option_chain_passed, (time.perf_counter() - option_chain_start) * 1000.0)

            # SCANNER EXECUTION
            candidates = []
            _emitted_candidate_enhanced = False
            for scanner_name in self.registry.list_scanners():
                scanner = self.registry.get(scanner_name)
                if scanner is None:
                    continue
                logger.info("Executing scanner: %s", scanner_name)
                result = scanner(vector)
                if result:
                    logger.info("Scanner %s produced score=%s reason=%s", scanner_name, result.get("score"), result.get("reason"))
                    enhanced = self.enhancer.enhance_candidate(result, vector, market_data)
                    if _is_warming:
                        enhanced["warmup_state"] = "WARMING_UP"

                    if not _emitted_candidate_enhanced:
                        try:
                            PipelineLogger.log_event(event=events.CANDIDATE_ENHANCED, stage="Layer5", payload={"symbol": trace_symbol})
                        except Exception:
                            logger.exception("P3-1: suppressed exception in scanner_manager.py:676 function=<module>")
                        _emitted_candidate_enhanced = True

                    logger.info(
                        "CANDIDATE_ENHANCED scanner=%s symbol=%s original_score=%s adjusted_score=%s pattern_boost=%s risk_reduction=%s contribution_weight=%s detected_risks=%s filter_decision=%s filter_reason=%s",
                        scanner_name,
                        enhanced.get("symbol") or trace_symbol,
                        enhanced.get("original_score"),
                        enhanced.get("score"),
                        enhanced.get("pattern_boost"),
                        enhanced.get("risk_reduction"),
                        enhanced.get("contribution_weight"),
                        [{"type": r.get("type"), "severity": r.get("severity"), "reason": r.get("reason")} for r in enhanced.get("risks", [])],
                        enhanced.get("filtered"),
                        enhanced.get("filter_reason"),
                    )

                    if enhanced.get("hard_reject"):
                        self._filtered_count += 1
                        self._record_rejection(
                            enhanced.get("symbol") or trace_symbol,
                            "Hard Reject",
                            enhanced.get("filter_reason") or "hard_reject",
                            "enhanced.get('hard_reject') is true",
                            {
                                "hard_reject": enhanced.get("hard_reject"),
                                "execution_metrics": enhanced.get("execution_metrics"),
                                "risks": enhanced.get("risks"),
                                "adjusted_score": enhanced.get("score"),
                            },
                        )
                        logger.warning(
                            "CANDIDATE_HARD_REJECTED scanner=%s symbol=%s score=%s reason=%s",
                            scanner_name,
                            enhanced.get("symbol") or trace_symbol,
                            enhanced.get("score"),
                            enhanced.get("filter_reason"),
                        )
                        continue

                    candidates.append(enhanced)
                    self._candidate_count += 1
                else:
                    scanner_rejection = self._diagnose_scanner_rejection(scanner_name, vector)
                    scanner_rejection["symbol"] = trace_symbol
                    self._scanner_rejections.append(scanner_rejection)
                    logger.info("Scanner %s produced no candidate", scanner_name)

            # FILTER STAGES (kept as they were)
            # LIQUIDITY FILTER
            liquidity_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("filtered"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "Liquidity Filter",
                        c.get("filter_reason") or "liquidity filter failed",
                        "c.get('filtered') is true",
                        {
                            "score": c.get("score"),
                            "adjusted_score": c.get("score"),
                            "market_data": c.get("market_data"),
                            "filter_reason": c.get("filter_reason"),
                        },
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "Liquidity Filter", len(candidates), len(filtered), (time.perf_counter() - liquidity_start) * 1000.0)
            candidates = filtered

            # OI FILTER
            oi_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("oi_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "OI Filter",
                        c.get("oi_reject_reason") or "OI filter failed",
                        "c.get('oi_reject') is true",
                        {"oi": c.get("oi"), "oi_threshold": c.get("oi_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "OI Filter", len(candidates), len(filtered), (time.perf_counter() - oi_start) * 1000.0)
            candidates = filtered

            # VOLUME FILTER
            volume_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("volume_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "Volume Filter",
                        c.get("volume_reject_reason") or "volume filter failed",
                        "c.get('volume_reject') is true",
                        {"volume": c.get("volume"), "volume_threshold": c.get("volume_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "Volume Filter", len(candidates), len(filtered), (time.perf_counter() - volume_start) * 1000.0)
            candidates = filtered

            # IV FILTER
            iv_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("iv_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "IV Filter",
                        c.get("iv_reject_reason") or "IV filter failed",
                        "c.get('iv_reject') is true",
                        {"iv": c.get("iv"), "iv_threshold": c.get("iv_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "IV Filter", len(candidates), len(filtered), (time.perf_counter() - iv_start) * 1000.0)
            candidates = filtered

            # PCR FILTER
            pcr_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("pcr_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "PCR Filter",
                        c.get("pcr_reject_reason") or "PCR filter failed",
                        "c.get('pcr_reject') is true",
                        {"pcr": c.get("pcr"), "pcr_threshold": c.get("pcr_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "PCR Filter", len(candidates), len(filtered), (time.perf_counter() - pcr_start) * 1000.0)
            candidates = filtered

            # GAMMA FILTER
            gamma_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("gamma_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "Gamma Filter",
                        c.get("gamma_reject_reason") or "gamma filter failed",
                        "c.get('gamma_reject') is true",
                        {"gamma": c.get("gamma"), "gamma_threshold": c.get("gamma_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "Gamma Filter", len(candidates), len(filtered), (time.perf_counter() - gamma_start) * 1000.0)
            candidates = filtered

            # MARKET REGIME FILTER
            regime_start = time.perf_counter()
            filtered = []
            for c in candidates:
                if c.get("regime_reject"):
                    self._filtered_count += 1
                    self._record_rejection(
                        c.get("symbol") or trace_symbol,
                        "Market Regime Filter",
                        c.get("regime_reject_reason") or "market regime filter failed",
                        "c.get('regime_reject') is true",
                        {"regime": c.get("regime"), "regime_threshold": c.get("regime_threshold")},
                    )
                    continue
                filtered.append(c)
            self._record_stage(stage_metrics, "Market Regime Filter", len(candidates), len(filtered), (time.perf_counter() - regime_start) * 1000.0)
            candidates = filtered

            # RANKING
            ranked = self.ranker.rank(candidates)
            shadow_used = False
            if not ranked and candidates:
                shadow_used = True
                ranked = list(candidates)[: getattr(self.ranker, "max_candidates", 100)]

            # PUBLISH CANDIDATES – each gets a unique ID.
            for rank, candidate in enumerate(ranked, start=1):
                candidate_id = str(uuid.uuid4())
                candidate["rank"] = rank
                candidate["composite_score"] = candidate.get("rank_score") or candidate.get("score", 0.0)
                self._publish_candidate_event(
                    candidate,
                    vector,
                    pipeline_trace_id,
                    candidate_id,
                    underlying_metadata,
                    feature_metadata,
                    decision_tree,
                    data_validation_start,
                )

            # SHADOW CANDIDATE
            if not ranked:
                shadow_candidate_id = str(uuid.uuid4())
                shadow_payload = {
                    "candidate_id": shadow_candidate_id,
                    "shadow": True,  # top-level flag for explicit shadow detection
                    "symbol": trace_symbol,
                    "score": 0.0,
                    "metadata": {
                        "scanner_name": "shadow",
                        "probability": 0.0,
                        "confidence": 0.0,
                        "market_regime": vector.get("market_regime") or vector.get("regime"),
                        "shadow": True,
                        "rejection_reason": "No ranked candidates",
                    },
                    "reason": "No ranked candidates",
                    "trace_id": pipeline_trace_id,
                    "latency_ms": round((time.perf_counter() - data_validation_start) * 1000.0, 3),
                    "shadow_reason": "No ranked candidates",
                    "decision_tree": decision_tree,
                    "scanner_rejections": self._scanner_rejections[:5],
                    "rejection_count": len(self._scanner_rejections),
                }
                self.bus.publish_threadsafe("SCANNER_CANDIDATE_EVENT", shadow_payload)
                self._published_count += 1
                self._candidates[shadow_candidate_id] = shadow_payload

                self._record_rejection(
                    trace_symbol,
                    "Probability Engine",
                    "score below threshold or no candidates reached ranker",
                    "len(ranked) > 0",
                    {"ranked": len(ranked), "candidates": len(candidates)},
                )

            # DIAGNOSTICS
            self._diagnostic_watchlist = [
                {"symbol": c.get("symbol") or trace_symbol, "score": c.get("score"), "reason": c.get("reason")}
                for c in ranked
            ]
            self._diagnostic_tradeable = list(self._diagnostic_watchlist)
            self._last_decision_tree = decision_tree

            self._last_debug_snapshot = {
                "symbols_loaded": self._scan_count,
                "scanner": {
                    "symbols_scanned": self._scan_count,
                    "passed_data_validation": data_validation_passed,
                    "passed_option_chain_validation": option_chain_passed,
                    "passed_liquidity_filter": len(candidates),
                    # other fields would be populated from actual filter stages
                },
                "stage_metrics": stage_metrics,
                "scanner_rejections": self._scanner_rejections[:10],
                "sample_rejections": self._diagnostic_rejections[:10],
                "sample_watchlist": self._diagnostic_watchlist[:5],
                "sample_tradeable": self._diagnostic_tradeable[:5],
                "decision_tree": self._last_decision_tree,
            }

            if ranked:
                try:
                    PipelineLogger.log_event(event=events.EXECUTION_COMPLETED, stage="Layer9", payload={"symbol": trace_symbol})
                except Exception:
                    logger.exception("P3-1: suppressed exception in scanner_manager.py:944 function=<module>")

        except Exception as exc:
            logger.exception("ScannerManager.handle_feature_vector() failed: %s", exc)
