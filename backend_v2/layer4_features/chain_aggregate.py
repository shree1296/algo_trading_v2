"""Chain-level aggregate computation for Layer 4.

Stage 3: compute chain-wide features ONCE per option chain and share the
result across every CE/PE contract. Eliminates O(n) chain re-iteration per
contract (O(n^2) chain-wide) and, more importantly, fixes a correctness bug
where each contract previously saw only its own single strike for
chain-level features (PCR, total OI, gamma exposure, IV surface, spread,
ATM concentration).

The aggregator is intentionally dependency-free of the live event bus so it
can be unit tested in isolation. The FeatureEngine consumes the produced
dict as an optional ``chain_aggregate`` argument.
"""

from __future__ import annotations

from statistics import mean
from typing import Any


class ChainAggregator:
    """Pure aggregator of chain-level option features.

    Produces a flat dict of chain-wide features that are identical for every
    contract in the chain. The dict is keyed under ``chain_aggregate`` so it
    can be merged into a FeatureEngine vector without colliding with
    contract-specific fields.
    """

    # Centralized normalization / threshold constants (magic-number cleanup).
    ATM_BAND_PCT = 0.02          # strikes within +/-2% of spot == ATM band
    ATM_CONCENTRATION_REF = 0.5  # reference concentration for normalizing to 0-1
    SPREAD_CAP = 10.0            # spread_pct normalization denominator
    IV_RANK_DENOM = 100.0
    IV_HIGH = 30.0
    IV_LOW = 15.0
    FLOW_BAND_PTS = 200.0        # strike band (pts) for flow classification

    @classmethod
    def compute(
        cls,
        chain: list[dict[str, Any]],
        market_data: dict[str, Any] | None = None,
        spot: float | None = None,
    ) -> dict[str, Any]:
        """Compute the full chain-level feature set once.

        Parameters
        ----------
        chain : all strikes of the option chain.
        market_data : chain-level market context (pcr, max_pain, vix, ...).
        spot : reference spot price (defaults to market_data.spot).

        Returns
        -------
        dict keyed under ``chain_aggregate`` containing every chain-wide
        feature. Safe to merge into a FeatureEngine feature vector.
        """
        market_data = market_data if isinstance(market_data, dict) else {}
        chain = chain or []
        chain_spot = cls._safe_float(market_data.get("spot"), spot)

        # ---- OI totals / imbalance ----
        oi = cls._oi_totals(chain)
        # ---- Greeks (OI-weighted) + gamma_k ----
        greeks = cls._greeks(chain, chain_spot)
        # ---- IV surface / volatility ----
        vol = cls._volatility(chain, market_data, chain_spot)
        # ---- Spread / liquidity ----
        liqu = cls._liquidity(chain, market_data)
        # ---- ATM concentration ----
        atm = cls._atm_concentration(chain, chain_spot)
        # ---- Max pain / magnet / drift / market structure ----
        mkt = cls._market_structure(chain_spot, market_data, atm["atm_concentration_raw"])
        # ---- OI flow intelligence ----
        flow = cls._flow(chain, chain_spot)

        aggregate = {
            **oi,
            **greeks,
            **vol,
            **liqu,
            **atm,
            **mkt,
            **flow,
            "chain_spot": chain_spot,
            "chain_strikes": len(chain),
        }
        # Top-level convenience: expose the aggregate under the stable key.
        return {"chain_aggregate": aggregate}

    # ------------------------------------------------------------------
    # OI totals / imbalance
    # ------------------------------------------------------------------
    @staticmethod
    def _oi_totals(chain: list[dict[str, Any]]) -> dict[str, Any]:
        total_oi = 0.0
        delta_oi = 0.0
        long_oi = 0.0
        short_oi = 0.0
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = ChainAggregator._contract(strike_data, side)
                oi = ChainAggregator._safe_float(contract.get("oi"))
                total_oi += oi
                change_oi = ChainAggregator._safe_float(
                    contract.get("delta_oi", contract.get("change_oi"))
                )
                delta_oi += change_oi
                if change_oi > 0:
                    long_oi += oi
                else:
                    short_oi += oi
        long_oi_pct = (long_oi / total_oi) if total_oi else 0.0
        short_oi_pct = (short_oi / total_oi) if total_oi else 0.0
        oi_imbalance = long_oi_pct - short_oi_pct
        return {
            "total_oi": round(total_oi, 4),
            "delta_oi": round(delta_oi, 4),
            "oi_change_pct": round((delta_oi / total_oi) * 100.0, 4) if total_oi else 0.0,
            "long_oi_pct": round(long_oi_pct, 4),
            "short_oi_pct": round(short_oi_pct, 4),
            "oi_imbalance": round(oi_imbalance, 4),
            "oi_strength": round(abs(oi_imbalance), 4),
        }

    # ------------------------------------------------------------------
    # Greeks (OI-weighted) + gamma_k
    # ------------------------------------------------------------------
    @staticmethod
    def _greeks(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        delta_w = 0.0
        gamma_w = 0.0
        theta_w = 0.0
        vega_w = 0.0
        total_oi = 0.0
        gamma_k = 0.0
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = ChainAggregator._contract(strike_data, side)
                oi = ChainAggregator._safe_float(contract.get("oi"))
                if oi <= 0:
                    continue
                delta_w += ChainAggregator._safe_float(contract.get("delta")) * oi
                gamma_w += ChainAggregator._safe_float(contract.get("gamma")) * oi
                theta_w += ChainAggregator._safe_float(contract.get("theta")) * oi
                vega_w += ChainAggregator._safe_float(contract.get("vega")) * oi
                gamma_k += ChainAggregator._safe_float(contract.get("gamma")) * oi * spot * 0.01
                total_oi += oi
        if total_oi > 0:
            delta_w /= total_oi
            gamma_w /= total_oi
            theta_w /= total_oi
            vega_w /= total_oi
        # Genuine gamma exposure normalized 0-1 (gamma_k scaled by net delta * OI).
        gamma_exposure_pct = (
            round(
                min(
                    1.0,
                    abs(gamma_k) / max(abs(delta_w) * total_oi * 0.01 + 1e-9, 1e-9),
                ),
                4,
            )
            if total_oi > 0
            else 0.0
        )
        return {
            "delta": round(delta_w, 4),
            "gamma": round(gamma_w, 4),
            "theta": round(theta_w, 4),
            "vega": round(vega_w, 4),
            "gamma_k": round(gamma_k, 4),
            "gamma_proxy": gamma_exposure_pct,
            "gamma_exposure_pct": gamma_exposure_pct,
            "delta_bias": "BULLISH" if delta_w > 0 else "BEARISH" if delta_w < 0 else "NEUTRAL",
            "gamma_bias": "LONG_GAMMA" if gamma_w > 0 else "SHORT_GAMMA" if gamma_w < 0 else "NEUTRAL",
        }

    # ------------------------------------------------------------------
    # IV surface / volatility
    # ------------------------------------------------------------------
    @staticmethod
    def _volatility(chain: list[dict[str, Any]], market_data: dict[str, Any], spot: float) -> dict[str, Any]:
        atm_strike = ChainAggregator._atm_strike(chain, spot)
        ce_ivs, pe_ivs, atm_ivs, otm_ivs, all_ivs = [], [], [], [], []
        for strike_data in chain:
            strike = ChainAggregator._safe_float(strike_data.get("strike"))
            for side in ("ce", "pe"):
                contract = ChainAggregator._contract(strike_data, side)
                iv = ChainAggregator._safe_float(contract.get("iv"))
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
        avg_ce = mean(ce_ivs) if ce_ivs else 0.0
        avg_pe = mean(pe_ivs) if pe_ivs else 0.0
        avg_atm = mean(atm_ivs) if atm_ivs else 0.0
        avg_otm = mean(otm_ivs) if otm_ivs else 0.0
        avg_all = mean(all_ivs) if all_ivs else 0.0
        iv_proxy = (
            avg_atm if avg_atm > 0 else avg_all if avg_all > 0 else ChainAggregator._safe_float(market_data.get("iv_proxy"))
        )
        iv_rank = min(1.0, max(0.0, iv_proxy / ChainAggregator.IV_RANK_DENOM))
        iv_state = (
            "HIGH" if iv_proxy > ChainAggregator.IV_HIGH else "LOW" if iv_proxy < ChainAggregator.IV_LOW else "NORMAL"
        )
        return {
            "iv_proxy": round(iv_proxy, 4),
            "iv_rank": round(iv_rank, 4),
            "volatility_pct": round(iv_proxy, 4),
            "iv_state": iv_state,
            "avg_ce_iv": round(avg_ce, 4),
            "avg_pe_iv": round(avg_pe, 4),
            "avg_atm_iv": round(avg_atm, 4),
            "avg_otm_iv": round(avg_otm, 4),
        }

    # ------------------------------------------------------------------
    # Spread / liquidity
    # ------------------------------------------------------------------
    @staticmethod
    def _liquidity(chain: list[dict[str, Any]], market_data: dict[str, Any]) -> dict[str, Any]:
        spreads = []
        for strike_data in chain:
            for side in ("ce", "pe"):
                contract = ChainAggregator._contract(strike_data, side)
                bid = ChainAggregator._safe_float(contract.get("bid"))
                ask = ChainAggregator._safe_float(contract.get("ask"))
                if bid > 0 and ask > 0:
                    mid = (bid + ask) / 2.0
                    if mid > 0:
                        spreads.append((ask - bid) / mid)
        spread_pct = mean(spreads) if spreads else ChainAggregator._safe_float(market_data.get("spread"))
        spread_score = max(0.0, 1.0 - min(1.0, spread_pct / ChainAggregator.SPREAD_CAP))
        return {
            "spread_pct": round(spread_pct, 4),
            "spread_count": len(spreads),
            "liquidity_summary": {
                "spread_pct": round(spread_pct, 4),
                "spread_score": round(spread_score, 4),
                "quoted_spreads": len(spreads),
            },
        }

    # ------------------------------------------------------------------
    # ATM concentration
    # ------------------------------------------------------------------
    @staticmethod
    def _atm_concentration(chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        total_oi = 0.0
        atm_oi = 0.0
        for strike_data in chain:
            strike = ChainAggregator._safe_float(strike_data.get("strike"))
            for side in ("ce", "pe"):
                contract = ChainAggregator._contract(strike_data, side)
                oi = ChainAggregator._safe_float(contract.get("oi"))
                if oi <= 0:
                    continue
                total_oi += oi
                if spot > 0 and abs(strike - spot) / spot <= ChainAggregator.ATM_BAND_PCT:
                    atm_oi += oi
        raw = round(atm_oi / total_oi, 4) if total_oi > 0 else 0.0
        normalized = round(min(1.0, raw / ChainAggregator.ATM_CONCENTRATION_REF), 4)
        return {
            "atm_concentration": raw,
            "atm_concentration_raw": raw,
            "atm_concentration_normalized": normalized,
            "atm_concentration_available": total_oi > 0,
        }

    # ------------------------------------------------------------------
    # Max pain / magnet / drift / market structure
    # ------------------------------------------------------------------
    @staticmethod
    def _market_structure(spot: float, market_data: dict[str, Any], atm_concentration_raw: float) -> dict[str, Any]:
        max_pain = market_data.get("max_pain")
        max_pain_value = ChainAggregator._safe_float(max_pain, spot)
        max_pain_distance = abs(spot - max_pain_value)
        max_pain_distance_pct = min(1.0, max_pain_distance / max(spot, 1.0))
        proximity = max(0.0, 1.0 - max_pain_distance_pct)
        concentration = min(1.0, max(0.0, ChainAggregator._safe_float(atm_concentration_raw)))
        magnet = round(min(1.0, (0.7 * proximity) + (0.3 * concentration)), 4)
        return {
            "max_pain_distance": round(max_pain_distance, 4),
            "max_pain_distance_pct": round(max_pain_distance_pct, 4),
            "magnet_strength": magnet,
            "market_structure_summary": {
                "max_pain": max_pain_value,
                "max_pain_distance": round(max_pain_distance, 4),
                "max_pain_distance_pct": round(max_pain_distance_pct, 4),
                "magnet_strength": magnet,
            },
        }

    # ------------------------------------------------------------------
    # OI flow intelligence
    # ------------------------------------------------------------------
    @staticmethod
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
            "classification": ChainAggregator._classify_magnitude(normalized),
            "magnitude": round(raw, 4),
        }

    @classmethod
    def _flow(cls, chain: list[dict[str, Any]], spot: float) -> dict[str, Any]:
        """OI-weighted flow intelligence (chain-level, shared across contracts).

        Combines CE+PE OI delta per strike inside the ATM band; the sign of the
        combined OI change classifies buildup (+ve) vs unwinding (-ve) and the
        market price direction resolves long vs short. The ``*_entry`` dicts
        provide normalized magnitude/confidence/classification for each flow.
        """
        # Price direction: resolved from the spot vs the previous spot if the
        # first contract row carries a price_change; otherwise defaults to neutral.
        price_up = True
        for strike_data in chain:
            pc = ChainAggregator._safe_float(strike_data.get("price_change"))
            if pc != 0.0:
                price_up = pc > 0
                break

        long_bu = 0.0
        short_bu = 0.0
        long_unw = 0.0
        short_cov = 0.0
        total_abs = 0.0
        for strike_data in chain:
            strike = ChainAggregator._safe_float(strike_data.get("strike"))
            if abs(strike - spot) > ChainAggregator.FLOW_BAND_PTS:
                continue
            coi = ChainAggregator._safe_float(strike_data.get("ce_change_oi")) + ChainAggregator._safe_float(
                strike_data.get("pe_change_oi")
            )
            mag = abs(coi)
            if mag <= 0:
                continue
            total_abs += mag
            if coi > 0:
                if price_up:
                    long_bu += mag
                else:
                    short_bu += mag
            else:
                if price_up:
                    short_cov += mag
                else:
                    long_unw += mag
        oi_buildup = long_bu + short_bu
        return {
            "oi_buildup": round(oi_buildup, 4),
            "oi_buildup_entry": cls._flow_entry(oi_buildup, total_abs),
            "long_buildup": round(long_bu, 4),
            "long_buildup_entry": cls._flow_entry(long_bu, total_abs),
            "short_buildup": round(short_bu, 4),
            "short_buildup_entry": cls._flow_entry(short_bu, total_abs),
            "long_unwinding": round(long_unw, 4),
            "long_unwinding_entry": cls._flow_entry(long_unw, total_abs),
            "short_covering": round(short_cov, 4),
            "short_covering_entry": cls._flow_entry(short_cov, total_abs),
            "flow_oi_total": round(total_abs, 4),
        }

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _contract(strike_data: dict[str, Any], side: str) -> dict[str, Any]:
        side_upper = side.upper()
        contract = strike_data.get(side_upper) or strike_data.get(side) or {}
        if not isinstance(contract, dict):
            contract = {}
        prefix = side.lower()
        greeks = strike_data.get(f"{prefix}_greeks")
        if isinstance(greeks, dict):
            for key, value in greeks.items():
                contract.setdefault(key, value)
        for key in ("ltp", "oi", "delta_oi", "change_oi", "iv", "volume", "delta", "gamma", "theta", "vega",
                    "bid", "ask"):
            if contract.get(key) is None:
                flat = strike_data.get(f"{prefix}_{key}")
                if flat is not None:
                    contract[key] = flat
        return contract

    @staticmethod
    def _atm_strike(chain: list[dict[str, Any]], spot: float) -> float | None:
        atm_strike = None
        if spot:
            for strike_data in chain:
                strike = ChainAggregator._safe_float(strike_data.get("strike"))
                if strike > 0:
                    if atm_strike is None or abs(strike - spot) < abs(atm_strike - spot):
                        atm_strike = strike
        return atm_strike

    @staticmethod
    def _safe_float(value: Any, default: float = 0.0) -> float:
        if value is None:
            return default
        try:
            return float(value)
        except (TypeError, ValueError):
            return default
