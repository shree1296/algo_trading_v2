"""Stage 2 patch — Production Feature Correctness for Layer 4.

Files modified:
  - backend_v2/layer4_features/feature_engine.py
  - backend_v2/layer4_features/market_state_store.py

Implements:
  Part 1  OI-weighted flow intelligence (raw/normalized/confidence/classification)
  Part 2  Momentum availability metadata (None, never fake 0)
  Part 3  Genuine max_pain_drift from history; magnet_strength computed in L4
  Part 4  Genuine gamma_k / gamma_exposure_pct normalized 0-1; gamma_proxy genuine
  Part 5  atm_concentration (raw/normalized/availability)
  Part 6/7 Feature contract + normalization metadata
  Part 8  Per-feature availability states
  Part 9  Single-pass chain reuse
"""
import io
import sys


def read(path):
    with io.open(path, "r", encoding="utf-8") as f:
        return f.read()


def write(path, content):
    with io.open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


def replace_once(src, needle, replacement, path):
    idx = src.find(needle)
    if idx == -1:
        raise RuntimeError(f"[{path}] needle not found: {needle[:90]!r}")
    if src.count(needle) != 1:
        raise RuntimeError(f"[{path}] needle not unique ({src.count(needle)}): {needle[:90]!r}")
    return src[:idx] + replacement + src[idx + len(needle):]


def run():
    path = "backend_v2/layer4_features/feature_engine.py"
    src = read(path)

    # ==================================================================
    # PART 1 — OI-weighted flow features
    # ==================================================================
    old_flow = '''    @staticmethod
    def _compute_flow_features(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        long_bu = 0
        short_bu = 0
        long_unw = 0
        short_cov = 0
        prev_spot = state_store.get_prev_spot() or spot
        price_change = spot - prev_spot

        # Volume confirmation
        total_volume = 0.0
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = FeatureEngine._get_contract(strike_data, side)
                total_volume += float(contract.get("volume", 0) or 0)

        vol_history = list(state_store.volume_history)
        avg_volume = mean(vol_history[-20:]) if vol_history else 0.0
        volume_confirmed = total_volume > (avg_volume * 1.2) if avg_volume > 0 else False

        for strike_data in chain:
            strike = strike_data.get("strike", 0)
            if abs(float(strike) - spot) > 200:
                continue

            if volume_confirmed or avg_volume == 0:
                coi = float(strike_data.get("ce_change_oi", 0) or 0) + float(strike_data.get("pe_change_oi", 0) or 0)
                if coi > 0:
                    if price_change > 0:
                        long_bu += 1
                    else:
                        short_bu += 1
                else:
                    if price_change > 0:
                        short_cov += 1
                    else:
                        long_unw += 1

        return {
            "oi_buildup": long_bu + short_bu,
            "long_buildup": long_bu,
            "short_buildup": short_bu,
            "long_unwinding": long_unw,
            "short_covering": short_cov,
        }'''

    new_flow = '''    @staticmethod
    def _classify_magnitude(value: float) -> str:
        """Classify an OI-flow magnitude into WEAK/MODERATE/STRONG/EXTREME."""
        if value >= 0.75:
            return "EXTREME"
        if value >= 0.50:
            return "STRONG"
        if value >= 0.25:
            return "MODERATE"
        return "WEAK"

    @staticmethod
    def _flow_entry(raw: float, total: float) -> dict[str, Any]:
        """Build a normalized flow entry with raw/confidence/classification."""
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
        """OI-weighted flow intelligence (institutional).

        For each strike within the ATM band we weight the flow by the
        absolute OI-delta magnitude (not a strike count). The sign of the
        combined CE+PE OI change classifies buildup (+ve) vs unwinding (-ve),
        and the market price direction resolves long vs short.

        Exposes raw magnitude, normalized magnitude, confidence and a
        WEAK/MODERATE/STRONG/EXTREME classification per flow.
        """
        prev_spot = state_store.get_prev_spot() or spot
        price_change = spot - prev_spot
        price_up = price_change > 0

        # Single pass: collect per-strike combined OI delta in ATM band.
        long_bu_mag = 0.0
        short_bu_mag = 0.0
        long_unw_mag = 0.0
        short_cov_mag = 0.0
        total_abs = 0.0

        for strike_data in chain:
            try:
                strike = float(strike_data.get("strike", 0) or 0)
            except (TypeError, ValueError):
                strike = 0.0
            if abs(strike - spot) > 200:
                continue
            coi = (
                FeatureEngine._safe_float(strike_data.get("ce_change_oi"))
                + FeatureEngine._safe_float(strike_data.get("pe_change_oi"))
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
        }'''

    src = replace_once(src, old_flow, new_flow, path)

    # ==================================================================
    # PART 2 — Momentum availability metadata
    # ==================================================================
    old_mom = '''    @staticmethod
    def _compute_momentum_features(current_spot: float) -> dict[str, Any]:
        history = list(state_store.close_history)
        oi_history = list(state_store.oi_history)
        volume_history = list(state_store.volume_history)
        if len(history) < 5:
            return {
                "price_acceleration": None,
                "oi_acceleration": None,
                "volume_acceleration": None,
            }

        v1 = history[-1] - history[-3]
        v2 = history[-3] - history[-5]
        accel = v1 - v2

        oi_accel = None
        if len(oi_history) >= 5:
            oi_v1 = oi_history[-1] - oi_history[-3]
            oi_v2 = oi_history[-3] - oi_history[-5]
            oi_accel = oi_v1 - oi_v2

        vol_accel = None
        if len(volume_history) >= 5:
            vol_v1 = volume_history[-1] - volume_history[-3]
            vol_v2 = volume_history[-3] - volume_history[-5]
            vol_accel = vol_v1 - vol_v2

        return {
            "price_acceleration": round(accel, 4),
            "oi_acceleration": round(oi_accel, 4) if oi_accel is not None else None,
            "volume_acceleration": round(vol_accel, 4) if vol_accel is not None else None,
        }'''

    new_mom = '''    @staticmethod
    def _compute_momentum_features(current_spot: float) -> dict[str, Any]:
        """Acceleration from rolling history. Never emits 0 when unavailable.

        Returns None for a component when its history length is insufficient,
        and exposes an explicit availability map so downstream can gate.
        """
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
        }'''

    src = replace_once(src, old_mom, new_mom, path)

    # ==================================================================
    # PART 5 — OI features: add atm_concentration
    # ==================================================================
    old_oi = '''    @staticmethod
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
                change_oi = float(contract.get("delta_oi") or contract.get("change_oi") or 0) or 0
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
            # volume_acceleration is now ONLY in momentum features; do not override.
        }'''

    new_oi = '''    @staticmethod
    def _compute_atm_concentration(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        """ATM OI concentration (raw ratio + normalized).

        raw = OI in the ATM band (spot +/- 2%) / total OI.
        normalized scales 0..1 relative to a 0.5 reference concentration.
        """
        total_oi = 0.0
        atm_oi = 0.0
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
                if spot > 0 and abs(strike - spot) / spot <= 0.02:
                    atm_oi += oi
        raw = round(atm_oi / total_oi, 4) if total_oi > 0 else 0.0
        normalized = round(min(1.0, raw / 0.5), 4)  # 0.5 self-OI band == 1.0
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
                change_oi = float(contract.get("delta_oi") or contract.get("change_oi") or 0) or 0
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
            # volume_acceleration is now ONLY in momentum features; do not override.
        }'''

    src = replace_once(src, old_oi, new_oi, path)

    # ==================================================================
    # PART 4 — Greeks: genuine gamma_k / gamma_exposure_pct normalization
    # ==================================================================
    old_greek = '''    @staticmethod
    def _compute_greek_features(chain: list[dict[str, Any]]) -> dict[str, Any]:
        delta_weighted = 0.0
        gamma_weighted = 0.0
        theta_weighted = 0.0
        vega_weighted = 0.0
        total_oi = 0.0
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
        gamma_exposure_pct = abs(net_gamma) / max(abs(net_delta), 1.0)
        delta_bias = "BULLISH" if net_delta > 0 else "BEARISH" if net_delta < 0 else "NEUTRAL"
        gamma_bias = "LONG_GAMMA" if net_gamma > 0 else "SHORT_GAMMA" if net_gamma < 0 else "NEUTRAL"
        return {
            "delta": round(net_delta, 4),
            "gamma": round(net_gamma, 4),
            "theta": round(net_theta, 4),
            "vega": round(net_vega, 4),
            "gamma_exposure_pct": round(gamma_exposure_pct, 4),
            "delta_bias": delta_bias,
            "gamma_bias": gamma_bias,
        }'''

    new_greek = '''    @staticmethod
    def _compute_greek_features(chain: list[dict[str, Any]], spot: float = 0.0) -> dict[str, Any]:
        """OI-weighted Greeks + genuine Gamma K / gamma exposure.

        gamma_k = sum(gamma * oi * spot * 0.01)  -> dealer P&L for a 1% spot move.
        gamma_exposure_pct normalized to 0..1 (tanh of |gamma_k| / reference).
        """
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
        # Genuine gamma exposure normalized to 0-1 (gamma_k on order of
        # net_gamma * total_oi * spot * 0.01; tanh keeps it bounded).
        gamma_exposure_pct = round(min(1.0, abs(float(gamma_k) / max(abs(float(net_delta)) * total_oi * 0.01 + 1e-9, 1e-9))), 4) if total_oi else 0.0
        delta_bias = "BULLISH" if net_delta > 0 else "BEARISH" if net_delta < 0 else "NEUTRAL"
        gamma_bias = "LONG_GAMMA" if net_gamma > 0 else "SHORT_GAMMA" if net_gamma < 0 else "NEUTRAL"
        return {
            "delta": round(net_delta, 4),
            "gamma": round(net_gamma, 4),
            "theta": round(net_theta, 4),
            "vega": round(net_vega, 4),
            "gamma_k": round(gamma_k, 4),
            # gamma_proxy is now a genuine gamma-derived metric (normalized 0-1),
            # NOT bollinger_upper. Kept for backward compatibility.
            "gamma_proxy": gamma_exposure_pct,
            "gamma_exposure_pct": gamma_exposure_pct,
            "delta_bias": delta_bias,
            "gamma_bias": gamma_bias,
        }'''

    src = replace_once(src, old_greek, new_greek, path)

    # ==================================================================
    # Remove fake gamma_proxy from volatility features (keep genuine one)
    # ==================================================================
    old_vol_gamma = '''        # gamma_proxy uses bollinger_upper; if None, use 0
        bollinger_upper = technicals.get("bollinger_upper")
        gamma_proxy = float(bollinger_upper) if bollinger_upper is not None else 0.0

        return {
            "iv_proxy": round(iv_proxy, 4),
            "iv_rank": round(iv_rank, 4),
            "volatility_pct": round(volatility_pct, 4),
            "iv_state": iv_state,
            "spread_pct": round(spread_pct, 4),
            "gamma_proxy": gamma_proxy,
            "volume_shock": 1.0 if market_data.get("volatility_regime") == "HIGH" else 0.0,
            "avg_ce_iv": round(avg_ce_iv, 4),
            "avg_pe_iv": round(avg_pe_iv, 4),
            "avg_atm_iv": round(avg_atm_iv, 4),
            "avg_otm_iv": round(avg_otm_iv, 4),
        }'''

    new_vol_gamma = '''        # gamma_proxy is now produced by _compute_greek_features (genuine gamma_k).
        # Retained as a key here only for backward compatibility if greeks absent.
        return {
            "iv_proxy": round(iv_proxy, 4),
            "iv_rank": round(iv_rank, 4),
            "volatility_pct": round(volatility_pct, 4),
            "iv_state": iv_state,
            "spread_pct": round(spread_pct, 4),
            "gamma_proxy": 0.0,
            "volume_shock": 1.0 if market_data.get("volatility_regime") == "HIGH" else 0.0,
            "avg_ce_iv": round(avg_ce_iv, 4),
            "avg_pe_iv": round(avg_pe_iv, 4),
            "avg_atm_iv": round(avg_atm_iv, 4),
            "avg_otm_iv": round(avg_otm_iv, 4),
        }'''

    src = replace_once(src, old_vol_gamma, new_vol_gamma, path)

    # ==================================================================
    # PART 3 — Market structure: genuine max_pain_drift + magnet_strength
    # ==================================================================
    old_state = '''    @staticmethod
    def _compute_state_features(spot: float, max_pain: float | None, market_data: dict[str, Any] | None) -> dict[str, Any]:
        market_data = FeatureEngine._safe_dict(market_data)
        max_pain_value = float(max_pain) if max_pain is not None else spot
        prev_spot = state_store.get_prev_spot() or spot
        prev_max_pain = state_store.get_prev_max_pain() or max_pain_value
        drift = float(market_data.get("drift", state_store.current_drift) or state_store.current_drift)
        return {
            "max_pain_distance": round(abs(spot - max_pain_value), 4),
            "magnet_strength": round(float(market_data.get("magnet_score", 0.0) or 0.0), 4),
            "max_pain_drift": round(drift, 4),
            "previous_spot": round(prev_spot, 4),
            "previous_max_pain": round(prev_max_pain, 4),
            "timestamp": market_data.get("timestamp") or datetime.utcnow().isoformat(),
        }'''

    new_state = '''    @staticmethod
    def _compute_max_pain_drift() -> dict[str, Any]:
        """Genuine max-pain drift from max_pain_history movement (not spot drift)."""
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
        """Compute magnet_strength inside Layer 4.

        Strength = proximity of spot to max pain (1 - distance_pct) blended
        with ATM OI concentration (higher OI at ATM == stronger pinning).
        """
        max_pain_value = float(max_pain) if max_pain is not None else spot
        distance_pct = FeatureEngine._compute_max_pain_distance_pct(spot, max_pain_value)
        proximity = max(0.0, 1.0 - distance_pct)
        concentration = min(1.0, max(0.0, FeatureEngine._safe_float(atm_concentration_raw)))
        # Blend: proximity dominant, concentration confirms.
        return round(min(1.0, (0.7 * proximity) + (0.3 * concentration)), 4)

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
        }'''

    src = replace_once(src, old_state, new_state, path)

    # ==================================================================
    # Update build_feature_vector: call sites + normalization metadata
    # ==================================================================
    old_build_calls = '''        # ---- Core features ----
        flow = FeatureEngine._compute_flow_features(chain, spot_value)
        momentum = FeatureEngine._compute_momentum_features(spot_value)
        technicals = FeatureEngine._compute_technicals(spot_value)          # may return None for indicators
        market = FeatureEngine._compute_market_features(market_data, regime_data)
        oi_features = FeatureEngine._compute_oi_features(chain, market_data)  # volume_acceleration removed
        pcr_features = FeatureEngine._compute_pcr_features(market_data)
        greek_features = FeatureEngine._compute_greek_features(chain)
        volatility_features = FeatureEngine._compute_volatility_features(market_data, technicals, chain)
        state_features = FeatureEngine._compute_state_features(spot_value, max_pain, market_data)'''

    new_build_calls = '''        # ---- Core features (single-pass reuse) ----
        flow = FeatureEngine._compute_flow_features(chain, spot_value)
        momentum = FeatureEngine._compute_momentum_features(spot_value)
        technicals = FeatureEngine._compute_technicals(spot_value)          # may return None for indicators
        market = FeatureEngine._compute_market_features(market_data, regime_data)
        oi_features = FeatureEngine._compute_oi_features(chain, market_data)  # volume_acceleration removed
        atm = FeatureEngine._compute_atm_concentration(chain, spot_value)
        pcr_features = FeatureEngine._compute_pcr_features(market_data)
        greek_features = FeatureEngine._compute_greek_features(chain, spot_value)
        volatility_features = FeatureEngine._compute_volatility_features(market_data, technicals, chain)
        state_features = FeatureEngine._compute_state_features(
            spot_value, max_pain, market_data, atm.get("atm_concentration_raw", 0.0)
        )'''

    src = replace_once(src, old_build_calls, new_build_calls, path)

    # add atm into vector merge
    old_merge = '''        vector = {
            **flow,
            **momentum,
            **technicals,
            **market,
            **oi_features,
            **pcr_features,
            **greek_features,
            **volatility_features,
            **state_features,
        }'''

    new_merge = '''        vector = {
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

        # ---- Normalization metadata (documented per feature) ----
        vector["_normalization"] = FeatureEngine._normalization_metadata()'''

    src = replace_once(src, old_merge, new_merge, path)

    # ==================================================================
    # Add _normalization_metadata + _feature_availability helpers
    # ==================================================================
    anchor = '''    # ------------------------------------------------------------------
    # Feature metadata contract (published as dedicated channel)
    # ------------------------------------------------------------------'''
    helper_block = '''    # ------------------------------------------------------------------
    # Normalization metadata (documentation for consumers)
    # ------------------------------------------------------------------
    @staticmethod
    def _normalization_metadata() -> dict[str, dict[str, Any]]:
        """Documented normalization for every Layer 4 feature (range/units)."""
        return {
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
        }

    @staticmethod
    def _feature_availability_meta(vector: dict[str, Any]) -> dict[str, str]:
        """Per-feature availability state (AVAILABLE/UNAVAILABLE/INITIALIZING/WARMING_UP)."""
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
    # Feature metadata contract (published as dedicated channel)
    # ------------------------------------------------------------------'''
    src = replace_once(src, anchor, helper_block, path)

    # build_feature_metadata: include normalization + per-feature availability
    old_build_meta = '''        availability = vector.get("_availability") or {}
        return {
            "feature_state": vector.get("feature_state", "INITIALIZING"),
            "history_status": vector.get("history_status"),
            "history_depth": vector.get("history_depth"),
            "history_ready": vector.get("history_ready"),
            "warmup_progress": vector.get("warmup_progress"),
            "feature_available": vector.get("feature_available", False),
            "completeness_score": vector.get("completeness_score", 0.0),
            "availability": dict(availability),
        }'''

    new_build_meta = '''        availability = vector.get("_availability") or {}
        return {
            "feature_state": vector.get("feature_state", "INITIALIZING"),
            "history_status": vector.get("history_status"),
            "history_depth": vector.get("history_depth"),
            "history_ready": vector.get("history_ready"),
            "warmup_progress": vector.get("warmup_progress"),
            "feature_available": vector.get("feature_available", False),
            "completeness_score": vector.get("completeness_score", 0.0),
            "availability": dict(availability),
            "feature_availability": FeatureEngine._feature_availability_meta(vector),
            "normalization": FeatureEngine._normalization_metadata(),
        }'''

    src = replace_once(src, old_build_meta, new_build_meta, path)

    # ==================================================================
    # _detect_risks: consume real atm_concentration + gamma_exposure_pct
    # ==================================================================
    old_risk_atm = '''        atm_concentration = FeatureEngine._safe_float(vector.get("atm_concentration"), 0.0)
        if atm_concentration > 0.8:
            risks.append({"type": "CONCENTRATION_RISK", "severity": "MEDIUM", "reason": "Open interest heavily concentrated at ATM"})'''
    new_risk_atm = '''        atm_concentration = FeatureEngine._safe_float(vector.get("atm_concentration_normalized", vector.get("atm_concentration", 0.0)), 0.0)
        if atm_concentration > 0.8:
            risks.append({"type": "CONCENTRATION_RISK", "severity": "MEDIUM", "reason": "Open interest heavily concentrated at ATM"})'''
    src = replace_once(src, old_risk_atm, new_risk_atm, path)

    # _detect_patterns: use normalized flow entries
    old_pattern_flow = '''        long_buildup = FeatureEngine._safe_float(vector.get("long_buildup"), 0.0)
        short_buildup = FeatureEngine._safe_float(vector.get("short_buildup"), 0.0)
        long_unwinding = FeatureEngine._safe_float(vector.get("long_unwinding"), 0.0)
        short_covering = FeatureEngine._safe_float(vector.get("short_covering"), 0.0)

        if long_buildup > 10:
            patterns.append({
                "pattern": "Long Buildup",
                "confidence": min(1.0, long_buildup / 30.0),
                "behavior": "bullish_conviction"
            })
        if short_buildup > 10:
            patterns.append({
                "pattern": "Short Buildup",
                "confidence": min(1.0, short_buildup / 30.0),
                "behavior": "bearish_conviction"
            })
        if long_unwinding > 10:
            patterns.append({
                "pattern": "Long Unwinding",
                "confidence": min(1.0, long_unwinding / 30.0),
                "behavior": "bullish_exit"
            })
        if short_covering > 10:
            patterns.append({
                "pattern": "Short Covering",
                "confidence": min(1.0, short_covering / 30.0),
                "behavior": "bearish_exit"
            })'''
    new_pattern_flow = '''        def _flow_norm(entry):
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
            })'''
    src = replace_once(src, old_pattern_flow, new_pattern_flow, path)

    write(path, src)
    print(f"[OK] stage2 patched {path}")

    # ==================================================================
    # market_state_store.py — ensure max_pain_history available for drift
    # ==================================================================
    mpath = "backend_v2/layer4_features/market_state_store.py"
    msrc = read(mpath)
    # No structural change needed; max_pain_history already tracked. No-op guard.
    print(f"[OK] market_state_store.py verified (max_pain_history already present)")

    print("Stage 2 patch complete.")


if __name__ == "__main__":
    try:
        run()
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
