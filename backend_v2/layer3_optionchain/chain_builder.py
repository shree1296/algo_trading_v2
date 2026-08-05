from __future__ import annotations

from typing import Any

from backend_v2.core.underlying_registry import underlying_registry
from .chain_snapshot import ChainSnapshot
from .chain_validator import ChainValidator
from .expiry_manager import ExpiryManager
from .greeks_engine import GreeksEngine
from .iv_engine import IvEngine
from .max_pain_engine import MaxPainEngine
from .oi_buildup_engine import OiBuildupEngine
from .pcr_engine import PcrEngine
from .strike_selector import StrikeSelector


class ChainBuilder:
    """Build layered option-chain snapshots from a simple chain representation.

    All symbol‑specific parameters (strike interval, subscription window) are
    obtained from the UnderlyingRegistry, making this builder fully generic.

    IV and Greeks are computed only when the market provides an implied volatility
    value for the contract. If no IV is available, these fields are omitted.
    """

    # Default risk-free rate (can be overridden via registry in the future)
    DEFAULT_RISK_FREE_RATE = 0.01

    def __init__(self) -> None:
        self.strike_selector = StrikeSelector()
        self.pcr_engine = PcrEngine()
        self.max_pain_engine = MaxPainEngine()
        self.oi_engine = OiBuildupEngine()
        self.expiry_manager = ExpiryManager()
        self.validator = ChainValidator()
        self.iv_engine = IvEngine()
        self.greeks_engine = GreeksEngine()

    def build_snapshot(
        self,
        symbol: str,
        chain: list[dict[str, Any]],
        spot: float | None,
        expiry: str | None = None,
        strike_interval: int | None = None,
        window: int | None = None,
    ) -> dict[str, Any]:
        """
        Build a full option‑chain snapshot for a given underlying.

        Args:
            symbol: Canonical underlying symbol (e.g. "NIFTY", "BANKNIFTY").
            chain: List of strike rows (each a dict with at least 'strike').
            spot: Current spot price.
            expiry: Optional expiry date string.
            strike_interval: Optional strike step (if None, looked up from registry).
            window: Optional number of strikes to include on each side of ATM
                    (if None, looked up from registry).

        Returns:
            A dict containing the full snapshot with analytics and metadata.
        """
        # ── Fetch registry metadata if parameters not provided ──────
        if strike_interval is None:
            strike_interval = underlying_registry.get_strike_step(symbol)

        if window is None:
            window = underlying_registry.get_subscription_window(symbol)

        if not chain:
            snapshot = ChainSnapshot(
                symbol=symbol,
                spot=spot,
                expiry=expiry,
                chain=[],
                metadata={
                    "underlying": symbol,
                    "strike_interval": strike_interval,
                    "window": window,
                    "n_strikes": 0,
                },
            )
            snapshot.chain_quality = self.validator.validate(snapshot.to_dict())
            return snapshot.to_dict()

        # ── Select strikes around ATM ──────────────────────────────
        selected_strikes = self.strike_selector.select_strikes(
            [row.get("strike") for row in chain if row.get("strike") is not None],
            spot,
            window,
        )
        selected_set = {float(v) for v in selected_strikes}

        rows: list[dict[str, Any]] = []
        for row in chain:
            strike = row.get("strike")
            if strike is None:
                continue
            strike_float = float(strike)
            if strike_float not in selected_set:
                continue

            normalized = dict(row)
            # Default values
            normalized.setdefault("ce_ltp", row.get("ce_ltp") or row.get("ltp") or 0.0)
            normalized.setdefault("pe_ltp", row.get("pe_ltp") or row.get("ltp") or 0.0)
            normalized.setdefault("ce_oi", row.get("ce_oi") or 0)
            normalized.setdefault("pe_oi", row.get("pe_oi") or 0)
            normalized.setdefault("ce_volume", row.get("ce_volume") or 0)
            normalized.setdefault("pe_volume", row.get("pe_volume") or 0)
            normalized.setdefault("ce_change_oi", row.get("ce_change_oi") or row.get("change_oi") or 0)
            normalized.setdefault("pe_change_oi", row.get("pe_change_oi") or row.get("change_oi") or 0)
            normalized.setdefault("liquidity", "RISKY")
            normalized.setdefault("strike_distance", abs(strike_float - float(spot or 0)))
            normalized.setdefault("distance_pct", 0.0)

            # ── Compute moneyness properly ─────────────────────────
            if spot is not None and spot > 0:
                if strike_float < spot:
                    moneyness = "ITM"
                elif strike_float > spot:
                    moneyness = "OTM"
                else:
                    moneyness = "ATM"
            else:
                moneyness = "ATM"  # fallback when spot unknown

            normalized["moneyness"] = moneyness

            # ── IV and Greeks (only if market provides an IV) ────────
            # Risk-free rate: configurable default; can be replaced by registry value later.
            risk_free_rate = self.DEFAULT_RISK_FREE_RATE

            # Use market-provided IV if available; otherwise skip IV/Greeks.
            # Prefer a dedicated "iv" field; fallback to "implied_volatility".
            market_iv = normalized.get("iv")
            if market_iv is None:
                market_iv = normalized.get("implied_volatility")

            if market_iv is not None:
                try:
                    market_iv = float(market_iv)
                except (TypeError, ValueError):
                    market_iv = None

            if market_iv is not None and market_iv > 0:
                # CE IV
                if normalized.get("ce_ltp"):
                    ce_iv = self.iv_engine.calculate_iv(
                        float(normalized["ce_ltp"]),
                        float(spot or 0),
                        strike_float,
                        risk_free_rate,
                        market_iv,  # use market IV as volatility proxy
                        "CE",
                    )
                    normalized["ce_iv"] = ce_iv
                    normalized["ce_greeks"] = self.greeks_engine.calculate_greeks(
                        float(normalized["ce_ltp"]),
                        float(spot or 0),
                        strike_float,
                        risk_free_rate,
                        market_iv,
                        "CE",
                        iv=ce_iv,
                    )
                # PE IV
                if normalized.get("pe_ltp"):
                    pe_iv = self.iv_engine.calculate_iv(
                        float(normalized["pe_ltp"]),
                        float(spot or 0),
                        strike_float,
                        risk_free_rate,
                        market_iv,
                        "PE",
                    )
                    normalized["pe_iv"] = pe_iv
                    normalized["pe_greeks"] = self.greeks_engine.calculate_greeks(
                        float(normalized["pe_ltp"]),
                        float(spot or 0),
                        strike_float,
                        risk_free_rate,
                        market_iv,
                        "PE",
                        iv=pe_iv,
                    )
            # else: no market IV available – leave IV/Greeks as undefined (None)

            rows.append(normalized)

        # ── Compute analytics ───────────────────────────────────────
        atm = min(
            rows,
            key=lambda row: abs(float(row.get("strike", 0)) - float(spot or 0)),
            default={"strike": spot},
        )["strike"]

        pcr_result = self.pcr_engine.compute_pcr_snapshot(rows, spot)
        max_pain = self.max_pain_engine.calculate_max_pain(rows)
        flow_bias = self.oi_engine.calculate_oi_build_up_bias(rows, spot)
        expiry_state = self.expiry_manager.classify_expiry_state(
            expiry,
            spot,
            max_pain,
            pcr_result["pcr"],
        )

        # ── Build snapshot ──────────────────────────────────────────
        snapshot = ChainSnapshot(
            symbol=symbol,
            spot=spot,
            atm=atm,
            expiry=expiry,
            chain=rows,
            pcr=pcr_result["pcr"],
            pcr_sentiment=pcr_result["sentiment"],
            max_pain=max_pain,
            flow_bias=flow_bias,
            gamma_zones=[],
            expiry_state=expiry_state,
            metadata={
                "underlying": symbol,
                "strike_interval": strike_interval,
                "window": window,
                "n_strikes": len(rows),
            },
        )

        snapshot.chain_quality = self.validator.validate(snapshot.to_dict())
        return snapshot.to_dict()