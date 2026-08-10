#!/usr/bin/env python3
"""
Production Pipeline Validator (Release Gate)

Validates Layers 4-8 end-to-end using synthetic market data.
Generates JSON and Markdown reports with pass/fail status and scores.

Usage:
    python -m backend_v2.tests.production.production_pipeline_validator

Exit codes:
    0  - All validation checks passed (production ready)
    1  - One or more checks failed (release gate blocked)
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure the backend is importable
sys.path.insert(0, str(Path(__file__).parent.parent.parent.parent))

# ------------------------------------------------------------------
# Imports from the actual backend
# ------------------------------------------------------------------
from backend_v2.core.event_bus import event_bus
from backend_v2.core.underlying_registry import underlying_registry
from backend_v2.core.logger import get_logger
from backend_v2.data.feature_store import connect, DB_PATH as FEATURE_STORE_DB_PATH

# Layer 4
from backend_v2.layer4_features.feature_engine import FeatureEngine
from backend_v2.layer4_features.feature_service import FeatureEngineeringService
from backend_v2.layer4_features.market_state_store import state_store, FeatureState
from backend_v2.layer4_features.chain_aggregate import ChainAggregator
from backend_v2.layer4_features.feature_contract import (
    default_registry as contract_registry,
    SCHEMA_VERSION,
    CONTRACT_CHECKSUM,
    AUTHORITATIVE_LAYER,
    CHAIN_AGGREGATE_VERSION,
    NORMALIZATION_RULES,
)

# Layer 5
from backend_v2.layer5_scanners.scanner_manager import ScannerManager
from backend_v2.layer5_scanners.scanner_registry import ScannerRegistry
from backend_v2.layer5_scanners.candidate_ranker import CandidateRanker
from backend_v2.layer5_scanners.scanner_enhancer import ScannerEnhancer

# Layer 6
from backend_v2.layer6_probability.probability_engine import ProbabilityEngine
from backend_v2.layer6_probability.probability_registry import ProbabilityRegistry
from backend_v2.layer6_probability.scoring_engine import ScoringEngine
from backend_v2.layer6_probability.confidence_engine import ConfidenceEngine
from backend_v2.layer6_probability.brain_score_engine import BrainScoreEngine

# Layer 7
from backend_v2.layer7_signals.signal_engine import SignalEngine
from backend_v2.layer7_signals.entry_signal import EntrySignal
from backend_v2.layer7_signals.exit_signal import ExitSignal
from backend_v2.layer7_signals.risk_filter import RiskFilter
from backend_v2.layer7_signals.confirmation_engine import ConfirmationEngine

# Layer 8
from backend_v2.layer8_risk.risk_engine import RiskEngine

# ------------------------------------------------------------------
# Logger setup
# ------------------------------------------------------------------
logger = get_logger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")


# ------------------------------------------------------------------
# Synthetic data generators
# ------------------------------------------------------------------
def build_synthetic_chain(spot: float, n_strikes: int = 12) -> List[Dict[str, Any]]:
    """Generate a synthetic option chain around the given spot."""
    strikes = []
    step = 50.0
    atm = round(spot / step) * step
    for i in range(-n_strikes // 2, n_strikes // 2 + 1):
        strike = atm + i * step
        strikes.append({
            "strike": strike,
            "expiry": "2026-01-29",
            "CE": {
                "ltp": max(1.0, abs(spot - strike) * 0.3 + 5.0),
                "oi": 10000 + i * 100,
                "volume": 5000 + abs(i) * 200,
                "iv": 15.0 + abs(i) * 0.5,
                "delta": 0.5 - i * 0.02,
                "gamma": 0.01 + abs(i) * 0.001,
                "theta": -0.5 - abs(i) * 0.05,
                "vega": 0.2 + abs(i) * 0.01,
                "bid": max(0.5, abs(spot - strike) * 0.2 + 4.0),
                "ask": max(1.0, abs(spot - strike) * 0.25 + 6.0),
            },
            "PE": {
                "ltp": max(1.0, abs(spot - strike) * 0.3 + 5.0),
                "oi": 12000 - i * 100,
                "volume": 4000 + abs(i) * 150,
                "iv": 15.0 + abs(i) * 0.5,
                "delta": -0.5 + i * 0.02,
                "gamma": 0.01 + abs(i) * 0.001,
                "theta": -0.5 - abs(i) * 0.05,
                "vega": 0.2 + abs(i) * 0.01,
                "bid": max(0.5, abs(spot - strike) * 0.2 + 4.0),
                "ask": max(1.0, abs(spot - strike) * 0.25 + 6.0),
            },
        })
    return strikes


def generate_ticks(symbol: str, start_spot: float, n_ticks: int = 200) -> List[Dict[str, Any]]:
    """Generate synthetic ticks to warm up the state store."""
    ticks = []
    for i in range(n_ticks):
        spot = start_spot + i * 0.5
        ticks.append({
            "symbol": symbol,
            "ltp": spot,
            "spot": spot,
            "max_pain": spot,
            "high": spot + 2.0,
            "low": spot - 2.0,
            "volume": 1000 + i * 10,
            "oi": 100000 + i * 100,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    return ticks


# ------------------------------------------------------------------
# Validator class
# ------------------------------------------------------------------
@dataclass
class LayerResult:
    name: str
    passed: bool
    score: Optional[float] = None
    details: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class ProductionPipelineValidator:
    """Orchestrates the full pipeline validation and report generation."""

    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or ":memory:"
        self.results: Dict[str, LayerResult] = {}
        self.overall_passed = True
        self.overall_score = 0.0
        self.captured_at = datetime.now(timezone.utc).isoformat()

        # Synthetic constants
        self.symbol = "NIFTY"
        self.underlying = "NIFTY"
        self.spot = 1110.0
        self.ticks = generate_ticks(self.symbol, 1000.0, 200)
        self.chain = build_synthetic_chain(self.spot)

        # Components (initialized in run)
        self.feature_service: Optional[FeatureEngineeringService] = None
        self.scanner_manager: Optional[ScannerManager] = None
        self.probability_engine: Optional[ProbabilityEngine] = None
        self.signal_engine: Optional[SignalEngine] = None
        self.risk_engine: Optional[RiskEngine] = None

    def run(self) -> bool:
        """Execute all validation steps."""
        logger.info("=" * 70)
        logger.info("PRODUCTION PIPELINE VALIDATOR")
        logger.info("=" * 70)
        try:
            self._prepare_environment()
            self._validate_storage_backend()
            self._validate_layer4()
            self._validate_layer5()
            self._validate_layer45_ready_state()
            self._validate_layer6()
            self._validate_layer7()
            self._validate_layer8()
            self._validate_end_to_end()
            self._compute_overall()
            self._generate_reports()
            return self.overall_passed
        except Exception as e:
            logger.exception("Validator crashed: %s", e)
            self.overall_passed = False
            return False

    # ------------------------------------------------------------------
    # Setup
    # ------------------------------------------------------------------
    def _prepare_environment(self) -> None:
        """Initialise components and reset state."""
        # Reset state store
        state_store.reset()

        # Seed state store with historical ticks
        for tick in self.ticks:
            state_store.update(
                spot=tick["spot"],
                max_pain=tick.get("max_pain"),
                high=tick.get("high"),
                low=tick.get("low"),
                volume=tick.get("volume"),
                oi=tick.get("oi"),
                timestamp=tick.get("timestamp"),
            )

        # Instantiate Layer 4 service
        self.feature_service = FeatureEngineeringService(
            bus=event_bus,
            feature_engine=FeatureEngine,
            db_path=self.db_path,
        )

        # Layer 5: Scanner Manager
        registry = ScannerRegistry()
        ranker = CandidateRanker()
        enhancer = ScannerEnhancer()
        self.scanner_manager = ScannerManager(
            bus=event_bus,
            registry=registry,
            ranker=ranker,
            enhancer=enhancer,
        )
        self.scanner_manager.initialize()

        # Layer 6: Probability
        prob_registry = ProbabilityRegistry()
        confidence_engine = ConfidenceEngine()
        scoring_engine = ScoringEngine(registry=prob_registry, confidence_engine=confidence_engine)
        self.probability_engine = ProbabilityEngine(
            registry=prob_registry,
            scoring_engine=scoring_engine,
            confidence_engine=confidence_engine,
            brain_score_engine=BrainScoreEngine(),
        )

        # Layer 7: Signal
        entry = EntrySignal()
        exit_sig = ExitSignal()
        risk_filter = RiskFilter()
        confirmation = ConfirmationEngine()
        self.signal_engine = SignalEngine(
            entry_signal=entry,
            exit_signal=exit_sig,
            risk_filter=risk_filter,
            confirmation_engine=confirmation,
        )

        # Layer 8: Risk
        self.risk_engine = RiskEngine()

    # ------------------------------------------------------------------
    # Storage backend validation
    # ------------------------------------------------------------------
    def _validate_storage_backend(self) -> None:
        """Validate that the feature_store DB path points to the new backend_v2 location."""
        logger.info("Validating storage backend...")
        errors = []
        result = LayerResult(name="Storage Backend", passed=True, score=100.0)

        try:
            db_path = Path(FEATURE_STORE_DB_PATH)
            result.details["db_path"] = str(db_path)
            result.details["db_parent_exists"] = db_path.parent.exists()

            # Must point to backend_v2/storage/predictions.db
            if "backend_legacy" in str(db_path).lower():
                errors.append(f"DB_PATH still points to legacy location: {db_path}")
            if not str(db_path.resolve()).lower().endswith(("predictions.db", "predictions.sqlite")):
                errors.append(f"DB_PATH does not end with predictions.db: {db_path}")
            if "backend_v2" not in str(db_path.resolve()).lower():
                errors.append(f"DB_PATH not under backend_v2: {db_path}")

            if not db_path.parent.exists():
                errors.append(f"DB parent directory does not exist: {db_path.parent}")
            else:
                # Verify the parent is writable and DB resolvable
                try:
                    with connect() as conn:
                        conn.execute("SELECT 1")
                    result.details["db_connectable"] = True
                except Exception as e:
                    result.details["db_connectable"] = False
                    errors.append(f"DB not connectable: {e}")

            result.details["expected_prefix"] = "backend_v2/storage/predictions.db"
        except Exception as e:
            errors.append(f"Exception during storage backend validation: {e}")
            logger.exception("Storage backend validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["storage_backend"] = result
        logger.info(f"  Storage Backend {'PASS' if result.passed else 'FAIL'} (path={result.details.get('db_path')})")

    # ------------------------------------------------------------------
    # Layer 4 validation
    # ------------------------------------------------------------------
    def _validate_layer4(self) -> None:
        logger.info("Validating Layer 4...")
        errors = []
        result = LayerResult(name="Layer 4", passed=True, score=0.0)

        try:
            # 1. Contract loads and checksum
            contract = contract_registry.export_contract()
            if contract["checksum"] != CONTRACT_CHECKSUM:
                errors.append("Contract checksum mismatch")
            if contract["version"] != SCHEMA_VERSION:
                errors.append("Contract version mismatch")
            if contract["authoritative_layer"] != AUTHORITATIVE_LAYER:
                errors.append("Authoritative layer mismatch")

            # 2. Feature Registry
            registry_ok = contract_registry.validate_contract()
            if not registry_ok["valid"]:
                errors.append(f"Registry validation failed: {registry_ok['errors']}")

            # 3. Build a feature vector
            market_data = {
                "spot": self.spot,
                "pcr": 1.05,
                "change_pcr": {"pcr_change": 0.02},
                "max_pain": self.spot,
                "vix": 16.0,
                "spread": 0.5,
                "flow_bias": "NEUTRAL",
                "volatility_regime": "NORMAL",
                "magnet_score": 0.2,
                "drift": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
            vector = self.feature_service.feature_engine.build_feature_vector(
                self.symbol,
                self.chain,
                market_data,
                regime_data,
                chain_aggregate=None,
            )

            # 4. Feature completeness
            completeness = vector.get("completeness_score", 0.0)
            if completeness < 90.0:
                errors.append(f"Feature completeness {completeness:.1f}% < 90%")

            # 5. Missing features (contract validation)
            contract_validation = contract_registry.validate_vector(vector)
            if not contract_validation["valid"]:
                errors.append(f"Contract validation failed: {contract_validation['missing']}")

            # 6. Derived scores
            derived = vector.get("derived_scores", {})
            derived_validation = contract_registry.validate_derived_scores(derived)
            if not derived_validation["valid"]:
                errors.append(f"Derived score validation failed: {derived_validation['missing']}")

            # 7. Normalization metadata present
            norm_meta = vector.get("_normalization")
            if not norm_meta:
                errors.append("Normalization metadata missing")

            # 8. Metadata
            meta = vector.get("feature_metadata") or self.feature_service.feature_engine.build_feature_metadata(vector)
            if not meta.get("feature_state"):
                errors.append("Feature state missing in metadata")

            # 9. Persistence - store the vector and verify it was stored
            try:
                self.feature_service._store_feature_vector({
                    "timestamp": vector.get("timestamp"),
                    "symbol": vector.get("symbol"),
                    "underlying": vector.get("underlying"),
                    "option_type": vector.get("option_type"),
                    "strike": vector.get("strike"),
                    "spot": vector.get("spot"),
                    "expiry": vector.get("expiry"),
                    "features": vector,
                    "normalized_features": vector.get("normalized_features"),
                    "feature_quality": {"valid": True},
                    "feature_drift": {},
                    "contribution_breakdown": {},
                    "detailed_explanation": {},
                })
                with connect(self.db_path) as conn:
                    row = conn.execute("SELECT 1 FROM AI_FEATURE_SNAPSHOTS WHERE symbol=?", (vector.get("symbol"),)).fetchone()
                    if not row:
                        errors.append("Snapshot not created")
            except Exception as e:
                errors.append(f"Persistence error: {e}")

            # 10. Event creation - we simulate by building the event
            event = self.feature_service._build_contract_vector(
                chain_snapshot={"spot": self.spot, "symbol": self.symbol},
                strike_row={"strike": self.spot, "CE": {}, "PE": {}},
                contract={"tradingsymbol": "NIFTYCE1110"},
                option_type="CE",
                market_data=market_data,
                chain_aggregate={"chain_aggregate": {}},
            )
            if event is None:
                errors.append("Event creation failed")

            result.score = completeness
            result.details["completeness"] = completeness
            result.details["vector_keys"] = list(vector.keys())

        except Exception as e:
            errors.append(f"Exception during Layer 4: {e}")
            logger.exception("Layer 4 validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer4"] = result
        logger.info(f"  Layer 4 {'PASS' if result.passed else 'FAIL'} (completeness={result.score:.1f}%)")

    # ------------------------------------------------------------------
    # Layer 5 validation
    # ------------------------------------------------------------------
    def _validate_layer5(self) -> None:
        logger.info("Validating Layer 5...")
        errors = []
        result = LayerResult(name="Layer 5", passed=True, score=0.0)
        try:
            # We need to simulate a feature vector payload and run the scanner manager
            market_data = {
                "spot": self.spot,
                "pcr": 1.05,
                "change_pcr": {"pcr_change": 0.02},
                "max_pain": self.spot,
                "vix": 16.0,
                "spread": 0.5,
                "flow_bias": "NEUTRAL",
                "volatility_regime": "NORMAL",
                "magnet_score": 0.2,
                "drift": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
            vector = self.feature_service.feature_engine.build_feature_vector(
                self.symbol,
                self.chain,
                market_data,
                regime_data,
                chain_aggregate=None,
            )
            payload = {
                "symbol": self.symbol,
                "features": vector,
                "normalized_features": vector.get("normalized_features", {}),
                "market_data": market_data,
                "underlying_metadata": {},
                "feature_metadata": vector.get("feature_metadata", {}),
                "metadata": vector.get("feature_metadata", {}),
                "timestamp": vector.get("timestamp"),
            }
            self.scanner_manager.handle_feature_vector(payload)

            candidates = self.scanner_manager.get_candidates()
            if not candidates:
                errors.append("No candidates generated")
            else:
                result.details["candidate_count"] = len(candidates)
                real_candidates = [c for c in candidates if not c.get("shadow", False)]
                result.details["real_candidates"] = len(real_candidates)
                if not real_candidates:
                    errors.append("No real (non-shadow) candidates")
                if self.scanner_manager._scan_count < 1:
                    errors.append("No scanners executed")

                scores = [c.get("score", 0.0) for c in real_candidates]
                if scores:
                    avg_score = sum(scores) / len(scores)
                    result.score = avg_score
                    if avg_score < 90.0:
                        errors.append(f"Average candidate quality {avg_score:.1f} < 90%")
                else:
                    result.score = 0.0

        except Exception as e:
            errors.append(f"Exception during Layer 5: {e}")
            logger.exception("Layer 5 validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer5"] = result
        logger.info(f"  Layer 5 {'PASS' if result.passed else 'FAIL'} (candidates={result.details.get('real_candidates', 0)})")

    # ------------------------------------------------------------------
    # Layer 4 -> 5 READY-state validation
    # ------------------------------------------------------------------
    def _validate_layer45_ready_state(self) -> None:
        """Drive the live OPTION_CHAIN_UPDATED_EVENT -> process_chain path and
        assert that state_store reaches READY and the scanner receives events."""
        logger.info("Validating Layer 4 -> 5 READY-state pipeline...")
        errors = []
        result = LayerResult(name="Layer 4->5 Ready State", passed=True, score=0.0)

        try:
            # Reset state store so we start cold (INITIALIZING), exactly like a
            # fresh backend boot where only OPTION_CHAIN_UPDATED_EVENT drives L4.
            state_store.reset()
            self.scanner_manager._event_count = 0
            self.scanner_manager._scan_count = 0
            self.scanner_manager._candidate_count = 0

            start_state = state_store.get_feature_state().value
            result.details["start_state"] = start_state

            # Feed enough distinct chains so spot_history accumulates to READY.
            n_chains = 40
            for i in range(n_chains):
                spot = 1100.0 + i * 2.0
                chain_payload = {
                    "symbol": self.symbol,
                    "underlying": self.underlying,
                    "spot": spot,
                    "max_pain": spot,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "strikes": build_synthetic_chain(spot),
                }
                # process_chain seeds state_store via _seed_state_from_chain and
                # publishes FEATURE_VECTOR_UPDATED_EVENT through feature_manager.
                vectors = self.feature_service.process_chain(chain_payload)
                for vector in vectors:
                    self.scanner_manager.handle_feature_vector(vector)

            end_state = state_store.get_feature_state().value
            result.details["end_state"] = end_state
            result.details["events_received"] = self.scanner_manager._event_count
            result.details["scans_executed"] = self.scanner_manager._scan_count
            result.details["candidates_generated"] = self.scanner_manager._candidate_count

            if end_state != FeatureState.READY.value:
                errors.append(f"state_store not READY (got {end_state})")
            if self.scanner_manager._event_count <= 0:
                errors.append("Scanner events_received == 0 (warm-up guard still skipping)")
            if self.scanner_manager._scan_count <= 0:
                errors.append("Scanner scans_executed == 0")

            candidates = self.scanner_manager.get_candidates()
            real_candidates = [c for c in candidates if not c.get("shadow", False)]
            result.details["real_candidates"] = len(real_candidates)
            if not real_candidates:
                errors.append("No real candidates populated after reaching READY")

            result.score = 100.0 if not errors else 0.0
        except Exception as e:
            errors.append(f"Exception during Layer 4->5 ready-state validation: {e}")
            logger.exception("Layer 4->5 ready-state validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer45_ready"] = result
        logger.info(
            "  Layer 4->5 Ready State %s (state=%s events=%s real_candidates=%s)",
            "PASS" if result.passed else "FAIL",
            result.details.get("end_state"),
            result.details.get("events_received"),
            result.details.get("real_candidates"),
        )

    # ------------------------------------------------------------------
    # Layer 6 validation
    # ------------------------------------------------------------------
    def _validate_layer6(self) -> None:
        logger.info("Validating Layer 6...")
        errors = []
        result = LayerResult(name="Layer 6", passed=True, score=0.0)

        try:
            market_data = {
                "spot": self.spot,
                "pcr": 1.05,
                "change_pcr": {"pcr_change": 0.02},
                "max_pain": self.spot,
                "vix": 16.0,
                "spread": 0.5,
                "flow_bias": "NEUTRAL",
                "volatility_regime": "NORMAL",
                "magnet_score": 0.2,
                "drift": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
            vector = self.feature_service.feature_engine.build_feature_vector(
                self.symbol,
                self.chain,
                market_data,
                regime_data,
                chain_aggregate=None,
            )
            candidate = {
                "symbol": self.symbol,
                "scanner_score": 60.0,
                "metadata": {
                    "scanner_name": "test",
                    "pcr": vector.get("pcr", 1.0),
                    "regime": vector.get("regime", "UNKNOWN"),
                    "feature_strength": vector.get("feature_strength", 0.0),
                    "gamma": vector.get("gamma", 0.0),
                    "magnet_score": vector.get("magnet_strength", 0.0),
                    "patterns": [],
                    "risks": [],
                },
                "features": vector,
                "feature_metadata": vector.get("feature_metadata", {}),
                "underlying_metadata": {},
            }

            prob_result = self.probability_engine.score_candidate(candidate)
            result.details = prob_result

            probability = prob_result.get("probability", 0.0)
            confidence = prob_result.get("confidence", 0.0)
            brain_score = prob_result.get("brain_score", 0.0)
            result.score = (probability + confidence + brain_score) / 3.0

            if probability < 80.0:
                errors.append(f"Probability {probability:.1f} < 80%")
            if confidence < 85.0:
                errors.append(f"Confidence {confidence:.1f} < 85%")
            if brain_score < 85.0:
                errors.append(f"Brain Score {brain_score:.1f} < 85%")

            if not self.probability_engine.registry.get_count() > 0:
                errors.append("Probability registry has no specialists")

        except Exception as e:
            errors.append(f"Exception during Layer 6: {e}")
            logger.exception("Layer 6 validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer6"] = result
        logger.info(f"  Layer 6 {'PASS' if result.passed else 'FAIL'} (avg={result.score:.1f})")

    # ------------------------------------------------------------------
    # Layer 7 validation
    # ------------------------------------------------------------------
    def _validate_layer7(self) -> None:
        logger.info("Validating Layer 7...")
        errors = []
        result = LayerResult(name="Layer 7", passed=True, score=0.0)

        try:
            market_data = {
                "spot": self.spot,
                "pcr": 1.05,
                "change_pcr": {"pcr_change": 0.02},
                "max_pain": self.spot,
                "vix": 16.0,
                "spread": 0.5,
                "flow_bias": "NEUTRAL",
                "volatility_regime": "NORMAL",
                "magnet_score": 0.2,
                "drift": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
            vector = self.feature_service.feature_engine.build_feature_vector(
                self.symbol,
                self.chain,
                market_data,
                regime_data,
                chain_aggregate=None,
            )
            candidate = {
                "symbol": self.symbol,
                "scanner_score": 60.0,
                "metadata": {
                    "scanner_name": "test",
                    "pcr": vector.get("pcr", 1.0),
                    "regime": vector.get("regime", "UNKNOWN"),
                    "feature_strength": vector.get("feature_strength", 0.0),
                    "gamma": vector.get("gamma", 0.0),
                    "magnet_score": vector.get("magnet_strength", 0.0),
                    "patterns": [],
                    "risks": [],
                },
                "features": vector,
                "feature_metadata": vector.get("feature_metadata", {}),
                "underlying_metadata": {},
            }
            prob_result = self.probability_engine.score_candidate(candidate)
            probability = prob_result.get("probability", 0.0)
            confidence = prob_result.get("confidence", 0.0)
            brain_score = prob_result.get("brain_score", 0.0)

            signal_payload = {
                **candidate,
                "probability": probability,
                "confidence": confidence,
                "brain_score": brain_score,
                "win_probability": probability,
            }

            signal = self.signal_engine.generate_signal(signal_payload)
            result.details["action"] = signal.action
            result.details["strength"] = signal.strength
            result.details["metadata"] = signal.metadata

            if signal.action not in ("BUY", "SELL", "HOLD", "NO_TRADE"):
                errors.append(f"Invalid signal action: {signal.action}")
            if signal.strength < 0 or signal.strength > 1:
                errors.append(f"Signal strength out of range: {signal.strength}")

            if probability > 70 and signal.action in ("BUY", "SELL"):
                pass
            elif probability <= 70 and signal.action == "NO_TRADE":
                pass
            else:
                errors.append(f"Signal action '{signal.action}' does not align with probability {probability:.1f}")

            if not hasattr(signal, "confirmed") or signal.confirmed is not True:
                errors.append("Signal not confirmed")

            if signal.metadata.get("conflict_resolution", "NONE") not in ("NONE", "RESOLVED"):
                errors.append(f"Unresolved conflict: {signal.metadata.get('conflict_resolution')}")

            result.score = signal.strength * 100.0

        except Exception as e:
            errors.append(f"Exception during Layer 7: {e}")
            logger.exception("Layer 7 validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer7"] = result
        logger.info(f"  Layer 7 {'PASS' if result.passed else 'FAIL'} (action={result.details.get('action')})")

    # ------------------------------------------------------------------
    # Layer 8 validation
    # ------------------------------------------------------------------
    def _validate_layer8(self) -> None:
        logger.info("Validating Layer 8...")
        errors = []
        result = LayerResult(name="Layer 8", passed=True, score=0.0)

        try:
            market_data = {
                "spot": self.spot,
                "pcr": 1.05,
                "change_pcr": {"pcr_change": 0.02},
                "max_pain": self.spot,
                "vix": 16.0,
                "spread": 0.5,
                "flow_bias": "NEUTRAL",
                "volatility_regime": "NORMAL",
                "magnet_score": 0.2,
                "drift": 0.0,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            regime_data = {"market_regime": "MOMENTUM_BULL", "volatility_regime": "NORMAL", "trend": "MOMENTUM_BULL"}
            vector = self.feature_service.feature_engine.build_feature_vector(
                self.symbol,
                self.chain,
                market_data,
                regime_data,
                chain_aggregate=None,
            )
            candidate = {
                "symbol": self.symbol,
                "scanner_score": 60.0,
                "metadata": {
                    "scanner_name": "test",
                    "pcr": vector.get("pcr", 1.0),
                    "regime": vector.get("regime", "UNKNOWN"),
                    "feature_strength": vector.get("feature_strength", 0.0),
                    "gamma": vector.get("gamma", 0.0),
                    "magnet_score": vector.get("magnet_strength", 0.0),
                    "patterns": [],
                    "risks": [],
                },
                "features": vector,
                "feature_metadata": vector.get("feature_metadata", {}),
                "underlying_metadata": {},
            }
            prob_result = self.probability_engine.score_candidate(candidate)
            probability = prob_result.get("probability", 0.0)
            confidence = prob_result.get("confidence", 0.0)
            brain_score = prob_result.get("brain_score", 0.0)
            signal_payload = {
                **candidate,
                "probability": probability,
                "confidence": confidence,
                "brain_score": brain_score,
                "win_probability": probability,
            }
            signal = self.signal_engine.generate_signal(signal_payload)

            risk_payload = {
                "symbol": self.symbol,
                "action": signal.action,
                "strength": signal.strength,
                "brain_score": brain_score,
                "metadata": {
                    "pcr": vector.get("pcr", 1.0),
                    "regime": vector.get("regime", "UNKNOWN"),
                    "feature_strength": vector.get("feature_strength", 0.0),
                    "iv": vector.get("iv_proxy", 0.0),
                    "gamma": vector.get("gamma", 0.0),
                    "spread_pct": vector.get("spread_pct", 0.0),
                    "volume": vector.get("volume", 0.0),
                    "oi": vector.get("oi", 0.0),
                    # Layer 19 allocation inputs (broker/price owned).
                    "total_capital": 1000000.0,
                    "reserved_capital": 10000.0,
                    "live_price": self.spot,
                    "market_session": "OPEN",
                    "stoploss": 0.98 * self.spot,
                    "target": 1.05 * self.spot,
                },
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            risk_result = self.risk_engine.evaluate(risk_payload)
            result.details = risk_result

            approved = risk_result.get("approved", False)
            reasons = risk_result.get("reasons", [])
            calc_status = risk_result.get("calculation_status", "NOT_COMPUTED")

            if not approved:
                errors.append(f"Risk not approved: {reasons}")

            # Status-driven numeric checks: when Layer 19 could not compute the
            # allocation (market closed / no live price / no capital), the
            # per-trade numbers are legitimately None — never fabricate, never fail.
            if calc_status == "SUCCESS":
                rr = risk_result.get("risk_reward_ratio")
                if rr is None or rr < 2.0:
                    errors.append(f"Risk/Reward ratio {rr if rr is not None else 'None'} < 2.0")

                pos_size = risk_result.get("position_size")
                if pos_size is None or pos_size <= 0:
                    errors.append("Position size invalid")

                cap_alloc = risk_result.get("capital_allocation_percent")
                if cap_alloc is None or cap_alloc <= 0 or cap_alloc > 5.0:
                    errors.append(f"Capital allocation {cap_alloc if cap_alloc is not None else 'None'}% out of range")
            else:
                result.details["capital_status_deferred"] = calc_status

            # Layer 8 owned gates always apply (independent of allocation status).
            spread = risk_result.get("spread_ok", False)
            if not spread:
                errors.append("Spread check failed")

            liquidity = risk_result.get("liquidity_ok", False)
            if not liquidity:
                errors.append("Liquidity check failed")

            stoploss = risk_result.get("stoploss")
            if stoploss is None:
                errors.append("Stoploss not set")

            risk_score = risk_result.get("risk_score", 0.0)
            result.score = risk_score

        except Exception as e:
            errors.append(f"Exception during Layer 8: {e}")
            logger.exception("Layer 8 validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["layer8"] = result
        logger.info(f"  Layer 8 {'PASS' if result.passed else 'FAIL'} (approved={result.details.get('approved', False)})")

    # ------------------------------------------------------------------
    # End-to-end validation
    # ------------------------------------------------------------------
    def _validate_end_to_end(self) -> None:
        logger.info("Validating end-to-end pipeline...")
        errors = []
        result = LayerResult(name="End-to-End", passed=True, score=0.0)

        try:
            candidates = self.scanner_manager.get_candidates()
            real_candidates = [c for c in candidates if not c.get("shadow", False)]
            if not real_candidates:
                errors.append("No real candidates for end-to-end")
            else:
                candidate_ids = [c.get("candidate_id") for c in real_candidates]
                if len(set(candidate_ids)) != len(candidate_ids):
                    errors.append("Duplicate candidate IDs found")

            for layer_name, layer_res in self.results.items():
                if not layer_res.passed:
                    errors.append(f"Layer {layer_name} did not pass")

            risk_result = self.results.get("layer8", {}).details
            for key, value in risk_result.items():
                if isinstance(value, float):
                    if value != value or value == float("inf"):
                        errors.append(f"NaN/Inf found in risk result: {key}={value}")

            signal_result = self.results.get("layer7", {}).details
            if "action" not in signal_result:
                errors.append("Signal missing 'action'")
            if "strength" not in signal_result:
                errors.append("Signal missing 'strength'")

            if "approved" not in risk_result:
                errors.append("Risk result missing 'approved'")

        except Exception as e:
            errors.append(f"End-to-end exception: {e}")
            logger.exception("End-to-end validation failed")

        result.errors = errors
        result.passed = len(errors) == 0
        self.results["end_to_end"] = result
        logger.info(f"  End-to-End {'PASS' if result.passed else 'FAIL'}")

    # ------------------------------------------------------------------
    # Scoring and reporting
    # ------------------------------------------------------------------
    def _compute_overall(self) -> None:
        scores = []
        for layer_name, res in self.results.items():
            if res.score is not None:
                scores.append(res.score)
        if scores:
            self.overall_score = sum(scores) / len(scores)
        else:
            self.overall_score = 0.0
        all_passed = all(res.passed for res in self.results.values())
        self.overall_passed = all_passed

    def _generate_reports(self) -> None:
        # JSON
        report_dir = Path(__file__).parent.parent.parent.parent / "reports"
        report_dir.mkdir(exist_ok=True)

        json_path = report_dir / "production_validation.json"
        json_data = {
            "captured_at": self.captured_at,
            "overall_score": round(self.overall_score, 1),
            "status": "PASS" if self.overall_passed else "FAIL",
            "layers": {
                name: {
                    "passed": res.passed,
                    "score": round(res.score, 1) if res.score is not None else None,
                    "errors": res.errors,
                }
                for name, res in self.results.items()
            }
        }
        with open(json_path, "w") as f:
            json.dump(json_data, f, indent=2)
        logger.info(f"JSON report written to {json_path}")

        # Markdown
        md_path = report_dir / "PRODUCTION_VALIDATION.md"
        with open(md_path, "w") as f:
            f.write("# PRODUCTION VALIDATION REPORT\n\n")
            f.write(f"Captured at: {self.captured_at}\n\n")
            f.write("## Overall\n\n")
            f.write(f"- Status: **{'PASS' if self.overall_passed else 'FAIL'}**\n")
            f.write(f"- Overall Score: **{self.overall_score:.1f}%**\n\n")
            f.write("## Layer Results\n\n")
            for name, res in self.results.items():
                f.write(f"### {name}\n")
                f.write(f"- Passed: {'YES' if res.passed else 'NO'}\n")
                if res.score is not None:
                    f.write(f"- Score: {res.score:.1f}\n")
                if res.errors:
                    f.write(f"- Errors:\n")
                    for err in res.errors:
                        f.write(f"  - {err}\n")
                if res.details:
                    f.write("- Details:\n")
                    for k, v in res.details.items():
                        f.write(f"  - {k}: {v}\n")
                f.write("\n")
            f.write("---\n")
            f.write("Generated by Production Pipeline Validator\n")
        logger.info(f"Markdown report written to {md_path}")

        # Also print summary to console
        logger.info("=" * 70)
        logger.info("SUMMARY")
        logger.info("=" * 70)
        for name, res in self.results.items():
            status = "PASS" if res.passed else "FAIL"
            if res.score is not None:
                logger.info("  %s: %s (score=%.1f)", name, status, res.score)
            else:
                logger.info("  %s: %s (score=N/A)", name, status)
        logger.info(f"OVERALL: {'PASS' if self.overall_passed else 'FAIL'} (score={self.overall_score:.1f}%)")
        logger.info("=" * 70)


# ------------------------------------------------------------------
# Main entry point
# ------------------------------------------------------------------
def main() -> int:
    validator = ProductionPipelineValidator(db_path=":memory:")
    passed = validator.run()
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
