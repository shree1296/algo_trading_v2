"""Projection service for option analytics API responses.

This service is the single owner of the option-analytics response contract.
It consumes the authoritative runtime snapshot from the option-chain manager and
maps it into the exact payloads expected by the frontend.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


class OptionAnalyticsProjectionService:
    """Project option-chain runtime snapshots into API-ready DTOs."""

    def __init__(self, option_chain_manager: Any) -> None:
        self._option_chain_manager = option_chain_manager

    def _now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def _normalise_symbol(self, instrument: str) -> str:
        mapping = {
            "NIFTY": "NIFTY",
            "BANKNIFTY": "BANKNIFTY",
            "FINNIFTY": "FINNIFTY",
            "MIDCPNIFTY": "MIDCPNIFTY",
        }
        return mapping.get(instrument.upper(), instrument.upper())

    def _resolve_snapshot(self, instrument: str) -> tuple[dict[str, Any] | None, str | None]:
        symbol = self._normalise_symbol(instrument)
        analytics = getattr(self._option_chain_manager, "analytics_service", None)
        if not analytics:
            return None, None
        cache = getattr(analytics, "option_chain_cache", None) or {}
        snapshot = cache.get(symbol)
        if not isinstance(snapshot, dict):
            return None, None
        resolved_expiry = snapshot.get("expiry") if snapshot.get("expiry") else None
        return snapshot, resolved_expiry

    def _resolve_intraday_snapshot(self, instrument: str) -> dict[str, Any] | None:
        symbol = self._normalise_symbol(instrument)
        runtime = getattr(self._option_chain_manager, "intraday_runtime", None)
        if runtime is None:
            return None
        snapshot = runtime.get_latest_snapshot(symbol)
        if isinstance(snapshot, dict):
            return snapshot
        return None

    def _resolve_insights_snapshot(self, instrument: str) -> dict[str, Any] | None:
        symbol = self._normalise_symbol(instrument)
        runtime = getattr(self._option_chain_manager, "insights_runtime", None)
        if runtime is None:
            return None
        snapshot = runtime.get_latest_snapshot(symbol)
        if isinstance(snapshot, dict):
            return snapshot
        return None

    def get_summary(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "spot": 0,
                "atm": 0,
                "pcr": 0,
                "maxPain": 0,
                "iv": 0,
                "marketBias": "Neutral",
                "oiTrend": "Flat",
                "gammaBias": "Neutral",
                "volume": 0,
                "putCallVolume": 0,
                "updatedAt": self._now_iso(),
            }

        chain = snapshot.get("chain", [])
        iv_values: list[float] = []
        for row in chain:
            if not isinstance(row, dict):
                continue
            ce_iv = row.get("ce_iv") or 0
            pe_iv = row.get("pe_iv") or 0
            if ce_iv:
                iv_values.append(float(ce_iv))
            if pe_iv:
                iv_values.append(float(pe_iv))
        avg_iv = sum(iv_values) / max(len(iv_values), 1)

        total_volume = sum(
            float(row.get("ce_volume", 0) or 0) + float(row.get("pe_volume", 0) or 0)
            for row in chain
            if isinstance(row, dict)
        )

        pcr_sentiment = str(snapshot.get("pcr_sentiment") or "Neutral")
        market_bias = (
            "Bullish"
            if pcr_sentiment.lower() == "bullish"
            else "Bearish"
            if pcr_sentiment.lower() == "bearish"
            else "Neutral"
        )

        total_ce_change = sum(
            float(row.get("ce_change_oi", 0) or 0) for row in chain if isinstance(row, dict)
        )
        total_pe_change = sum(
            float(row.get("pe_change_oi", 0) or 0) for row in chain if isinstance(row, dict)
        )
        oi_trend = (
            "Rising"
            if (total_ce_change + total_pe_change) > 0
            else "Falling"
            if (total_ce_change + total_pe_change) < 0
            else "Flat"
        )

        flow_bias = snapshot.get("flow_bias") or 0
        gamma_bias = (
            "Positive"
            if float(flow_bias) > 0
            else "Negative"
            if float(flow_bias) < 0
            else "Neutral"
        )

        pcr = snapshot.get("pcr") or 0
        max_pain = snapshot.get("max_pain") or 0
        spot = snapshot.get("spot") or 0
        atm = snapshot.get("atm") or 0

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "spot": float(spot),
            "atm": float(atm),
            "pcr": round(float(pcr), 2),
            "maxPain": float(max_pain),
            "iv": round(avg_iv * 100, 2),
            "marketBias": market_bias,
            "oiTrend": oi_trend,
            "gammaBias": gamma_bias,
            "volume": int(total_volume),
            "putCallVolume": round(float(pcr), 2),
            "updatedAt": self._now_iso(),
        }

    def get_chain(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "spot": 0,
                "atm": 0,
                "chain": [],
                "updatedAt": self._now_iso(),
            }

        spot = float(snapshot.get("spot") or 0)
        atm = float(snapshot.get("atm") or 0)
        raw_chain = snapshot.get("chain", [])

        rows: list[dict[str, Any]] = []
        for row in raw_chain:
            if not isinstance(row, dict):
                continue
            strike = float(row.get("strike", 0))
            if spot > 0:
                is_atm = abs(strike - spot) <= (spot * 0.01)
                is_itm = strike < spot
                is_otm = strike > spot
            else:
                is_atm = is_itm = is_otm = False

            ce_greeks = row.get("ce_greeks") or {}
            pe_greeks = row.get("pe_greeks") or {}
            rows.append({
                "strike": strike,
                "isAtm": is_atm,
                "isItm": is_itm,
                "isOtm": is_otm,
                "ce_oi": float(row.get("ce_oi", 0) or 0),
                "ce_oi_change": float(row.get("ce_change_oi", 0) or 0),
                "ce_volume": float(row.get("ce_volume", 0) or 0),
                "ce_iv": float(row.get("ce_iv", 0) or 0) * 100,
                "ce_delta": float(ce_greeks.get("delta", 0) or 0),
                "ce_gamma": float(ce_greeks.get("gamma", 0) or 0),
                "ce_theta": float(ce_greeks.get("theta", 0) or 0),
                "ce_vega": float(ce_greeks.get("vega", 0) or 0),
                "ce_ltp": float(row.get("ce_ltp", 0) or 0),
                "ce_bid": float(row.get("ce_bid", 0) or 0),
                "ce_ask": float(row.get("ce_ask", 0) or 0),
                "pe_oi": float(row.get("pe_oi", 0) or 0),
                "pe_oi_change": float(row.get("pe_change_oi", 0) or 0),
                "pe_volume": float(row.get("pe_volume", 0) or 0),
                "pe_iv": float(row.get("pe_iv", 0) or 0) * 100,
                "pe_delta": float(pe_greeks.get("delta", 0) or 0),
                "pe_gamma": float(pe_greeks.get("gamma", 0) or 0),
                "pe_theta": float(pe_greeks.get("theta", 0) or 0),
                "pe_vega": float(pe_greeks.get("vega", 0) or 0),
                "pe_ltp": float(row.get("pe_ltp", 0) or 0),
                "pe_bid": float(row.get("pe_bid", 0) or 0),
                "pe_ask": float(row.get("pe_ask", 0) or 0),
            })

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "spot": spot,
            "atm": atm,
            "chain": rows,
            "updatedAt": self._now_iso(),
        }

    def get_greeks(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "greeks": [],
                "updatedAt": self._now_iso(),
            }

        greeks_list: list[dict[str, Any]] = []
        for row in snapshot.get("chain", []):
            if not isinstance(row, dict):
                continue
            strike = float(row.get("strike", 0))
            ce_g = row.get("ce_greeks") or {}
            pe_g = row.get("pe_greeks") or {}
            greeks_list.append({
                "strike": strike,
                "ce_delta": round(float(ce_g.get("delta", 0) or 0), 4),
                "ce_gamma": round(float(ce_g.get("gamma", 0) or 0), 6),
                "ce_theta": round(float(ce_g.get("theta", 0) or 0), 4),
                "ce_vega": round(float(ce_g.get("vega", 0) or 0), 4),
                "ce_rho": round(float(ce_g.get("rho", 0) or 0), 4),
                "pe_delta": round(float(pe_g.get("delta", 0) or 0), 4),
                "pe_gamma": round(float(pe_g.get("gamma", 0) or 0), 6),
                "pe_theta": round(float(pe_g.get("theta", 0) or 0), 4),
                "pe_vega": round(float(pe_g.get("vega", 0) or 0), 4),
                "pe_rho": round(float(pe_g.get("rho", 0) or 0), 4),
            })

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "greeks": greeks_list,
            "updatedAt": self._now_iso(),
        }

    def get_iv_smile(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "currentIv": [],
                "previousIv": [],
                "atmIv": 0,
                "skew": 0,
                "smile": 0,
                "termStructure": [],
                "updatedAt": self._now_iso(),
            }

        atm = float(snapshot.get("atm") or 0)
        current_iv: list[dict[str, Any]] = []

        for row in snapshot.get("chain", []):
            if not isinstance(row, dict):
                continue
            strike = float(row.get("strike", 0))
            ce_iv = float(row.get("ce_iv", 0) or 0) * 100
            pe_iv = float(row.get("pe_iv", 0) or 0) * 100
            current_iv.append({
                "strike": strike,
                "ce_iv": round(ce_iv, 2),
                "pe_iv": round(pe_iv, 2),
                "atmIv": atm,
                "skew": round(pe_iv - ce_iv, 2),
            })

        atm_iv = 0
        if current_iv and atm > 0:
            closest = min(current_iv, key=lambda pt: abs(pt["strike"] - atm))
            atm_iv = (closest["ce_iv"] + closest["pe_iv"]) / 2

        skew = 0
        if len(current_iv) > 4:
            otm_put_iv = current_iv[0]["pe_iv"] if current_iv[0]["pe_iv"] > 0 else 0
            otm_call_iv = current_iv[-1]["ce_iv"] if current_iv[-1]["ce_iv"] > 0 else 0
            skew = otm_put_iv - otm_call_iv

        smile = 0
        if len(current_iv) > 4 and atm_iv > 0:
            wing_ivs = [pt["ce_iv"] for pt in current_iv[:2] if pt["ce_iv"] > 0]
            wing_ivs += [pt["pe_iv"] for pt in current_iv[-2:] if pt["pe_iv"] > 0]
            if wing_ivs:
                smile = (sum(wing_ivs) / len(wing_ivs)) - atm_iv

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "currentIv": current_iv,
            "previousIv": [],
            "atmIv": round(atm_iv, 2),
            "skew": round(skew, 2),
            "smile": round(smile, 2),
            "termStructure": [],
            "updatedAt": self._now_iso(),
        }

    def get_pcr_max_pain(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "pcr": 0,
                "pcrTrend": "",
                "pcrChange": 0,
                "pcrSignal": "",
                "maxPain": 0,
                "maxPainPrevious": 0,
                "maxPainDistance": 0,
                "maxPainMovement": "",
                "bias": "",
                "interpretation": "",
                "timeline": [],
                "updatedAt": self._now_iso(),
            }

        pcr = float(snapshot.get("pcr") or 1.0)
        max_pain = float(snapshot.get("max_pain") or 0)
        spot = float(snapshot.get("spot") or 0)
        pcr_sentiment = str(snapshot.get("pcr_sentiment") or "Neutral")

        if pcr >= 1.2:
            pcr_signal = "Bullish"
        elif pcr <= 0.8:
            pcr_signal = "Bearish"
        else:
            pcr_signal = "Neutral"

        bias = (
            "Bullish"
            if pcr_sentiment.lower() == "bullish"
            else "Bearish"
            if pcr_sentiment.lower() == "bearish"
            else "Neutral"
        )

        max_pain_distance = abs(spot - max_pain) if spot > 0 and max_pain > 0 else 0
        max_pain_movement = (
            "Higher" if max_pain > spot else "Lower" if max_pain < spot else "Stable"
        )

        interpretation = (
            f"Max Pain at {max_pain:,.0f} ({(max_pain_distance / max(spot, 1) * 100):.1f}% from spot). "
            f"PCR at {pcr:.2f} ({bias.lower()}). "
            f"Market may pin near {max_pain:,.0f} on expiry."
            if max_pain > 0
            else ""
        )

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "pcr": round(pcr, 2),
            "pcrTrend": pcr_signal,
            "pcrChange": 0,
            "pcrSignal": pcr_signal,
            "maxPain": round(max_pain),
            "maxPainPrevious": round(max_pain),
            "maxPainDistance": round(max_pain_distance),
            "maxPainMovement": max_pain_movement,
            "bias": bias,
            "interpretation": interpretation,
            "timeline": [],
            "updatedAt": self._now_iso(),
        }

    def get_oi(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "highestCallOi": 0,
                "highestCallOiStrike": 0,
                "highestPutOi": 0,
                "highestPutOiStrike": 0,
                "oiConcentration": 0,
                "support": 0,
                "resistance": 0,
                "writing": "",
                "unwinding": "",
                "freshBuildUp": "",
                "strikeRanking": [],
                "updatedAt": self._now_iso(),
            }

        chain = snapshot.get("chain", [])
        spot = float(snapshot.get("spot") or 0)

        highest_call_oi = 0
        highest_call_strike = 0
        highest_put_oi = 0
        highest_put_strike = 0
        strike_ranking: list[dict[str, Any]] = []

        for row in chain:
            if not isinstance(row, dict):
                continue
            strike = float(row.get("strike", 0))
            ce_oi = float(row.get("ce_oi", 0) or 0)
            pe_oi = float(row.get("pe_oi", 0) or 0)
            ce_change = float(row.get("ce_change_oi", 0) or 0)
            pe_change = float(row.get("pe_change_oi", 0) or 0)

            if ce_oi > highest_call_oi:
                highest_call_oi = ce_oi
                highest_call_strike = strike
            if pe_oi > highest_put_oi:
                highest_put_oi = pe_oi
                highest_put_strike = strike

            strike_ranking.append({
                "strike": strike,
                "callOi": int(ce_oi),
                "putOi": int(pe_oi),
                "changeCall": int(ce_change),
                "changePut": int(pe_change),
            })

        strike_ranking.sort(key=lambda x: x["callOi"] + x["putOi"], reverse=True)
        total_oi = sum(s["callOi"] + s["putOi"] for s in strike_ranking)
        top5_oi = sum(s["callOi"] + s["putOi"] for s in strike_ranking[:5])
        oi_concentration = (top5_oi / total_oi * 100) if total_oi > 0 else 0
        support = highest_put_strike if highest_put_strike > 0 else (spot * 0.98)
        resistance = highest_call_strike if highest_call_strike > 0 else (spot * 1.02)

        total_ce_change = sum(s["changeCall"] for s in strike_ranking)
        total_pe_change = sum(s["changePut"] for s in strike_ranking)

        writing_parts: list[str] = []
        unwinding_parts: list[str] = []
        if total_ce_change > 0:
            writing_parts.append(f"Call writing: +{total_ce_change:,}")
        if total_pe_change > 0:
            writing_parts.append(f"Put writing: +{total_pe_change:,}")
        if total_ce_change < 0:
            unwinding_parts.append(f"Call unwinding: {total_ce_change:,}")
        if total_pe_change < 0:
            unwinding_parts.append(f"Put unwinding: {total_pe_change:,}")

        writing = "; ".join(writing_parts)
        unwinding = "; ".join(unwinding_parts)
        buildup_strikes = [s for s in strike_ranking if s["changeCall"] > 0 or s["changePut"] > 0]
        fresh_buildup = ", ".join(f"@{s['strike']:,.0f}" for s in buildup_strikes[:3]) if buildup_strikes else ""

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "highestCallOi": int(highest_call_oi),
            "highestCallOiStrike": float(highest_call_strike),
            "highestPutOi": int(highest_put_oi),
            "highestPutOiStrike": float(highest_put_strike),
            "oiConcentration": round(oi_concentration, 1),
            "support": float(support),
            "resistance": float(resistance),
            "writing": writing,
            "unwinding": unwinding,
            "freshBuildUp": fresh_buildup,
            "strikeRanking": strike_ranking,
            "updatedAt": self._now_iso(),
        }

    def get_intraday(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        symbol = self._normalise_symbol(instrument)
        runtime_snapshot = self._resolve_intraday_snapshot(instrument)
        if runtime_snapshot:
            return {
                "instrument": symbol,
                "expiry": runtime_snapshot.get("expiry") or expiry or "",
                "oiTimeline": runtime_snapshot.get("oiTimeline", []),
                "pcrTimeline": runtime_snapshot.get("pcrTimeline", []),
                "maxPainTimeline": runtime_snapshot.get("maxPainTimeline", []),
                "ivTimeline": runtime_snapshot.get("ivTimeline", []),
                "volumeTimeline": runtime_snapshot.get("volumeTimeline", []),
                "greeksTimeline": runtime_snapshot.get("greeksTimeline", []),
                "updatedAt": runtime_snapshot.get("updatedAt") or self._now_iso(),
            }
        return {
            "instrument": symbol,
            "expiry": expiry or "",
            "oiTimeline": [],
            "pcrTimeline": [],
            "maxPainTimeline": [],
            "ivTimeline": [],
            "volumeTimeline": [],
            "greeksTimeline": [],
            "updatedAt": self._now_iso(),
        }

    def get_insights(self, instrument: str, expiry: str | None = None) -> dict[str, Any]:
        snapshot, resolved_expiry = self._resolve_snapshot(instrument)
        symbol = self._normalise_symbol(instrument)
        runtime_snapshot = self._resolve_insights_snapshot(instrument)
        if runtime_snapshot:
            return {
                "instrument": symbol,
                "expiry": runtime_snapshot.get("expiry") or resolved_expiry or expiry or "",
                "bias": runtime_snapshot.get("bias") or "Neutral",
                "summary": runtime_snapshot.get("summary") or "Insufficient data to generate insights.",
                "expectedMove": runtime_snapshot.get("expectedMove") or "N/A",
                "confidence": runtime_snapshot.get("confidence") or 0,
                "factors": runtime_snapshot.get("factors") or [],
                "updatedAt": runtime_snapshot.get("updatedAt") or self._now_iso(),
            }
        if not snapshot:
            return {
                "instrument": symbol,
                "expiry": expiry or "",
                "bias": "Neutral",
                "summary": "Insufficient data to generate insights.",
                "expectedMove": "N/A",
                "confidence": 0,
                "factors": [],
                "updatedAt": self._now_iso(),
            }

        pcr = float(snapshot.get("pcr") or 1.0)
        max_pain = float(snapshot.get("max_pain") or 0)
        spot = float(snapshot.get("spot") or 0)
        pcr_sentiment = str(snapshot.get("pcr_sentiment") or "Neutral")
        chain = snapshot.get("chain", [])

        if pcr_sentiment.lower() == "bullish":
            bias = "Bullish"
        elif pcr_sentiment.lower() == "bearish":
            bias = "Bearish"
        else:
            bias = "Neutral"

        factors: list[str] = []
        if pcr >= 1.2:
            factors.append(f"PCR at {pcr:.2f} — bullish bias")
        elif pcr <= 0.8:
            factors.append(f"PCR at {pcr:.2f} — bearish bias")
        else:
            factors.append(f"PCR at {pcr:.2f} — neutral")

        if max_pain > 0 and spot > 0:
            dist_pct = abs(spot - max_pain) / spot * 100
            if dist_pct < 1:
                factors.append(f"Spot within {dist_pct:.1f}% of Max Pain ({max_pain:,.0f})")
            else:
                factors.append(f"Max Pain at {max_pain:,.0f} ({dist_pct:.1f}% from spot)")

        total_ce_oi = sum(float(row.get("ce_oi", 0) or 0) for row in chain if isinstance(row, dict))
        total_pe_oi = sum(float(row.get("pe_oi", 0) or 0) for row in chain if isinstance(row, dict))
        if total_ce_oi > total_pe_oi * 1.5:
            factors.append(f"Call OI ({total_ce_oi:,.0f}) dominates Put OI ({total_pe_oi:,.0f})")
        elif total_pe_oi > total_ce_oi * 1.5:
            factors.append(f"Put OI ({total_pe_oi:,.0f}) dominates Call OI ({total_ce_oi:,.0f})")

        summary_parts: list[str] = []
        if bias == "Bullish":
            summary_parts.append("Current Bias: Bullish")
            summary_parts.append(f"PCR increasing at {pcr:.2f}. Put writing observed near key supports.")
            if max_pain > 0:
                summary_parts.append(f"Max Pain at {max_pain:,.0f} — gamma support remains strong.")
            summary_parts.append("Expected move: Bullish continuation.")
        elif bias == "Bearish":
            summary_parts.append("Current Bias: Bearish")
            summary_parts.append(f"PCR decreasing at {pcr:.2f}. Call writing observed near key resistances.")
            if max_pain > 0:
                summary_parts.append(f"Max Pain at {max_pain:,.0f} — downside pressure expected.")
            summary_parts.append("Expected move: Bearish continuation.")
        else:
            summary_parts.append("Current Bias: Neutral")
            summary_parts.append(f"PCR at {pcr:.2f} — no clear directional bias.")
            if max_pain > 0 and spot > 0:
                dist_pct = abs(spot - max_pain) / spot * 100
                if dist_pct < 1:
                    summary_parts.append(f"Spot near Max Pain ({max_pain:,.0f}) — pin risk active.")
            summary_parts.append("Expected move: Range-bound.")

        expected_move = "N/A"
        if max_pain > 0 and spot > 0:
            diff = abs(spot - max_pain)
            expected_move = f"{diff:,.0f} pts towards {max_pain:,.0f}"

        n_strikes = len(chain)
        has_volume = any(
            float(row.get("ce_volume", 0) or 0) > 0 or float(row.get("pe_volume", 0) or 0) > 0
            for row in chain
            if isinstance(row, dict)
        )
        confidence = 0
        if n_strikes > 0 and spot > 0:
            confidence = min(95, 50 + n_strikes)
            if has_volume:
                confidence = min(95, confidence + 10)

        return {
            "instrument": symbol,
            "expiry": resolved_expiry or expiry or "",
            "bias": bias,
            "summary": "\n".join(summary_parts),
            "expectedMove": expected_move,
            "confidence": confidence,
            "factors": factors[:5],
            "updatedAt": self._now_iso(),
        }
