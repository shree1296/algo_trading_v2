from __future__ import annotations

from datetime import datetime
from typing import Any

from backend_v2.data.instrument_service import InstrumentService


class ExpiryManager:
    """Select and classify available expiries for option-chain snapshots."""

    def get_available_expiries(self, symbol: str) -> list[str]:
        try:
            df = InstrumentService.load_instruments()
        except Exception:
            return []

        subset = df[(df.get("name") == symbol) & (df.get("segment") == "NFO-OPT")]
        if subset.empty:
            return []

        expiries = [str(e) for e in subset.get("expiry", []).dropna().tolist() if str(e)]
        today = datetime.now().date()
        expiries = sorted(
            e for e in expiries if datetime.strptime(e, "%Y-%m-%d").date() >= today
        )[:8]
        return expiries

    def select_expiry(self, expiries: list[str], preferred: str | None = None) -> str | None:
        """Select an expiry from the available list.

        Returns:
            - `preferred` if it is in the available expiries list.
            - The nearest (first) expiry otherwise.
            - None if the list is empty.
        """
        if not expiries:
            return None
        if preferred and preferred in expiries:
            return preferred
        return expiries[0]

    def classify_expiry_state(self, expiry: str | None, spot: float | None, max_pain: float | None, pcr: float | None) -> str:
        if not expiry:
            return "NORMAL_EXPIRY"
        try:
            exp_date = datetime.strptime(str(expiry), "%Y-%m-%d").date()
        except ValueError:
            return "NORMAL_EXPIRY"

        today = datetime.now().date()
        days_to_expiry = (exp_date - today).days
        if days_to_expiry <= 0 and max_pain and spot:
            distance_pct = abs(spot - max_pain) / spot * 100.0
            if distance_pct < 0.3:
                return "PIN_RISK"

        if (pcr or 1.0) < 0.5 or (pcr or 1.0) > 2.5:
            return "HIGH_VOL_EXPIRY"
        return "NORMAL_EXPIRY"
