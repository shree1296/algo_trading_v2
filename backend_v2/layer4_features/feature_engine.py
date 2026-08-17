import logging
from datetime import datetime
from statistics import mean
from typing import Any

from .market_state_store import state_store
from .chain_aggregate import ChainAggregator
from backend_v2.layer12_patterns.feature_pattern_adapter import FeaturePatternAdapter

logger = logging.getLogger(__name__)


class FeatureEngine:
    """
    Layer 4 feature engineering engine with production-grade indicators.

    Configuration is centralised in class-level dictionaries for easy tuning
    and future migration to a WeightRegistry / PatternLibrary.
    """

    # ---- Dynamic thresholds ----
    ATM_BAND_PCT = 0.02          # strikes within ±2% of spot == ATM band

    # ---- Scoring weights (eventually from WeightRegistry) ----
    SCORING_WEIGHTS = {
        "sentiment": 0.30,
        "momentum": 0.15,
        "liquidity": 0.15,
        "max_pain": 0.15,
        "oi": 0.10,
        "gamma": 0.10,
        "iv": 0.05,
    }

    # ---- Contribution weights (used in get_contribution_breakdown) ----
    CONTRIBUTION_WEIGHTS = {
        "pcr": 0.21,
        "flow": 0.17,
        "gamma": 0.25,
        "momentum": 0.14,
        "max_pain": 0.23,
    }

    # ---- Normalisation defaults (used by downstream) ----
    NORMALIZATION_DEFAULTS = {
        "price_acceleration": {"range": [None, None], "units": "index_pts", "norm": "abs/100 capped 0-1"},
        "oi_acceleration": {"range": [None, None], "units": "contracts", "norm": "abs/20 capped 0-1"},
        "volume_acceleration": {"range": [None, None], "units": "contracts", "norm": "abs/5 capped 0-1"},
        "pcr": {"range": [0.0, 5.0], "units": "ratio", "norm": "min(1, pcr/2.5)"},
        "gamma_exposure_pct": {"range": [0.0, 1.0], "units": "ratio", "norm": "0-1"},
        "gamma_k": {"range": [None, None], "units": "currency", "norm": "raw"},
        "max_pain_distance_pct": {"range": [0.0, 1.0], "units": "ratio", "norm": "0-1"},
        "spread_pct": {"range": [0.0, None], "units": "pct", "norm": "min(1, spread/10)"},
        "atm_concentration": {"range": [0.0, 1.0], "units": "ratio", "norm": "min(1, raw/0.5)"},
        "magnet_strength": {"range": [0.0, 1.0], "units": "ratio", "norm": "0-1"},
        "max_pain_drift_pct": {"range": [None, None], "units": "ratio", "norm": "raw"},
        "iv_rank": {"range": [0.0, 1.0], "units": "ratio", "norm": "0-1"},
        "sentiment_score": {"range": [0.0, 1.0], "units": "score", "norm": "0-1"},
        "feature_strength": {"range": [0.0, 1.0], "units": "score", "norm": "0-1"},
        "regime_adjusted_score": {"range": [0.0, 1.0], "units": "score", "norm": "0-1"},
        "completeness_score": {"range": [0.0, 100.0], "units": "pct", "norm": "0-100"},
        "utilization_score": {"range": [0.0, 100.0], "units": "pct", "norm": "0-100"},
    }

    @staticmethod
    def build_feature_vector(
        symbol: str,
        chain: list[dict[str, Any]],
        market_data: dict[str, Any] | None,
        regime_data: dict[str, Any] | None,
        chain_aggregate: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)
        chain = chain or []

        spot = market_data.get("spot") or state_store.get_prev_spot() or FeatureEngine._derive_spot_from_chain(chain)
        if spot is None or float(spot) <= 0:
            raise ValueError(f"FeatureEngine: Critical data 'spot' is missing or invalid for {symbol}")

        spot_value = float(spot)
        max_pain = market_data.get("max_pain") or state_store.get_prev_max_pain() or spot_value

        # ---- Chain-level aggregate ----
        if chain_aggregate is None:
            chain_aggregate = ChainAggregator.compute(chain, market_data, spot_value).get("chain_aggregate")
        else:
            chain_aggregate = chain_aggregate.get("chain_aggregate") if isinstance(chain_aggregate, dict) and "chain_aggregate" in chain_aggregate else chain_aggregate
        chain_aggregate = FeatureEngine._safe_dict(chain_aggregate)
        feature_state, history_depth, history_ready, warmup_progress = FeatureEngine._determine_feature_state()

        # ---- Core features ----
        momentum = FeatureEngine._compute_momentum_features(spot_value)
        technicals = FeatureEngine._compute_technicals(spot_value)
        market = FeatureEngine._compute_market_features(market_data, regime_data)
        pcr_features = FeatureEngine._compute_pcr_features(market_data)

        if chain_aggregate:
            oi_features = FeatureEngine._subdict(chain_aggregate, (
                "total_oi", "delta_oi", "oi_change_pct", "long_oi_pct",
                "short_oi_pct", "oi_imbalance", "oi_strength",
            ))
            atm = FeatureEngine._subdict(chain_aggregate, (
                "atm_concentration", "atm_concentration_raw",
                "atm_concentration_normalized", "atm_concentration_available",
            ))
            greek_features = FeatureEngine._subdict(chain_aggregate, (
                "delta", "gamma", "theta", "vega", "gamma_k",
                "gamma_proxy", "gamma_exposure_pct", "delta_bias", "gamma_bias",
            ))
            volatility_features = FeatureEngine._subdict(chain_aggregate, (
                "iv_proxy", "iv_rank", "volatility_pct", "iv_state",
                "avg_ce_iv", "avg_pe_iv", "avg_atm_iv", "avg_otm_iv",
            ))
            flow = FeatureEngine._subdict(chain_aggregate, (
                "oi_buildup", "long_buildup", "short_buildup",
                "long_unwinding", "short_covering", "flow_oi_total",
                "oi_buildup_entry", "long_buildup_entry", "short_buildup_entry",
                "long_unwinding_entry", "short_covering_entry",
            ))
            spread_pct = chain_aggregate.get("spread_pct", 0.0)
            volatility_features["spread_pct"] = spread_pct
            volatility_features["volume_shock"] = 1.0 if market_data.get("volatility_regime") == "HIGH" else 0.0
            state_features = FeatureEngine._compute_state_features(
                spot_value, max_pain, market_data, atm.get("atm_concentration_raw", 0.0)
            )
        else:
            flow = FeatureEngine._compute_flow_features(chain, spot_value)
            oi_features = FeatureEngine._compute_oi_features(chain, market_data)
            atm = FeatureEngine._compute_atm_concentration(chain, spot_value)
            greek_features = FeatureEngine._compute_greek_features(chain, spot_value)
            volatility_features = FeatureEngine._compute_volatility_features(market_data, technicals, chain)
            state_features = FeatureEngine._compute_state_features(
                spot_value, max_pain, market_data, atm.get("atm_concentration_raw", 0.0)
            )

        vector = {
            **flow,
            **momentum,
            **technicals,
            **market,
            **oi_features,
            **atm,
            **pcr_features,
            **greek_features,
            **volatility_features,
            **state_features,
        }

        # ---- Normalization metadata ----
        vector["_normalization"] = FeatureEngine._normalization_metadata()

        # LTP
        try:
            vector["ltp"] = float(market_data.get("ltp") or 0.0)
        except (TypeError, ValueError):
            vector["ltp"] = 0.0

        # ---- Availability map ----
        close_len = len(state_store.close_history)
        high_len = len(state_store.high_history)
        low_len = len(state_store.low_history)
        volume_len = len(state_store.volume_history)
        oi_len = len(state_store.oi_history)

        vector["_availability"] = {
            "flow": len(chain) > 0,
            "momentum": close_len >= 5,
            "ema9": close_len >= 9,
            "ema21": close_len >= 21,
            "ema50": close_len >= 50,
            "rsi14": close_len >= 15,
            "atr14": close_len >= 15,
            "bollinger": close_len >= 20,
            "macd": close_len >= 26,
            "vwap": close_len >= 2,
            "market": bool(market_data.get("pcr") is not None or market_data.get("flow_bias")),
            "oi": oi_len >= 5,
            "pcr": market_data.get("pcr") is not None,
            "feature_available": feature_state == "READY",
            "greeks": any(FeatureEngine._get_contract(r, s).get("delta") is not None for r in chain for s in ("ce", "pe")),
            "iv": (market_data.get("iv_proxy") or market_data.get("vix")) is not None,
            "state": True,
            "ltp": market_data.get("ltp") is not None,
            "market_structure": True,
        }

        # ---- Derived scores ----
        vector["max_pain_distance_pct"] = FeatureEngine._compute_max_pain_distance_pct(spot_value, max_pain)
        vector["sentiment_score"] = FeatureEngine._compute_sentiment_score(vector, market_data, regime_data)
        vector["feature_strength"] = FeatureEngine._compute_feature_strength(vector, market_data, regime_data)
        vector["regime_adjusted_score"] = FeatureEngine._compute_regime_adjusted_score(
            vector["feature_strength"], vector["sentiment_score"], regime_data
        )

        vector["derived_scores"] = FeatureEngine.compute_derived_scores(vector, market_data, regime_data)


        vector["contribution_breakdown"] = FeatureEngine.get_contribution_breakdown(vector, market_data)
        vector["feature_explanation"] = FeatureEngine._build_feature_explanation(vector, market_data, regime_data)
        vector["feature_explanation"] = FeatureEngine.get_explanation_with_breakdown(vector, market_data)

        # ---- Completeness & Utilization ----
        completeness, available_count, total_availability = FeatureEngine.calculate_completeness(vector)
        vector["completeness_score"] = completeness
        utilization = FeatureEngine.calculate_utilization(vector, available_count, total_availability)
        vector["utilization_score"] = utilization

        # ---- Metadata ----
        vector["feature_version"] = "2.0"
        vector["engine"] = "FeatureEngine"
        vector["generated_at"] = datetime.utcnow().isoformat()
        vector["symbol"] = symbol
        vector["feature_state"] = feature_state
        vector["history_depth"] = history_depth
        vector["history_ready"] = history_ready
        vector["warmup_progress"] = warmup_progress
        vector["feature_available"] = (feature_state == "READY")

        return vector

    # ------------------------------------------------------------------
    # Normalization metadata
    # ------------------------------------------------------------------
    @staticmethod
    def _normalization_metadata() -> dict[str, dict[str, Any]]:
        return dict(FeatureEngine.NORMALIZATION_DEFAULTS)

    @staticmethod
    def _feature_availability_meta(vector: dict[str, Any]) -> dict[str, str]:
        state = str(vector.get("feature_state", "INITIALIZING"))
        avail = vector.get("_availability") or {}
        out: dict[str, str] = {}
        for key, ok in avail.items():
            if ok:
                out[key] = "AVAILABLE" if state == "READY" else state
            else:
                out[key] = "UNAVAILABLE"
        return out

    # ------------------------------------------------------------------
    # Feature metadata contract
    # ------------------------------------------------------------------
    @staticmethod
    def build_feature_metadata(vector: dict[str, Any]) -> dict[str, Any]:
        availability = vector.get("_availability") or {}
        return {
            "feature_state": vector.get("feature_state", "INITIALIZING"),
            "history_status": vector.get("history_status"),
            "history_depth": vector.get("history_depth"),
            "history_ready": vector.get("history_ready"),
            "warmup_progress": vector.get("warmup_progress"),
            "feature_available": vector.get("feature_available", False),
            "completeness_score": vector.get("completeness_score", 0.0),
            "utilization_score": vector.get("utilization_score", 0.0),
            "availability": dict(availability),
            "feature_availability": FeatureEngine._feature_availability_meta(vector),
            "normalization": FeatureEngine._normalization_metadata(),
        }

    # ------------------------------------------------------------------
    # Warm‑up state
    # ------------------------------------------------------------------
    @staticmethod
    def _determine_feature_state() -> tuple[str, dict[str, int], bool, float]:
        close_len = len(state_store.close_history)
        high_len = len(state_store.high_history)
        low_len = len(state_store.low_history)
        volume_len = len(state_store.volume_history)
        oi_len = len(state_store.oi_history)

        history_depth = {
            "close": close_len,
            "high": high_len,
            "low": low_len,
            "volume": volume_len,
            "oi": oi_len,
        }

        min_len = min(close_len, high_len, low_len, volume_len, oi_len)
        if min_len < 5:
            state = "INITIALIZING"
        elif min_len < 50:
            state = "WARMING_UP"
        else:
            state = "READY"

        ready = state == "READY"
        progress = min(100.0, (min_len / 50.0) * 100.0) if min_len < 50 else 100.0

        return state, history_depth, ready, round(progress, 2)

    @staticmethod
    def _safe_dict(value: dict[str, Any] | None) -> dict[str, Any]:
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _subdict(source: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
        return {k: source.get(k) for k in keys}

    @staticmethod
    def _derive_spot_from_chain(chain: list[dict[str, Any]]) -> float | None:
        strikes = []
        for row in chain or []:
            try:
                strike = float(row.get("strike", 0) or 0)
            except (TypeError, ValueError):
                strike = 0.0
            if strike > 0:
                strikes.append(strike)
        if not strikes:
            return None
        return strikes[len(strikes) // 2]

    # ------------------------------------------------------------------
    # Flow features (with fallback to delta_oi)
    # ------------------------------------------------------------------
    @staticmethod
    def _classify_magnitude(value: float) -> str:
        if value >= 0.75:
            return "EXTREME"
        if value >= 0.50:
            return "STRONG"
        if value >= 0.25:
            return "MODERATE"
        return "WEAK"

    @staticmethod
    def _flow_entry(raw: float, total: float) -> dict[str, Any]:
        if raw <= 0:
            return {
                "raw": 0.0,
                "normalized": 0.0,
                "confidence": 0.0,
                "classification": "NONE",
                "magnitude": 0.0,
            }
        normalized = round(min(1.0, raw / max(total, 1e-9)), 4)
        return {
            "raw": round(raw, 4),
            "normalized": normalized,
            "confidence": round(normalized, 4),
            "classification": FeatureEngine._classify_magnitude(normalized),
            "magnitude": round(raw, 4),
        }

    @staticmethod
    def _compute_flow_features(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        prev_spot = state_store.get_prev_spot() or spot
        price_change = spot - prev_spot
        price_up = price_change > 0

        long_bu_mag = 0.0
        short_bu_mag = 0.0
        long_unw_mag = 0.0
        short_cov_mag = 0.0
        total_abs = 0.0

        atm_band = max(1.0, spot * FeatureEngine.ATM_BAND_PCT)

        for strike_data in chain:
            try:
                strike = float(strike_data.get("strike", 0) or 0)
            except (TypeError, ValueError):
                strike = 0.0
            if abs(strike - spot) > atm_band:
                continue

            coi = (
                FeatureEngine._safe_float(strike_data.get("ce_change_oi"))
                + FeatureEngine._safe_float(strike_data.get("pe_change_oi"))
            )
            if coi == 0:
                coi = (
                    FeatureEngine._safe_float(strike_data.get("ce_delta_oi"))
                    + FeatureEngine._safe_float(strike_data.get("pe_delta_oi"))
                )
            mag = abs(coi)
            if mag <= 0:
                continue
            total_abs += mag
            if coi > 0:
                if price_up:
                    long_bu_mag += mag
                else:
                    short_bu_mag += mag
            else:
                if price_up:
                    short_cov_mag += mag
                else:
                    long_unw_mag += mag

        oi_buildup = long_bu_mag + short_bu_mag
        return {
            "oi_buildup": round(oi_buildup, 4),
            "oi_buildup_entry": FeatureEngine._flow_entry(oi_buildup, total_abs),
            "long_buildup": round(long_bu_mag, 4),
            "long_buildup_entry": FeatureEngine._flow_entry(long_bu_mag, total_abs),
            "short_buildup": round(short_bu_mag, 4),
            "short_buildup_entry": FeatureEngine._flow_entry(short_bu_mag, total_abs),
            "long_unwinding": round(long_unw_mag, 4),
            "long_unwinding_entry": FeatureEngine._flow_entry(long_unw_mag, total_abs),
            "short_covering": round(short_cov_mag, 4),
            "short_covering_entry": FeatureEngine._flow_entry(short_cov_mag, total_abs),
            "flow_oi_total": round(total_abs, 4),
        }

    # ------------------------------------------------------------------
    # Momentum (None when insufficient data)
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_momentum_features(current_spot: float) -> dict[str, Any]:
        history = list(state_store.close_history)
        oi_history = list(state_store.oi_history)
        volume_history = list(state_store.volume_history)

        price_avail = len(history) >= 5
        oi_avail = len(oi_history) >= 5
        vol_avail = len(volume_history) >= 5

        if price_avail:
            v1 = history[-1] - history[-3]
            v2 = history[-3] - history[-5]
            accel = v1 - v2
        else:
            accel = None

        oi_accel = None
        if oi_avail:
            oi_v1 = oi_history[-1] - oi_history[-3]
            oi_v2 = oi_history[-3] - oi_history[-5]
            oi_accel = oi_v1 - oi_v2

        vol_accel = None
        if vol_avail:
            vol_v1 = volume_history[-1] - volume_history[-3]
            vol_v2 = volume_history[-3] - volume_history[-5]
            vol_accel = vol_v1 - vol_v2

        return {
            "price_acceleration": round(accel, 4) if accel is not None else None,
            "oi_acceleration": round(oi_accel, 4) if oi_accel is not None else None,
            "volume_acceleration": round(vol_accel, 4) if vol_accel is not None else None,
            "momentum_availability": {
                "price": price_avail,
                "oi": oi_avail,
                "volume": vol_avail,
            },
        }

    # ------------------------------------------------------------------
    # Technicals
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_technicals(spot: float) -> dict[str, Any]:
        prices = list(state_store.close_history)

        def ema_if_enough(window):
            return round(FeatureEngine._ema(prices, window), 4) if len(prices) >= window else None

        def rsi_if_enough(window):
            return round(FeatureEngine._rsi(prices, window), 4) if len(prices) >= window + 1 else None

        def atr_if_enough(window):
            highs = list(state_store.high_history)
            lows = list(state_store.low_history)
            closes = list(state_store.close_history)
            if len(highs) >= window + 1 and len(lows) >= window + 1 and len(closes) >= window + 1:
                return round(FeatureEngine._atr(highs, lows, closes, window), 4)
            return None

        def bollinger_if_enough(window):
            if len(prices) >= window:
                bands = FeatureEngine._bollinger_bands(prices, window)
                return {
                    "upper": round(bands["upper"], 4),
                    "middle": round(bands["middle"], 4),
                    "lower": round(bands["lower"], 4),
                }
            return None

        def macd_if_enough():
            if len(prices) >= 26:
                macd = FeatureEngine._macd(prices)
                return {
                    "line": round(macd["line"], 4),
                    "signal": round(macd["signal"], 4),
                    "hist": round(macd["hist"], 4),
                }
            return None

        ema_9 = ema_if_enough(9)
        ema_21 = ema_if_enough(21)
        ema_50 = ema_if_enough(50)
        rsi_14 = rsi_if_enough(14)
        atr_14 = atr_if_enough(14)
        bollinger = bollinger_if_enough(20)
        macd = macd_if_enough()
        vwap = round(FeatureEngine._vwap(prices, list(state_store.volume_history)), 4) if len(prices) >= 2 else None

        return {
            "ema_9": ema_9,
            "ema_21": ema_21,
            "ema_50": ema_50,
            "vwap": vwap,
            "rsi_14": rsi_14,
            "atr_14": atr_14,
            "bollinger_upper": bollinger["upper"] if bollinger else None,
            "bollinger_middle": bollinger["middle"] if bollinger else None,
            "bollinger_lower": bollinger["lower"] if bollinger else None,
            "macd_line": macd["line"] if macd else None,
            "macd_signal": macd["signal"] if macd else None,
            "macd_hist": macd["hist"] if macd else None,
        }

    # ------------------------------------------------------------------
    # Market features – **flow_bias normalisation is here**
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_market_features(market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)

        # ---- Normalise flow_bias to a canonical string ----
        raw_flow_bias = market_data.get("flow_bias", "NEUTRAL")
        if isinstance(raw_flow_bias, int):
            # Map integer codes to strings
            if raw_flow_bias == 1:
                flow_bias = "BULLISH"
            elif raw_flow_bias == -1:
                flow_bias = "BEARISH"
            elif raw_flow_bias == 0:
                flow_bias = "NEUTRAL"
            else:
                flow_bias = "NEUTRAL"
        elif isinstance(raw_flow_bias, str):
            flow_bias = raw_flow_bias.upper()
            if flow_bias not in ("BULLISH", "BEARISH", "NEUTRAL"):
                flow_bias = "NEUTRAL"
        else:
            flow_bias = "NEUTRAL"

        # ---- Other market features ----
        regime = regime_data.get("market_regime")
        regime_value = regime if isinstance(regime, str) else regime_data.get("regime", "UNKNOWN")
        breadth = 1.0 if "MOMENTUM_BULL" in str(regime_value) else 0.0 if "MOMENTUM_BEAR" in str(regime_value) else 0.5
        market_sentiment = "BULLISH" if breadth > 0.6 else "BEARISH" if breadth < 0.4 else "NEUTRAL"

        return {
            "regime": regime_value,
            "trend_regime": regime_data.get("trend", regime_data.get("market_regime", "UNKNOWN")),
            "volatility_regime": regime_data.get("volatility_regime", market_data.get("volatility_regime", "NORMAL")),
            "market_breadth": breadth,
            "market_sentiment": market_sentiment,
            "flow_bias": flow_bias,   # always a string
        }

    @staticmethod
    def _get_contract(strike_data: dict[str, Any], side: str) -> dict[str, Any]:
        side_upper = side.upper()
        contract = strike_data.get(side_upper) or strike_data.get(side) or {}
        if not isinstance(contract, dict):
            contract = {}
        prefix = side.lower()
        greeks = strike_data.get(f"{prefix}_greeks")
        if isinstance(greeks, dict):
            for key, value in greeks.items():
                contract.setdefault(key, value)
        for key in ("ltp", "oi", "delta_oi", "change_oi", "iv", "imag", "volume", "delta", "gamma", "theta", "vega",
                    "bid", "ask"):
            if contract.get(key) is None:
                flat = strike_data.get(f"{prefix}_{key}")
                if flat is not None:
                    contract[key] = flat
        return contract

    # ------------------------------------------------------------------
    # OI and ATM concentration
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_atm_concentration(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        total_oi = 0.0
        atm_oi = 0.0
        atm_band = max(1.0, spot * FeatureEngine.ATM_BAND_PCT)
        for strike_data in chain:
            try:
                strike = float(strike_data.get("strike", 0) or 0)
            except (TypeError, ValueError):
                strike = 0.0
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                oi = FeatureEngine._safe_float(contract.get("oi"))
                if oi <= 0:
                    continue
                total_oi += oi
                if spot > 0 and abs(strike - spot) <= atm_band:
                    atm_oi += oi
        raw = round(atm_oi / total_oi, 4) if total_oi > 0 else 0.0
        normalized = round(min(1.0, raw / 0.5), 4)
        return {
            "atm_concentration": raw,
            "atm_concentration_raw": raw,
            "atm_concentration_normalized": normalized,
            "atm_concentration_available": total_oi > 0,
        }

    @staticmethod
    def _compute_oi_features(chain: list[dict[str, Any]], market_data: dict[str, Any] | None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        total_oi = 0.0
        delta_oi = 0.0
        long_oi = 0.0
        short_oi = 0.0
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                total_oi += float(contract.get("oi", 0) or 0)
                change_oi = float(contract.get("delta_oi") or contract.get("change_oi") or 0)
                delta_oi += change_oi
                if change_oi > 0:
                    long_oi += float(contract.get("oi", 0) or 0)
                else:
                    short_oi += float(contract.get("oi", 0) or 0)
        long_oi_pct = round(long_oi / total_oi, 4) if total_oi else 0.0
        short_oi_pct = round(short_oi / total_oi, 4) if total_oi else 0.0
        oi_imbalance = long_oi_pct - short_oi_pct
        oi_strength = abs(oi_imbalance)
        return {
            "total_oi": round(total_oi, 4),
            "delta_oi": round(delta_oi, 4),
            "oi_change_pct": round((delta_oi / total_oi) * 100.0, 4) if total_oi else 0.0,
            "long_oi_pct": long_oi_pct,
            "short_oi_pct": short_oi_pct,
            "oi_imbalance": round(oi_imbalance, 4),
            "oi_strength": round(oi_strength, 4),
        }

    @staticmethod
    def _compute_pcr_features(market_data: dict[str, Any] | None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        pcr = float(market_data.get("pcr", 1.0) or 1.0)
        change_pcr = FeatureEngine._safe_dict(market_data.get("change_pcr"))
        return {
            "pcr": round(pcr, 4),
            "change_pcr": round(float(change_pcr.get("pcr_change", 0.0) or 0.0), 4),
            "pcr_change_pct": round(float(change_pcr.get("pcr_change_pct", 0.0) or 0.0), 4),
        }

    @staticmethod
    def _compute_greek_features(chain: list[dict[str, Any]], spot: float = 0.0) -> dict[str, Any]:
        delta_weighted = 0.0
        gamma_weighted = 0.0
        theta_weighted = 0.0
        vega_weighted = 0.0
        total_oi = 0.0
        gamma_k = 0.0
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                oi = float(contract.get("oi", 0) or 0)
                if oi == 0:
                    continue
                delta_weighted += float(contract.get("delta", 0) or 0) * oi
                gamma_weighted += float(contract.get("gamma", 0) or 0) * oi
                theta_weighted += float(contract.get("theta", 0) or 0) * oi
                vega_weighted += float(contract.get("vega", 0) or 0) * oi
                gamma_k += float(contract.get("gamma", 0) or 0) * oi * spot * 0.01
                total_oi += oi
        if total_oi > 0:
            delta_weighted /= total_oi
            gamma_weighted /= total_oi
            theta_weighted /= total_oi
            vega_weighted /= total_oi
        net_delta = delta_weighted
        net_gamma = gamma_weighted
        net_theta = theta_weighted
        net_vega = vega_weighted
        gamma_exposure_pct = round(min(1.0, abs(float(gamma_k) / max(abs(float(net_delta)) * total_oi * 0.01 + 1e-9, 1e-9))), 4) if total_oi else 0.0
        delta_bias = "BULLISH" if net_delta > 0 else "BEARISH" if net_delta < 0 else "NEUTRAL"
        gamma_bias = "LONG_GAMMA" if net_gamma > 0 else "SHORT_GAMMA" if net_gamma < 0 else "NEUTRAL"
        return {
            "delta": round(net_delta, 4),
            "gamma": round(net_gamma, 4),
            "theta": round(net_theta, 4),
            "vega": round(net_vega, 4),
            "gamma_k": round(gamma_k, 4),
            "gamma_proxy": gamma_exposure_pct,
            "gamma_exposure_pct": gamma_exposure_pct,
            "delta_bias": delta_bias,
            "gamma_bias": gamma_bias,
        }

    @staticmethod
    def _compute_volatility_features(market_data: dict[str, Any] | None, technicals: dict[str, Any],
                                     chain: list[dict[str, Any]] | None = None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        chain = chain or []
        spot = market_data.get("spot", 0.0)
        atm_strike = None
        if spot:
            atm_band = max(1.0, spot * FeatureEngine.ATM_BAND_PCT)
            for strike_data in chain:
                strike = float(strike_data.get("strike", 0) or 0)
                if strike > 0:
                    if atm_strike is None or abs(strike - spot) < abs(atm_strike - spot):
                        atm_strike = strike
        ce_ivs, pe_ivs, atm_ivs, otm_ivs, all_ivs = [], [], [], [], []
        for strike_data in chain:
            strike = float(strike_data.get("strike", 0) or 0)
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                iv = float(contract.get("iv", 0) or 0)
                if iv <= 0:
                    continue
                all_ivs.append(iv)
                if side == "ce":
                    ce_ivs.append(iv)
                else:
                    pe_ivs.append(iv)
                if atm_strike and abs(strike - atm_strike) <= 1:
                    atm_ivs.append(iv)
                elif (side == "ce" and strike > atm_strike) or (side == "pe" and strike < atm_strike):
                    otm_ivs.append(iv)
        avg_ce_iv = mean(ce_ivs) if ce_ivs else 0.0
        avg_pe_iv = mean(pe_ivs) if pe_ivs else 0.0
        avg_atm_iv = mean(atm_ivs) if atm_ivs else 0.0
        avg_otm_iv = mean(otm_ivs) if otm_ivs else 0.0
        avg_all_iv = mean(all_ivs) if all_ivs else 0.0
        iv_proxy = avg_atm_iv if avg_atm_iv > 0 else avg_all_iv if avg_all_iv > 0 else float(market_data.get("iv_proxy", 0.0) or 0.0)

        spreads = []
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                bid = float(contract.get("bid", 0) or 0)
                ask = float(contract.get("ask", 0) or 0)
                if bid > 0 and ask > 0:
                    mid = (bid + ask) / 2.0
                    spread_pct = (ask - bid) / mid if mid > 0 else 0.0
                    spreads.append(spread_pct)
        spread_pct = mean(spreads) if spreads else float(market_data.get("spread", 0.0) or 0.0)

        iv_rank = min(1.0, max(0.0, iv_proxy / 100.0))
        volatility_pct = iv_proxy
        iv_state = "HIGH" if iv_proxy > 30 else "LOW" if iv_proxy < 15 else "NORMAL"

        return {
            "iv_proxy": round(iv_proxy, 4),
            "iv_rank": round(iv_rank, 4),
            "volatility_pct": round(volatility_pct, 4),
            "iv_state": iv_state,
            "spread_pct": round(spread_pct, 4),
            "volume_shock": 1.0 if market_data.get("volatility_regime") == "HIGH" else 0.0,
            "avg_ce_iv": round(avg_ce_iv, 4),
            "avg_pe_iv": round(avg_pe_iv, 4),
            "avg_atm_iv": round(avg_atm_iv, 4),
            "avg_otm_iv": round(avg_otm_iv, 4),
        }

    @staticmethod
    def _compute_max_pain_drift() -> dict[str, Any]:
        mp = list(state_store.max_pain_history)
        if len(mp) < 2:
            return {
                "max_pain_drift": None,
                "max_pain_drift_abs": None,
                "max_pain_drift_pct": None,
                "max_pain_drift_available": False,
                "previous_max_pain": mp[-1] if mp else None,
            }
        current = float(mp[-1])
        prev = float(mp[-2])
        drift_abs = current - prev
        drift_pct = (drift_abs / max(abs(prev), 1e-9)) if prev else 0.0
        return {
            "max_pain_drift": round(drift_abs, 4),
            "max_pain_drift_abs": round(drift_abs, 4),
            "max_pain_drift_pct": round(drift_pct, 4),
            "max_pain_drift_available": True,
            "previous_max_pain": round(prev, 4),
        }

    @staticmethod
    def _compute_magnet_strength(spot: float, max_pain: float | None, atm_concentration_raw: float) -> float:
        max_pain_value = float(max_pain) if max_pain is not None else spot
        distance_pct = FeatureEngine._compute_max_pain_distance_pct(spot, max_pain_value)
        proximity = max(0.0, 1.0 - distance_pct)
        concentration = min(1.0, max(0.0, FeatureEngine._safe_float(atm_concentration_raw)))
        return round(min(1.0, (0.7 * proximity) + (0.3 * concentration)), 4)

    # ------------------------------------------------------------------
    # Derived scores
    # ------------------------------------------------------------------
    @staticmethod
    def compute_derived_scores(
        vector: dict[str, Any],
        market_data: dict[str, Any] | None = None,
        regime_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)

        price_acc = FeatureEngine._safe_float(vector.get("price_acceleration"))
        oi_acc = FeatureEngine._safe_float(vector.get("oi_acceleration"))
        vol_acc = FeatureEngine._safe_float(vector.get("volume_acceleration"))
        momentum_score = min(1.0, (abs(price_acc) / 100.0 + abs(oi_acc) / 20.0 + abs(vol_acc) / 5.0) / 3.0)

        oi_signal = (
            FeatureEngine._safe_float(vector.get("long_buildup"))
            + FeatureEngine._safe_float(vector.get("short_covering"))
            - FeatureEngine._safe_float(vector.get("short_buildup"))
            - FeatureEngine._safe_float(vector.get("long_unwinding"))
        ) / 20.0
        oi_score = min(1.0, max(0.0, (FeatureEngine._safe_float(vector.get("long_oi_pct"))
                                      - FeatureEngine._safe_float(vector.get("short_oi_pct"))
                                      + oi_signal + 1.0) / 2.0))

        greeks_score = min(1.0, (abs(FeatureEngine._safe_float(vector.get("delta")))
                                 + FeatureEngine._safe_float(vector.get("gamma_exposure_pct"))) / 2.0)

        structure = min(1.0, max(0.0, 1.0 - FeatureEngine._safe_float(vector.get("max_pain_distance_pct"))))
        magnet = min(1.0, FeatureEngine._safe_float(vector.get("magnet_strength")))
        spread_penalty = min(1.0, FeatureEngine._safe_float(vector.get("spread_pct")) / 10.0)
        market_structure_score = min(1.0, max(0.0, (0.6 * structure) + (0.2 * magnet) - (0.2 * spread_penalty)))

        liquidity_score = min(1.0, max(0.0, 1.0 - spread_penalty))

        pcr = FeatureEngine._safe_float(vector.get("pcr"), 1.0)
        pcr_score = min(1.0, max(0.0, 1.0 - abs(pcr - 1.0)))

        regime = str(regime_data.get("market_regime") or regime_data.get("regime") or "UNKNOWN").upper()
        if "MOMENTUM_BULL" in regime or "BULLISH" in regime:
            regime_score = 0.8
        elif "MOMENTUM_BEAR" in regime or "BEARISH" in regime:
            regime_score = 0.7
        elif "RANGE" in regime or "SIDEWAYS" in regime:
            regime_score = 0.5
        else:
            regime_score = 0.55

        volatility_score = min(1.0, FeatureEngine._safe_float(vector.get("iv_rank")))

        # TODO: Move pattern logic to Layer 13 PatternLibrary
        patterns = vector.get("contribution_breakdown", {}).get("matched_patterns") or []
        if patterns:
            pattern_score = min(1.0, (sum(float(p.get("confidence", 0.0) or 0.0) for p in patterns) / len(patterns))
                                + min(0.15, (len(patterns) - 1) * 0.05))
        else:
            pattern_score = 0.4
        pattern_score = min(1.0, pattern_score)

        risks = FeatureEngine._detect_risks(vector, market_data)
        risk_penalty = sum(15.0 if r.get("severity") == "HIGH" else 8.0 for r in risks)
        risk_score = min(1.0, max(0.0, 1.0 - (risk_penalty / 100.0)))

        completeness = FeatureEngine._safe_float(vector.get("completeness_score"), 100.0) / 100.0
        feature_quality_score = min(1.0, (0.5 * completeness)
                                    + (0.5 * FeatureEngine._safe_float(vector.get("feature_strength"))))

        return {
            "momentum_score": round(momentum_score, 4),
            "oi_score": round(oi_score, 4),
            "greeks_score": round(greeks_score, 4),
            "market_structure_score": round(market_structure_score, 4),
            "liquidity_score": round(liquidity_score, 4),
            "pcr_score": round(pcr_score, 4),
            "regime_score": round(regime_score, 4),
            "volatility_score": round(volatility_score, 4),
            "pattern_score": round(pattern_score, 4),
            "risk_score": round(risk_score, 4),
            "feature_quality_score": round(feature_quality_score, 4),
        }

    @staticmethod
    def _compute_state_features(spot: float, max_pain: float | None, market_data: dict[str, Any] | None,
                                atm_concentration_raw: float = 0.0) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        max_pain_value = float(max_pain) if max_pain is not None else spot
        prev_spot = state_store.get_prev_spot() or spot
        max_pain_drift = FeatureEngine._compute_max_pain_drift()
        magnet = FeatureEngine._compute_magnet_strength(spot, max_pain_value, atm_concentration_raw)
        return {
            "max_pain_distance": round(abs(spot - max_pain_value), 4),
            "magnet_strength": magnet,
            "max_pain_drift": max_pain_drift.get("max_pain_drift"),
            "max_pain_drift_abs": max_pain_drift.get("max_pain_drift_abs"),
            "max_pain_drift_pct": max_pain_drift.get("max_pain_drift_pct"),
            "max_pain_drift_available": max_pain_drift.get("max_pain_drift_available", False),
            "previous_spot": round(prev_spot, 4),
            "previous_max_pain": max_pain_drift.get("previous_max_pain"),
            "timestamp": market_data.get("timestamp") or datetime.utcnow().isoformat(),
        }

    # ------------------------------------------------------------------
    # Technical helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _ema(prices: list[float], window: int) -> float:
        if not prices:
            return 0.0
        if len(prices) < window:
            return float(prices[-1])
        multiplier = 2.0 / (window + 1.0)
        ema = float(prices[0])
        for value in prices[1:]:
            ema = (float(value) * multiplier) + (ema * (1 - multiplier))
        return ema

    @staticmethod
    def _rsi(prices: list[float], window: int) -> float:
        if len(prices) < 2:
            return 50.0
        deltas = [prices[i] - prices[i - 1] for i in range(1, len(prices))]
        gains = [max(delta, 0.0) for delta in deltas]
        losses = [abs(min(delta, 0.0)) for delta in deltas]
        avg_gain = mean(gains[-window:]) if len(gains) >= window else mean(gains)
        avg_loss = mean(losses[-window:]) if len(losses) >= window else mean(losses)
        if avg_loss == 0:
            return 100.0
        rs = avg_gain / avg_loss
        return 100.0 - (100.0 / (1.0 + rs))

    @staticmethod
    def _atr(highs: list[float], lows: list[float], closes: list[float], window: int) -> float:
        if len(highs) < 2 or len(lows) < 2 or len(closes) < 2:
            return 0.0
        tr_values = []
        for idx in range(1, min(len(highs), len(lows), len(closes))):
            high = float(highs[idx])
            low = float(lows[idx])
            prev_close = float(closes[idx - 1])
            tr = max(high - low, abs(high - prev_close), abs(low - prev_close))
            tr_values.append(tr)
        if not tr_values:
            return 0.0
        return mean(tr_values[-window:]) if len(tr_values) >= window else mean(tr_values)

    @staticmethod
    def _bollinger_bands(prices: list[float], window: int) -> dict[str, float]:
        if not prices:
            return {"upper": 0.0, "middle": 0.0, "lower": 0.0}
        sample = prices[-window:]
        if len(sample) < 2:
            return {"upper": float(sample[-1]), "middle": float(sample[-1]), "lower": float(sample[-1])}
        middle = mean(sample)
        variance = sum((value - middle) ** 2 for value in sample) / len(sample)
        std = variance ** 0.5
        return {"upper": middle + (2 * std), "middle": middle, "lower": middle - (2 * std)}

    @staticmethod
    def _macd(prices: list[float]) -> dict[str, float]:
        if len(prices) < 2:
            return {"line": 0.0, "signal": 0.0, "hist": 0.0}
        ema_12 = FeatureEngine._ema(prices, 12)
        ema_26 = FeatureEngine._ema(prices, 26)
        line = ema_12 - ema_26
        signal = line * 0.5
        return {"line": line, "signal": signal, "hist": line - signal}

    @staticmethod
    def _vwap(prices: list[float], volumes: list[float]) -> float:
        if not prices or not volumes:
            return float(prices[-1]) if prices else 0.0
        total_vol = sum(max(float(volume), 0.0) for volume in volumes[-20:])
        if total_vol == 0:
            return float(prices[-1])
        weighted = sum(float(price) * max(float(volume), 0.0) for price, volume in zip(prices[-20:], volumes[-20:]))
        return weighted / total_vol

    @staticmethod
    def _compute_max_pain_distance_pct(spot: float, max_pain: float | None) -> float:
        if max_pain is None:
            return 0.0
        distance = abs(float(spot) - float(max_pain))
        return round(min(1.0, distance / max(float(spot), 1.0)), 4)

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
        if value is None:
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    # ------------------------------------------------------------------
    # Sentiment and feature strength
    # ------------------------------------------------------------------
    @staticmethod
    def _compute_sentiment_score(vector: dict[str, Any], market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None) -> float:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)
        pcr = FeatureEngine._safe_float(market_data.get("pcr"), 1.0)
        change_pcr_data = FeatureEngine._safe_dict(market_data.get("change_pcr"))
        change_pcr = FeatureEngine._safe_float(change_pcr_data.get("pcr_change"), 0.0)
        flow_bias = str(market_data.get("flow_bias", "NEUTRAL")).upper()
        regime = str(regime_data.get("market_regime") or regime_data.get("regime") or "UNKNOWN")
        breadth = 1.0 if "MOMENTUM_BULL" in regime else 0.0 if "MOMENTUM_BEAR" in regime else 0.5
        flow_component = 1.0 if flow_bias in {"BULLISH", "LONG", "CALLS"} else 0.0 if flow_bias in {"BEARISH", "SHORT", "PUTS"} else 0.5
        pcr_component = min(1.0, pcr / 2.0)
        change_component = min(1.0, abs(change_pcr) / 3.0)
        momentum_component = min(1.0, abs(FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0)) / 100.0)
        oi_component = min(1.0, abs(FeatureEngine._safe_float(vector.get("oi_imbalance"), 0.0)))
        gamma_component = min(1.0, FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0))

        score = (
            0.25 * pcr_component +
            0.15 * change_component +
            0.20 * breadth +
            0.10 * flow_component +
            0.05 * momentum_component +
            0.15 * oi_component +
            0.10 * gamma_component
        )
        return round(min(1.0, max(0.0, score)), 4)

    @staticmethod
    def _compute_feature_strength(vector: dict[str, Any], market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None) -> float:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)
        sentiment_score = FeatureEngine._safe_float(vector.get("sentiment_score"), 0.5)
        momentum_strength = min(1.0, abs(FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0)) / 120.0)
        liquidity_strength = max(0.0, 1.0 - min(1.0, FeatureEngine._safe_float(vector.get("spread_pct"), 0.0) / 3.0))
        max_pain_strength = max(0.0, 1.0 - FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0))
        oi_strength = min(1.0, FeatureEngine._safe_float(vector.get("oi_strength"), 0.0))
        gamma_strength = min(1.0, FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0))
        iv_rank = FeatureEngine._safe_float(vector.get("iv_rank"), 0.0)

        score = (
            FeatureEngine.SCORING_WEIGHTS["sentiment"] * sentiment_score +
            FeatureEngine.SCORING_WEIGHTS["momentum"] * momentum_strength +
            FeatureEngine.SCORING_WEIGHTS["liquidity"] * liquidity_strength +
            FeatureEngine.SCORING_WEIGHTS["max_pain"] * max_pain_strength +
            FeatureEngine.SCORING_WEIGHTS["oi"] * oi_strength +
            FeatureEngine.SCORING_WEIGHTS["gamma"] * gamma_strength +
            FeatureEngine.SCORING_WEIGHTS["iv"] * iv_rank
        )
        return round(min(1.0, max(0.0, score)), 4)

    @staticmethod
    def _compute_regime_adjusted_score(feature_strength: float, sentiment_score: float, regime_data: dict[str, Any] | None) -> float:
        regime_data = FeatureEngine._safe_dict(regime_data)
        regime = str(regime_data.get("market_regime") or regime_data.get("regime") or "UNKNOWN")
        regime_bonus = 0.08 if "MOMENTUM_BULL" in regime else -0.08 if "MOMENTUM_BEAR" in regime else 0.0
        volatility_penalty = 0.05 if str(regime_data.get("volatility_regime") or "NORMAL").upper() == "HIGH" else 0.0
        score = feature_strength + regime_bonus - volatility_penalty
        return round(min(1.0, max(0.0, score + (0.05 * sentiment_score))), 4)

    @staticmethod
    def _build_feature_explanation(vector: dict[str, Any], market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        regime_data = FeatureEngine._safe_dict(regime_data)
        drivers: list[str] = []
        if FeatureEngine._safe_float(vector.get("sentiment_score"), 0.0) >= 0.65:
            drivers.append("PCR and flow bias are aligned")
        if abs(FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0)) >= 50.0:
            drivers.append("Momentum acceleration is expanding")
        if FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0) <= 0.02:
            drivers.append("Max pain is tightly clustered around spot")
        if FeatureEngine._safe_float(vector.get("spread_pct"), 0.0) <= 1.5:
            drivers.append("Liquidity is healthy for the contract")
        if not drivers:
            drivers = ["Baseline market context remains neutral"]
        summary = (
            f"Feature strength is {FeatureEngine._safe_float(vector.get('feature_strength'), 0.0):.0%} with {drivers[0].lower()}"
            if drivers
            else "Feature strength is neutral"
        )
        return {"summary": summary, "drivers": drivers}

    # ------------------------------------------------------------------
    # Completeness & Utilization
    # ------------------------------------------------------------------
    @staticmethod
    def calculate_completeness(vector: dict[str, Any]) -> tuple[float, int, int]:
        availability = vector.get("_availability")
        if not isinstance(availability, dict):
            return 0.0, 0, 0
        available = sum(1 for v in availability.values() if v)
        total = len(availability)
        score = round((available / total) * 100, 2) if total else 0.0
        return score, available, total

    @staticmethod
    def calculate_utilization(vector: dict[str, Any], available_count: int, total_availability: int) -> float:
        availability = vector.get("_availability")
        if not isinstance(availability, dict) or total_availability == 0:
            return 0.0

        meaningful = 0
        for key, avail in availability.items():
            if avail:
                value = vector.get(key)
                if value is not None:
                    meaningful += 1

        util = round((meaningful / total_availability) * 100, 2) if total_availability else 0.0
        return util

    # ------------------------------------------------------------------
    # Contribution breakdown, pattern detection, risk detection
    # ------------------------------------------------------------------
    @staticmethod
    def get_contribution_breakdown(vector: dict[str, Any], market_data: dict[str, Any] = None, evolved_weights: dict[str, float] = None) -> dict[str, Any]:
        if evolved_weights is None:
            evolved_weights = dict(FeatureEngine.CONTRIBUTION_WEIGHTS)

        contributions = {
            "sentiment_component": {
                "value": FeatureEngine._safe_float(vector.get("sentiment_score"), 0.0),
                "weight": evolved_weights.get("pcr", 0.21),
                "weighted": FeatureEngine._safe_float(vector.get("sentiment_score"), 0.0) * evolved_weights.get("pcr", 0.21)
            },
            "flow_component": {
                "value": FeatureEngine._safe_float(vector.get("long_oi_pct"), 0.0) - FeatureEngine._safe_float(vector.get("short_oi_pct"), 0.0),
                "weight": evolved_weights.get("flow", 0.17),
                "weighted": (FeatureEngine._safe_float(vector.get("long_oi_pct"), 0.0) - FeatureEngine._safe_float(vector.get("short_oi_pct"), 0.0)) * evolved_weights.get("flow", 0.17)
            },
            "gamma_component": {
                "value": FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0),
                "weight": evolved_weights.get("gamma", 0.25),
                "weighted": FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0) * evolved_weights.get("gamma", 0.25)
            },
            "momentum_component": {
                "value": FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0) / 100.0,
                "weight": evolved_weights.get("momentum", 0.14),
                "weighted": (FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0) / 100.0) * evolved_weights.get("momentum", 0.14)
            },
            "max_pain_component": {
                "value": 1.0 - FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0),
                "weight": evolved_weights.get("max_pain", 0.23),
                "weighted": (1.0 - FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0)) * evolved_weights.get("max_pain", 0.23)
            }
        }

        top_positive = []
        top_negative = []
        for component, data in contributions.items():
            if data["value"] > 0.3:
                top_positive.append((component, data["weighted"]))
            elif data["value"] < -0.3:
                top_negative.append((component, data["weighted"]))

        top_positive.sort(key=lambda x: x[1], reverse=True)
        top_negative.sort(key=lambda x: x[1], reverse=True)

        # TODO: Move pattern detection to Layer 13 PatternLibrary
        patterns = FeaturePatternAdapter.detect(vector, market_data or {})
        risks = FeatureEngine._detect_risks(vector, market_data or {})

        total_weighted = sum(c["weighted"] for c in contributions.values())

        return {
            "contributions": {k: v for k, v in contributions.items()},
            "top_positive_drivers": [{"component": c, "contribution": round(w, 4)} for c, w in top_positive[:3]],
            "top_negative_drivers": [{"component": c, "contribution": round(w, 4)} for c, w in top_negative[:3]],
            "matched_patterns": patterns,
            "identified_risks": risks,
            "overall_contribution": round(total_weighted, 4),
            "feature_strength": FeatureEngine._safe_float(vector.get("feature_strength"), 0.0),
            "regime_adjusted_score": FeatureEngine._safe_float(vector.get("regime_adjusted_score"), 0.0)
        }

    @staticmethod
    def _detect_patterns(vector: dict[str, Any], market_data: dict[str, Any]) -> list[dict[str, Any]]:
        patterns = []

        momentum = abs(FeatureEngine._safe_float(vector.get("price_acceleration"), 0.0))
        if momentum > 80.0:
            patterns.append({
                "pattern": "Strong Momentum",
                "confidence": min(1.0, momentum / 200.0),
                "behavior": "breakout_tendency"
            })
        elif momentum > 40.0:
            patterns.append({
                "pattern": "Moderate Momentum",
                "confidence": 0.7,
                "behavior": "trending"
            })

        max_pain_distance = FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0)
        if max_pain_distance < 0.05:
            patterns.append({
                "pattern": "Magnet Near Spot",
                "confidence": 1.0 - max_pain_distance,
                "behavior": "mean_reversion"
            })
        elif max_pain_distance < 0.15:
            patterns.append({
                "pattern": "Max Pain Clustering",
                "confidence": 0.8,
                "behavior": "consolidation"
            })

        volatility_pct = FeatureEngine._safe_float(vector.get("volatility_pct"), 0.0)
        if volatility_pct > 40.0:
            patterns.append({
                "pattern": "Volatility Expansion",
                "confidence": min(1.0, volatility_pct / 100.0),
                "behavior": "option_premium_play"
            })

        long_oi = FeatureEngine._safe_float(vector.get("long_oi_pct"), 0.0)
        short_oi = FeatureEngine._safe_float(vector.get("short_oi_pct"), 0.0)
        flow_imbalance = abs(long_oi - short_oi)
        if flow_imbalance > 0.15:
            direction = "Bullish" if long_oi > short_oi else "Bearish"
            patterns.append({
                "pattern": f"{direction} Flow Imbalance",
                "confidence": min(1.0, flow_imbalance / 0.5),
                "behavior": "directional"
            })

        if volatility_pct < 20.0 and max_pain_distance < 0.1:
            patterns.append({
                "pattern": "Volatility Squeeze",
                "confidence": 0.9,
                "behavior": "breakout_imminent"
            })

        gamma_exposure = FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0)
        if gamma_exposure > 0.6:
            patterns.append({
                "pattern": "Gamma Wall",
                "confidence": 0.9,
                "behavior": "pinning"
            })

        def _flow_norm(entry):
            return FeatureEngine._safe_float((entry or {}).get("normalized"))

        long_bu = _flow_norm(vector.get("long_buildup_entry"))
        short_bu = _flow_norm(vector.get("short_buildup_entry"))
        long_unw = _flow_norm(vector.get("long_unwinding_entry"))
        short_cov = _flow_norm(vector.get("short_covering_entry"))

        if long_bu > 0.25:
            klass = (vector.get("long_buildup_entry") or {}).get("classification", "WEAK")
            patterns.append({
                "pattern": f"{klass.title()} Long Buildup",
                "confidence": long_bu,
                "behavior": "bullish_conviction"
            })
        if short_bu > 0.25:
            klass = (vector.get("short_buildup_entry") or {}).get("classification", "WEAK")
            patterns.append({
                "pattern": f"{klass.title()} Short Buildup",
                "confidence": short_bu,
                "behavior": "bearish_conviction"
            })
        if long_unw > 0.25:
            klass = (vector.get("long_unwinding_entry") or {}).get("classification", "WEAK")
            patterns.append({
                "pattern": f"{klass.title()} Long Unwinding",
                "confidence": long_unw,
                "behavior": "bullish_exit"
            })
        if short_cov > 0.25:
            klass = (vector.get("short_covering_entry") or {}).get("classification", "WEAK")
            patterns.append({
                "pattern": f"{klass.title()} Short Covering",
                "confidence": short_cov,
                "behavior": "bearish_exit"
            })

        oi_change_pct = FeatureEngine._safe_float(vector.get("oi_change_pct"), 0.0)
        if oi_change_pct > 20.0:
            patterns.append({
                "pattern": "OI Explosion",
                "confidence": min(1.0, oi_change_pct / 50.0),
                "behavior": "volatility_influx"
            })
        elif oi_change_pct < -20.0:
            patterns.append({
                "pattern": "OI Collapse",
                "confidence": min(1.0, abs(oi_change_pct) / 50.0),
                "behavior": "liquidity_drain"
            })

        return patterns[:5]

    @staticmethod
    def _detect_risks(vector: dict[str, Any], market_data: dict[str, Any]) -> list[dict[str, str]]:
        risks = []

        spread_pct = FeatureEngine._safe_float(vector.get("spread_pct"), 0.0)
        if spread_pct > 3.0:
            risks.append({"type": "LIQUIDITY_RISK", "severity": "HIGH", "reason": "Wide bid-ask spread"})
        elif spread_pct > 1.5:
            risks.append({"type": "LIQUIDITY_RISK", "severity": "MEDIUM", "reason": "Elevated bid-ask spread"})

        max_pain_distance = FeatureEngine._safe_float(vector.get("max_pain_distance_pct"), 0.0)
        if max_pain_distance > 0.5:
            risks.append({"type": "GAP_RISK", "severity": "HIGH", "reason": "Large gap to max pain"})

        volatility_pct = FeatureEngine._safe_float(vector.get("volatility_pct"), 0.0)
        if volatility_pct > 60.0:
            risks.append({"type": "VOLATILITY_RISK", "severity": "HIGH", "reason": "Extreme volatility"})
        elif volatility_pct < 10.0:
            risks.append({"type": "VOLATILITY_RISK", "severity": "MEDIUM", "reason": "Low volatility may limit premiums"})

        atm_concentration = FeatureEngine._safe_float(vector.get("atm_concentration_normalized", vector.get("atm_concentration", 0.0)), 0.0)
        if atm_concentration > 0.8:
            risks.append({"type": "CONCENTRATION_RISK", "severity": "MEDIUM", "reason": "Open interest heavily concentrated at ATM"})

        completeness = FeatureEngine._safe_float(vector.get("completeness_score"), 100.0)
        if completeness < 70.0:
            risks.append({"type": "DATA_QUALITY_RISK", "severity": "MEDIUM", "reason": f"Low feature completeness: {completeness:.1f}%"})

        gamma_exposure = FeatureEngine._safe_float(vector.get("gamma_exposure_pct"), 0.0)
        if gamma_exposure > 0.8:
            risks.append({"type": "GAMMA_RISK", "severity": "HIGH", "reason": "High dealer gamma exposure"})

        return risks

    @staticmethod
    def get_explanation_with_breakdown(vector: dict[str, Any], market_data: dict[str, Any] = None, evolved_weights: dict[str, float] = None) -> dict[str, Any]:
        breakdown = FeatureEngine.get_contribution_breakdown(vector, market_data, evolved_weights)
        base_explanation = vector.get("feature_explanation", {"summary": "", "drivers": []})

        positive_drivers = [d["component"].replace("_component", "").replace("_", " ").title()
                           for d in breakdown["top_positive_drivers"]]
        negative_drivers = [d["component"].replace("_component", "").replace("_", " ").title()
                           for d in breakdown["top_negative_drivers"]]

        patterns_text = ", ".join([p["pattern"] for p in breakdown["matched_patterns"]]) if breakdown["matched_patterns"] else "No patterns detected"
        risks_text = "; ".join([f"{r['type']}: {r['reason']}" for r in breakdown["identified_risks"][:2]]) if breakdown["identified_risks"] else "No risks detected"

        detailed_summary = (
            f"Strength {breakdown['feature_strength']:.0%} ({breakdown['regime_adjusted_score']:.0%} regime-adjusted). "
            f"Top drivers: {', '.join(positive_drivers) if positive_drivers else 'balanced'}. "
            f"Patterns: {patterns_text}. Risks: {risks_text}."
        )

        return {
            "summary": detailed_summary,
            "drivers": base_explanation.get("drivers", []),
            "breakdown": breakdown,
            "complexity": "detailed" if len(breakdown["matched_patterns"]) > 2 else "moderate"
        }
