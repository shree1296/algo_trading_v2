import json
import logging
import math
import sqlite3
from datetime import datetime
from threading import RLock
from typing import Any

from backend_v2.core.event_bus import event_bus
from backend_v2.core.underlying_registry import underlying_registry
from backend_v2.data.feature_store import connect

from .feature_engine import FeatureEngine
from .chain_aggregate import ChainAggregator
from .market_state_store import state_store, FeatureState

# ---- Import the canonical feature contract ----
from . import feature_contract
from .feature_contract import (
    default_registry as contract_registry,
    SCHEMA_VERSION,
    CONTRACT_CHECKSUM,
    AUTHORITATIVE_LAYER,
    CHAIN_AGGREGATE_VERSION,
    NORMALIZATION_RULES,
)

logger = logging.getLogger(__name__)

AI_FEATURE_HISTORY_SCHEMA_VERSION = "layer4_feature_history_v2"
AI_FEATURE_HISTORY_COLUMNS: dict[str, str] = {
    "id": "INTEGER PRIMARY KEY AUTOINCREMENT",
    "timestamp": "TEXT",
    "symbol": "TEXT",
    "underlying": "TEXT",
    "option_type": "TEXT",
    "strike": "REAL",
    "spot": "REAL",
    "expiry": "TEXT",
    "regime": "TEXT",
    "features_json": "TEXT",
    "normalized_json": "TEXT",
    "quality_json": "TEXT",
    "drift_json": "TEXT",
    "contribution_breakdown_json": "TEXT",
    "detailed_explanation_json": "TEXT",
}
AI_FEATURE_HISTORY_INSERT_COLUMNS = [
    "timestamp",
    "symbol",
    "underlying",
    "option_type",
    "strike",
    "spot",
    "expiry",
    "regime",
    "features_json",
    "normalized_json",
    "quality_json",
    "drift_json",
    "contribution_breakdown_json",
    "detailed_explanation_json",
]

# ---- Centralised event type constant ----
EVENT_TYPE_FEATURE_VECTOR_UPDATED = "FEATURE_VECTOR_UPDATED_EVENT"


class FeatureEngineeringService:
    """Layer 4 feature-engineering service with persistence and validation."""

    def __init__(self, bus: Any = None, feature_engine: Any | None = None, db_path: Any = None) -> None:
        self.bus = bus or event_bus
        self.feature_engine = feature_engine or FeatureEngine
        self.db_path = db_path
        self._lock = RLock()
        self.latest_regime: dict[str, Any] = {}
        self.latest_chain_snapshots: dict[str, dict[str, Any]] = {}
        self.previous_feature_scores: dict[str, dict[str, float]] = {}
        self.feature_importance = self._load_feature_importance()
        self._migration_performed = False
        self._migration_added_columns: list[str] = []
        self._init_storage()
        self._last_processed_pairs: dict[str, tuple[str, str]] = {}
        self._regime_version: str | None = None
        self._insert_counter: int = 0
        self._history_seeded = False

        # ---- Validate contract at startup ----
        validation = contract_registry.validate_contract()
        if not validation["valid"]:
            logger.error("Feature contract validation failed: %s", validation["errors"])
        for warning in validation["warnings"]:
            logger.warning("Feature contract warning: %s", warning)

        # ---- Validate consumers ----
        self._validate_consumers()

    def _validate_consumers(self) -> None:
        """Ensure every feature has at least one consumer (or is explicitly marked)."""
        for name, defn in contract_registry.list_features_by_def().items():
            if not defn.consumers:
                if defn.status == feature_contract.FeatureStatus.FUTURE:
                    logger.info("Future feature '%s' has no consumers (expected).", name)
                elif defn.status == feature_contract.FeatureStatus.DEPRECATED:
                    logger.info("Deprecated feature '%s' has no consumers (acceptable).", name)
                else:
                    logger.error("ACTIVE/EXPERIMENTAL feature '%s' has no consumers. Please add consumers or update status.", name)

    def process_regime(self, payload: dict[str, Any]) -> None:
        if not isinstance(payload, dict):
            return
        regime = payload.get("regime") or payload.get("market_regime")
        if regime:
            self.latest_regime = dict(payload)

    def process_tick(self, payload: dict[str, Any]) -> dict[str, Any] | None:
        if not isinstance(payload, dict):
            return None
        try:
            symbol = payload.get("symbol")
            spot = payload.get("ltp") or payload.get("spot")
            max_pain = payload.get("max_pain")
            drift = payload.get("drift", 0.0)

            if not self._history_seeded and payload.get("history"):
                history = payload["history"]
                state_store.seed_history(
                    close=history.get("close", []),
                    high=history.get("high", []),
                    low=history.get("low", []),
                    volume=history.get("volume", []),
                    oi=history.get("oi", []),
                    max_pain=history.get("max_pain", []),
                    timestamps=history.get("timestamp", []),
                )
                self._history_seeded = True

            if symbol and spot is not None:
                state_store.update(
                    spot=spot,
                    max_pain=max_pain,
                    drift=drift,
                    high=payload.get("high"),
                    low=payload.get("low"),
                    volume=payload.get("volume"),
                    oi=payload.get("oi"),
                    timestamp=payload.get("timestamp"),
                )
            return {"status": "ok", "symbol": symbol, "spot": spot}
        except Exception:
            logger.exception("Error handling tick update")
            return None

    def process_chain(self, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if not isinstance(payload, dict):
            return []
        vectors: list[dict[str, Any]] = []
        for chain in self._iter_chains(payload):
            underlying = chain.get("symbol") or chain.get("underlying") or "unknown"
            self.latest_chain_snapshots[underlying] = chain
            # ── Seed state_store with the real chain snapshot so Layer 4
            #    reaches READY and the Layer 5 scanner stops skipping events.
            #    Uses only real market data (spot/oi/volume from the chain).
            self._seed_state_from_chain(chain)
            chain_version = self._version_from_chain(chain)
            regime_version = self._regime_version
            last = self._last_processed_pairs.get(underlying)
            if last != (regime_version, chain_version):
                generated = self.build_feature_vectors(chain)
                for vector in generated:
                    self._store_feature_vector(vector)
                    vectors.append(vector)
                self._last_processed_pairs[underlying] = (regime_version, chain_version)
        return vectors

    def _seed_state_from_chain(self, chain: dict[str, Any]) -> None:
        """Seed MarketStateStore from a real option-chain snapshot.

        The live pipeline is driven by OPTION_CHAIN_UPDATED_EVENT, which
        previously never updated state_store. As a result the store stayed
        INITIALIZING/WARMING_UP forever and the Layer 5 scanner's warm-up
        guard skipped every published feature vector (events_received=0).
        This feeds real market spot/oi/volume from the chain so the store
        accumulates history and naturally reaches READY.
        """
        try:
            spot = chain.get("spot")
            if spot is None:
                return
            # Aggregate total OI/volume across the chain for a richer signal.
            strikes = chain.get("strikes") or chain.get("chain") or []
            total_oi = 0.0
            total_volume = 0.0
            for row in strikes:
                for side in ("CE", "PE", "ce", "pe"):
                    contract = row.get(side)
                    if isinstance(contract, dict):
                        oi = self._safe_float(contract.get("oi"))
                        volume = self._safe_float(contract.get("volume"))
                        total_oi += oi
                        total_volume += volume
            state_store.update(
                spot=spot,
                max_pain=chain.get("max_pain"),
                high=chain.get("high"),
                low=chain.get("low"),
                volume=total_volume if total_volume > 0 else 0.0,
                oi=total_oi if total_oi > 0 else 0.0,
                timestamp=chain.get("timestamp") or chain.get("generated_at"),
            )
            # Also seed price-history buffer so feature_state reaches READY
            # faster — without this, volume/OI histories grow but price
            # history lags, keeping the store in WARMING_UP longer.
            state_store.record_price(spot)
        except Exception:
            logger.exception("Error seeding state_store from chain")

    def process_event(self, event_type: str, payload: dict[str, Any]) -> list[dict[str, Any]]:
        if event_type == "TICK_UPDATE_EVENT":
            self.process_tick(payload)
            return []
        if event_type == "OPTION_CHAIN_UPDATED_EVENT":
            return self.process_chain(payload)
        if event_type == "REGIME_UPDATED_EVENT":
            self.process_regime(payload)
            return []
        return []

    def build_feature_vectors(self, chain_snapshot: dict[str, Any]) -> list[dict[str, Any]]:
        strikes = chain_snapshot.get("strikes") or chain_snapshot.get("chain") or []
        if not strikes:
            return []

        # ---- Chain-level aggregate ----
        _chain_spot = chain_snapshot.get("spot", 0.0)
        _chain_market_data = {
            "spot": _chain_spot,
            "pcr": chain_snapshot.get("pcr"),
            "max_pain": chain_snapshot.get("max_pain"),
            "vix": chain_snapshot.get("vix"),
            "spread": chain_snapshot.get("spread"),
            "iv_proxy": chain_snapshot.get("iv_proxy"),
        }
        chain_aggregate = ChainAggregator.compute(strikes, _chain_market_data, _chain_spot)
        _agg_inner = chain_aggregate.get("chain_aggregate", {}) if isinstance(chain_aggregate, dict) else {}
        _agg_meta = self._chain_aggregate_metadata(_agg_inner, chain_snapshot)
        chain_aggregate = {
            "chain_aggregate": {
                **_agg_inner,
                "chain_aggregate_version": CHAIN_AGGREGATE_VERSION,
                "chain_aggregate_checksum": self._compute_aggregate_checksum(_agg_inner),
                "chain_aggregate_producer": "FeatureEngineeringService.ChainAggregator",
                "chain_aggregate_timestamp": _agg_meta["timestamp"],
                "chain_aggregate_completeness": _agg_meta["completeness"],
                "chain_aggregate_availability": _agg_meta["availability"],
                "chain_aggregate_confidence": _agg_meta["confidence"],
            }
        }

        market_data = {
            "spot": chain_snapshot.get("spot"),
            "pcr": chain_snapshot.get("pcr"),
            "change_pcr": chain_snapshot.get("change_pcr"),
            "max_pain": chain_snapshot.get("max_pain"),
            "vix": chain_snapshot.get("vix"),
            "spread": chain_snapshot.get("spread"),
            "flow_bias": chain_snapshot.get("flow_bias", "NEUTRAL"),
            "volatility_regime": chain_snapshot.get("volatility_regime", "NORMAL"),
            "magnet_score": chain_snapshot.get("magnet_score", 0.0),
            "drift": chain_snapshot.get("drift", state_store.current_drift),
            "timestamp": chain_snapshot.get("timestamp") or chain_snapshot.get("generated_at"),
        }
        vectors = []
        for row in strikes:
            for option_type in ("CE", "PE"):
                contract = self._get_option_contract(row, option_type)
                vector = self._build_contract_vector(
                    chain_snapshot, row, contract, option_type, market_data, chain_aggregate
                )
                if vector is not None:
                    vectors.append(vector)
        return vectors

    def _get_option_contract(self, strike_row: dict[str, Any], option_type: str) -> dict[str, Any]:
        nested = strike_row.get(option_type) or strike_row.get(option_type.lower())
        if isinstance(nested, dict):
            return nested

        prefix = option_type.lower()
        greeks = strike_row.get(f"{prefix}_greeks") or {}
        contract = {
            "tradingsymbol": strike_row.get(f"{prefix}_symbol") or strike_row.get(f"{prefix}_tradingsymbol"),
            "token": strike_row.get(f"{prefix}_token"),
            "expiry": strike_row.get("expiry"),
            "strike": strike_row.get("strike"),
            "ltp": strike_row.get(f"{prefix}_ltp"),
            "oi": strike_row.get(f"{prefix}_oi"),
            "volume": strike_row.get(f"{prefix}_volume"),
            "delta_oi": strike_row.get(f"{prefix}_change_oi") or strike_row.get(f"{prefix}_delta_oi"),
            "iv": strike_row.get(f"{prefix}_iv"),
        }
        if isinstance(greeks, dict):
            contract.update({key: value for key, value in greeks.items() if key not in contract or contract[key] is None})
        return contract

    def _build_contract_vector(
        self,
        chain_snapshot: dict[str, Any],
        strike_row: dict[str, Any],
        contract: dict[str, Any],
        option_type: str,
        market_data: dict[str, Any],
        chain_aggregate: dict[str, Any] | None = None,
    ) -> dict[str, Any] | None:
        underlying = chain_snapshot.get("symbol", contract.get("symbol", "UNKNOWN"))
        strike = self._safe_float(strike_row.get("strike") or contract.get("strike"))
        spot = self._safe_float(chain_snapshot.get("spot"))
        ltp = self._safe_float(contract.get("ltp"))
        previous_ltp = self._safe_float(contract.get("previous_ltp"))
        price_change = self._safe_float(contract.get("price_change"), ltp - previous_ltp if previous_ltp else 0.0)
        price_change_pct = self._pct(price_change, previous_ltp)
        volume = self._safe_float(contract.get("volume"))
        previous_volume = self._safe_float(contract.get("previous_volume"))
        volume_change = self._safe_float(contract.get("volume_change"), volume - previous_volume if previous_volume else 0.0)
        oi = self._safe_float(contract.get("oi"))
        previous_oi = self._safe_float(contract.get("previous_oi"))
        delta_oi = self._safe_float(contract.get("delta_oi"), oi - previous_oi if previous_oi else 0.0)
        oi_change_pct = self._pct(delta_oi, previous_oi)
        iv = self._safe_float(contract.get("iv") or contract.get("implied_volatility") or contract.get("iv_proxy"))
        spread_pct = self._safe_float(contract.get("spread_pct") or strike_row.get(f"{option_type.lower()}_spread_pct"))
        depth = contract.get("depth") or {}
        liquidity_score = self._liquidity_score(spread_pct, volume, depth)

        market_regime = chain_snapshot.get("market_regime") or self.latest_regime or {}
        if isinstance(market_regime, dict) and market_regime.get("regime"):
            regime_label = market_regime.get("regime", "UNKNOWN")
        else:
            regime_label = market_regime.get("trend", market_regime.get("regime", "UNKNOWN")) if isinstance(market_regime, dict) else "UNKNOWN"
        if isinstance(market_regime, dict) and market_regime.get("volatility_regime"):
            volatility_regime = market_regime.get("volatility_regime")
        else:
            volatility_regime = market_regime.get("volatility", chain_snapshot.get("expiry_state", "NORMAL")) if isinstance(market_regime, dict) else chain_snapshot.get("expiry_state", "NORMAL")

        option_symbol = contract.get("tradingsymbol") or f"{underlying}{option_type}{int(strike)}"

        feature_state = state_store.get_feature_state()
        history_status = state_store.get_history_status()
        feature_available = (feature_state == FeatureState.READY)

        # ---- Defensively normalise flow_bias ----
        raw_flow_bias = market_data.get("flow_bias", "NEUTRAL")
        if isinstance(raw_flow_bias, int):
            if raw_flow_bias == 1:
                market_data["flow_bias"] = "BULLISH"
            elif raw_flow_bias == -1:
                market_data["flow_bias"] = "BEARISH"
            else:
                market_data["flow_bias"] = "NEUTRAL"
        elif isinstance(raw_flow_bias, str):
            flow_bias_upper = raw_flow_bias.upper()
            if flow_bias_upper in ("BULLISH", "BEARISH", "NEUTRAL"):
                market_data["flow_bias"] = flow_bias_upper
            else:
                market_data["flow_bias"] = "NEUTRAL"
        else:
            market_data["flow_bias"] = "NEUTRAL"

        # ---- 1. Build feature vector (no metadata fields) ----
        feature_vector = self.feature_engine.build_feature_vector(
            option_symbol,
            [strike_row],
            {
                **market_data,
                "strike": strike,
                "ltp": ltp,
                "previous_ltp": previous_ltp,
                "price_change": price_change,
                "price_change_pct": price_change_pct,
                "volume": volume,
                "previous_volume": previous_volume,
                "volume_change": volume_change,
                "oi": oi,
                "previous_oi": previous_oi,
                "delta_oi": delta_oi,
                "oi_change_pct": oi_change_pct,
                "iv": iv,
                "iv_proxy": iv or market_data.get("vix"),
                "spread": spread_pct,
                "liquidity_score": liquidity_score,
                "depth": depth,
                "timestamp": contract.get("timestamp") or market_data.get("timestamp"),
            },
            {"market_regime": regime_label, "volatility_regime": volatility_regime},
            chain_aggregate=chain_aggregate,
        )

        # ---- 2. Contract validation ----
        contract_validation = contract_registry.validate_vector(feature_vector)
        if not contract_validation["valid"]:
            logger.error(
                "Contract validation failed for %s: missing=%s, unexpected=%s, type_errors=%s, range_errors=%s",
                option_symbol,
                contract_validation["missing"],
                contract_validation.get("unexpected", []),
                contract_validation["type_errors"],
                contract_validation["range_errors"],
            )
            return None

        # ---- 3. Metadata ----
        feature_metadata = self.feature_engine.build_feature_metadata(feature_vector)
        feature_metadata["feature_state"] = feature_state.value
        feature_metadata["history_status"] = history_status
        feature_metadata["feature_available"] = feature_available

        # ---- 4. Normalize, validate quality, detect drift ----
        if feature_available:
            normalized = self._normalize_features(feature_vector)
            quality = self._validate_feature_vector(feature_vector, contract)
            derived_scores = feature_vector.get("derived_scores", {})
            if derived_scores:
                derived_validation = contract_registry.validate_derived_scores(derived_scores)
                if not derived_validation["valid"]:
                    logger.error(
                        "Derived score validation failed for %s: missing=%s, range_errors=%s",
                        option_symbol,
                        derived_validation["missing"],
                        derived_validation["range_errors"],
                    )
                    return None
                quality["derived_scores_validation"] = {
                    "valid": True,
                    "missing": [],
                    "range_errors": [],
                }
            drift = self._detect_drift(option_symbol, normalized)
        else:
            normalized = {
                "PRICE_ACCELERATION": None,
                "VOLUME_ACCELERATION": None,
                "OI_ACCELERATION": None,
                "PCR": None,
                "GAMMA_PROXY": None,
                "MAX_PAIN_DISTANCE": None,
                "SPREAD_PCT": None,
                "LIQUIDITY_SCORE": None,
                "CONFIDENCE": None,
            }
            quality = {
                "valid": True,
                "status": "WARMING_UP",
                "issues": [],
                "completeness_score": feature_vector.get("completeness_score", 0.0),
            }
            drift = {
                "status": "WARMING_UP",
                "drift_score": 0.0,
                "drifted_features": [],
            }

        # ---- 5. Contribution breakdown ----
        if feature_available:
            contribution_breakdown = self.feature_engine.get_contribution_breakdown(
                feature_vector,
                {**market_data, "strike": strike, "option_type": option_type},
                self.feature_importance
            )
            detailed_explanation = self.feature_engine.get_explanation_with_breakdown(
                feature_vector,
                {**market_data, "strike": strike, "option_type": option_type},
                self.feature_importance
            )
        else:
            contribution_breakdown = {}
            detailed_explanation = {"status": "WARMING_UP"}

        # ---- 6. Registry and contract metadata ----
        registry_metadata = {}
        try:
            registry_metadata = underlying_registry.get_metadata(underlying)
        except Exception:
            logger.exception("P3-1: exception suppressed in _build_contract_vector")

        contract_metadata = {
            "expiry": contract.get("expiry"),
            "token": contract.get("token"),
            "exchange": contract.get("exchange"),
            "tradingsymbol": contract.get("tradingsymbol"),
        }

        # ---- 7. Build final event ----
        return {
            "event_type": EVENT_TYPE_FEATURE_VECTOR_UPDATED,
            "event_version": "1.0",
            "layer": 4,
            "contract_version": SCHEMA_VERSION,
            "contract_checksum": CONTRACT_CHECKSUM,
            "authoritative_layer": AUTHORITATIVE_LAYER,
            "timestamp": contract.get("timestamp") or datetime.utcnow().isoformat(),
            "symbol": option_symbol,
            "underlying": underlying,
            "option_type": option_type,
            "strike": strike,
            "spot": spot,
            "market_data": {
                "volume": volume,
                "oi": oi,
                "iv": iv,
                "ltp": ltp,
            },
            "features": feature_vector,
            "derived_scores": feature_vector.get("derived_scores", {}),
            "chain_aggregate": (chain_aggregate or {}).get("chain_aggregate", chain_aggregate) if isinstance(chain_aggregate, dict) else {},
            "normalized_features": normalized,
            "feature_metadata": feature_metadata,
            "feature_quality": quality,
            "feature_drift": drift,
            "feature_importance": self._feature_importance_snapshot(),
            "contribution_breakdown": contribution_breakdown,
            "detailed_explanation": detailed_explanation,
            "metadata": contract_metadata,
            "underlying_metadata": registry_metadata,
        }

    def _init_storage(self) -> None:
        with connect(self.db_path) as conn:
            column_sql = ",\n                    ".join(f"{name} {definition}" for name, definition in AI_FEATURE_HISTORY_COLUMNS.items())
            conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS AI_FEATURE_HISTORY (
                    {column_sql}
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_feature_history_symbol_ts ON AI_FEATURE_HISTORY (symbol, timestamp)")
            self._ensure_feature_history_columns(conn)
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS AI_FEATURE_SNAPSHOTS (
                    symbol TEXT PRIMARY KEY,
                    latest_json TEXT,
                    updated_at TEXT
                )
                """
            )
            conn.commit()

    def _ensure_feature_history_columns(self, conn: sqlite3.Connection) -> None:
        existing = {
            row["name"]
            for row in conn.execute("PRAGMA table_info(AI_FEATURE_HISTORY)").fetchall()
        }
        added: list[str] = []
        for column, column_type in AI_FEATURE_HISTORY_COLUMNS.items():
            if column == "id":
                continue
            if column not in existing:
                conn.execute(f"ALTER TABLE AI_FEATURE_HISTORY ADD COLUMN {column} {column_type}")
                added.append(column)
        if added:
            self._migration_performed = True
            self._migration_added_columns.extend(added)
            logger.info("AI_FEATURE_HISTORY schema migration added columns: %s", ", ".join(added))

    def get_database_diagnostics(self) -> dict[str, Any]:
        with connect(self.db_path) as conn:
            rows = conn.execute("PRAGMA table_info(AI_FEATURE_HISTORY)").fetchall()
        existing_columns = [row["name"] for row in rows]
        existing = set(existing_columns)
        missing = [column for column in AI_FEATURE_HISTORY_COLUMNS if column not in existing]
        columns = [
            {
                "name": row["name"],
                "type": row["type"],
                "required": row["name"] in AI_FEATURE_HISTORY_COLUMNS,
            }
            for row in rows
        ]
        return {
            "AI_FEATURE_HISTORY": {
                "schema_version": AI_FEATURE_HISTORY_SCHEMA_VERSION,
                "columns": columns,
                "required_columns": list(AI_FEATURE_HISTORY_COLUMNS.keys()),
                "insert_columns": list(AI_FEATURE_HISTORY_INSERT_COLUMNS),
                "missing": missing,
                "migration_performed": self._migration_performed,
                "migration_added_columns": list(dict.fromkeys(self._migration_added_columns)),
            }
        }

    def _store_feature_vector(self, vector: dict[str, Any]) -> None:
        with self._lock:
            with connect(self.db_path) as conn:
                existing = conn.execute(
                    "SELECT 1 FROM AI_FEATURE_HISTORY WHERE symbol=? AND option_type=? AND strike=? AND timestamp=? LIMIT 1",
                    (vector["symbol"], vector["option_type"], vector["strike"], vector["timestamp"]),
                ).fetchone()
                if existing:
                    return
                conn.execute(
                    f"""
                    INSERT INTO AI_FEATURE_HISTORY (
                        {", ".join(AI_FEATURE_HISTORY_INSERT_COLUMNS)}
                    ) VALUES ({", ".join("?" for _ in AI_FEATURE_HISTORY_INSERT_COLUMNS)})
                    """,
                    (
                        vector["timestamp"],
                        vector["symbol"],
                        vector["underlying"],
                        vector["option_type"],
                        vector["strike"],
                        vector["spot"],
                        vector.get("expiry"),
                        vector["features"].get("regime"),
                        json.dumps(vector["features"], default=str, separators=(",", ":")),
                        json.dumps(vector["normalized_features"], default=str, separators=(",", ":")),
                        json.dumps(vector["feature_quality"], default=str, separators=(",", ":")),
                        json.dumps(vector["feature_drift"], default=str, separators=(",", ":")),
                        json.dumps(vector.get("contribution_breakdown", {}), default=str, separators=(",", ":")),
                        json.dumps(vector.get("detailed_explanation", {}), default=str, separators=(",", ":")),
                    ),
                )
                conn.execute(
                    "INSERT OR REPLACE INTO AI_FEATURE_SNAPSHOTS (symbol, latest_json, updated_at) VALUES (?, ?, ?)",
                    (vector["symbol"], json.dumps(vector, default=str, separators=(",", ":")), vector["timestamp"]),
                )
                self._insert_counter += 1
                if self._insert_counter >= 500:
                    conn.execute("DELETE FROM AI_FEATURE_HISTORY WHERE id NOT IN (SELECT id FROM AI_FEATURE_HISTORY ORDER BY id DESC LIMIT 2000)")
                    self._insert_counter = 0
                conn.commit()

    def _load_feature_importance(self) -> dict[str, float]:
        defaults = {"pcr": 0.21, "flow": 0.17, "gamma": 0.25, "momentum": 0.14, "max_pain": 0.23}
        try:
            with connect(self.db_path) as conn:
                rows = conn.execute("SELECT feature_name, weight FROM AI_MODEL_WEIGHTS").fetchall()
                if rows:
                    defaults.update({row["feature_name"]: float(row["weight"]) for row in rows})
        except Exception:
            logger.exception("P3-1: exception suppressed in _load_feature_importance")
        return defaults

    def _feature_importance_snapshot(self) -> dict[str, Any]:
        return {
            "weights": dict(self.feature_importance),
            "top_feature": (
                max(self.feature_importance, key=self.feature_importance.get)
                if self.feature_importance
                else None
            ),
            "feature_state": state_store.get_feature_state().value,
            "history": state_store.get_history_status(),
        }

    def _detect_drift(self, symbol: str, normalized: dict[str, float]) -> dict[str, Any]:
        previous = self.previous_feature_scores.get(symbol)
        if previous is None:
            self.previous_feature_scores[symbol] = normalized
            return {"status": "NO_BASELINE", "drift_score": 0.0, "drifted_features": []}

        drifted = []
        deltas = []
        for key, current in normalized.items():
            prior = previous.get(key)
            if prior is None:
                continue
            delta = abs(current - prior)
            deltas.append(delta)
            if delta > 0.35:
                drifted.append(key)
        drift_score = round(sum(deltas) / len(deltas), 4) if deltas else 0.0

        self.previous_feature_scores[symbol] = normalized

        return {"status": "FEATURE_DRIFT" if drifted else "STABLE", "drift_score": drift_score, "drifted_features": drifted}

    def _validate_feature_vector(self, features: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
        issues = []
        if self._safe_float(features.get("ltp")) <= 0:
            if self._safe_float(features.get("spot")) > 0:
                pass
            else:
                issues.append("ltp_invalid")
        vector_ts = features.get("timestamp")
        contract_ts = contract.get("timestamp")
        if vector_ts is None and contract_ts is None:
            issues.append("timestamp_missing")
        if features.get("spread_pct") is None or self._safe_float(features.get("spread_pct")) < 0:
            issues.append("spread_invalid")
        if math.isnan(self._safe_float(features.get("pcr"), 1.0)):
            issues.append("pcr_invalid")
        if self._safe_float(features.get("completeness_score")) < 70:
            issues.append("feature_completeness_low")
        return {"valid": not issues, "status": "HEALTHY" if not issues else "FEATURE_VECTOR_INVALID", "issues": issues, "completeness_score": features.get("completeness_score", 0.0)}

    def _normalize_features(self, features: dict[str, Any]) -> dict[str, float]:
        availability = features.get("_availability", {})
        normalized = {}

        if availability.get("momentum", False):
            pa = features.get("price_acceleration")
            va = features.get("volume_acceleration")
            oa = features.get("oi_acceleration")
            normalized["PRICE_ACCELERATION"] = self._bounded_abs(pa, NORMALIZATION_RULES["PRICE_ACCELERATION"]) if pa is not None else None
            normalized["VOLUME_ACCELERATION"] = self._bounded_abs(va, NORMALIZATION_RULES["VOLUME_ACCELERATION"]) if va is not None else None
            normalized["OI_ACCELERATION"] = self._bounded_abs(oa, NORMALIZATION_RULES["OI_ACCELERATION"]) if oa is not None else None
        else:
            normalized["PRICE_ACCELERATION"] = None
            normalized["VOLUME_ACCELERATION"] = None
            normalized["OI_ACCELERATION"] = None

        if availability.get("pcr", False):
            normalized["PCR"] = min(1.0, max(0.0, self._safe_float(features.get("pcr"), 1.0) / NORMALIZATION_RULES["PCR"]))
        else:
            normalized["PCR"] = None

        if availability.get("greeks", False):
            normalized["GAMMA_PROXY"] = min(1.0, self._safe_float(features.get("gamma_proxy")) / NORMALIZATION_RULES["GAMMA_PROXY"])
        else:
            normalized["GAMMA_PROXY"] = None

        if availability.get("market_structure", False):
            max_pain_pct = features.get("max_pain_distance_pct")
            if max_pain_pct is not None:
                normalized["MAX_PAIN_DISTANCE"] = min(1.0, abs(self._safe_float(max_pain_pct)) / NORMALIZATION_RULES["MAX_PAIN_DISTANCE"])
            else:
                normalized["MAX_PAIN_DISTANCE"] = None
        else:
            normalized["MAX_PAIN_DISTANCE"] = None

        if availability.get("flow", False):
            normalized["SPREAD_PCT"] = min(1.0, self._safe_float(features.get("spread_pct")) / NORMALIZATION_RULES["SPREAD_PCT"])
            normalized["LIQUIDITY_SCORE"] = min(1.0, self._safe_float(features.get("liquidity_score")) / NORMALIZATION_RULES["LIQUIDITY_SCORE"])
        else:
            normalized["SPREAD_PCT"] = None
            normalized["LIQUIDITY_SCORE"] = None

        normalized["CONFIDENCE"] = min(1.0, self._safe_float(features.get("completeness_score")) / NORMALIZATION_RULES["CONFIDENCE"])

        return normalized

    def _liquidity_score(self, spread_pct: float, volume: float, depth: dict[str, Any]) -> float:
        spread_score = max(0.0, 100.0 - (spread_pct * 10.0))
        volume_score = min(100.0, math.log10(max(volume, 1.0)) * 20.0)
        bid_qty = self._depth_value(depth, "bid", "quantity")
        ask_qty = self._depth_value(depth, "ask", "quantity")
        depth_score = min(100.0, math.log10(max(bid_qty + ask_qty, 1.0)) * 20.0)
        return round((spread_score * 0.45) + (volume_score * 0.30) + (depth_score * 0.25), 2)

    def _depth_value(self, depth: dict[str, Any], side: str, key: str) -> float:
        return self._safe_float((depth.get(side) or {}).get(key))

    def _pct(self, numerator: Any, denominator: Any) -> float:
        denominator = self._safe_float(denominator)
        if denominator == 0:
            return 0.0
        return round((self._safe_float(numerator) / denominator) * 100.0, 4)

    def _bounded_abs(self, value: Any, denominator: float) -> float:
        return round(min(1.0, abs(self._safe_float(value)) / max(denominator, 1e-9)), 4)

    def _safe_float(self, value: Any, default: float = 0.0) -> float:
        try:
            if value is None:
                return default
            return float(value)
        except (TypeError, ValueError):
            return default

    def _chain_aggregate_metadata(
            self,
            aggregate: dict[str, Any],
            chain_snapshot: dict[str, Any],
        ) -> dict[str, Any]:
            strikes = chain_snapshot.get("strikes") or chain_snapshot.get("chain") or []
            total_contracts = len(strikes) * 2 if strikes else 0
            populated = 0
            for row in strikes:
                for side in ("CE", "PE", "ce", "pe"):
                    contract = row.get(side)
                    if isinstance(contract, dict) and (contract.get("oi") or contract.get("iv")):
                        populated += 1
            completeness = round((populated / total_contracts) * 100.0, 2) if total_contracts else 0.0

            availability = {
                "oi": aggregate.get("total_oi") not in (None, 0),
                "greeks": aggregate.get("delta") not in (None, 0),
                "iv": aggregate.get("iv_proxy") not in (None, 0),
                "spread": aggregate.get("spread_pct") is not None,
                "max_pain": aggregate.get("magnet_strength") is not None,
                "flow": aggregate.get("oi_buildup") not in (None, 0),
            }

            avail_hits = sum(1 for v in availability.values() if v)
            coverage = avail_hits / len(availability) if availability else 0.0
            confidence = round(min(1.0, (0.6 * coverage) + (0.4 * (completeness / 100.0))), 4)

            return {
                "timestamp": chain_snapshot.get("timestamp")
                or chain_snapshot.get("generated_at")
                or datetime.utcnow().isoformat(),
                "completeness": completeness,
                "availability": availability,
                "confidence": confidence,
            }

    @staticmethod
    def _compute_aggregate_checksum(aggregate: dict[str, Any]) -> str:
        import hashlib
        safe = {k: v for k, v in aggregate.items() if not isinstance(v, (dict, list))}
        json_str = json.dumps(safe, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(json_str.encode("utf-8")).hexdigest()[:16]

    def _version_from_chain(self, chain: dict[str, Any]) -> str:
        snapshot = {
            "symbol": chain.get("symbol") or chain.get("underlying"),
            "spot": chain.get("spot"),
            "max_pain": chain.get("max_pain"),
            "pcr": chain.get("pcr"),
            "strikes": [],
        }
        for strike_row in chain.get("strikes") or chain.get("chain") or []:
            snapshot["strikes"].append(
                {
                    "strike": strike_row.get("strike"),
                    "ce": strike_row.get("CE") or strike_row.get("ce"),
                    "pe": strike_row.get("PE") or strike_row.get("pe"),
                }
            )
        return json.dumps(snapshot, sort_keys=True, default=str)

    def _iter_chains(self, payload: dict[str, Any]):
        if isinstance(payload, dict) and (payload.get("strikes") or payload.get("chain")):
            yield payload
            return
        for key in ("nifty", "banknifty"):
            chain = payload.get(key)
            if isinstance(chain, dict):
                yield chain