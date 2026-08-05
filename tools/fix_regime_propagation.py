"""Wire authoritative regime data into Layer 4 feature engineering.

Root cause (Issue 2/3): `feature_service.latest_regime` is never populated,
and `_build_contract_vector` derives `regime_label` from
`chain_snapshot.get("market_regime")` which is almost never set. As a result
the feature vector's `regime` is `UNKNOWN`, which:
  - lowers the brain-score regime component,
  - makes signals neutral, and
  - causes the Risk Engine to reject everything.

Fix (no fake values): subscribe the FeatureEngineeringService to the
authoritative `REGIME_UPDATED_EVENT` published by the RegimeManager, cache the
latest regime snapshot, and fall back to it when the chain snapshot does not
carry its own regime. This preserves single-ownership (regime is still computed
by the RegimeEngine) and only propagates real data.
"""

import pathlib

FILE = pathlib.Path(__file__).resolve().parents[1] / "backend_v2" / "layer4_features" / "feature_service.py"


def _replace(source: str, old: str, new: str) -> str:
    if old not in source:
        raise RuntimeError(f"Pattern not found:\n{old[:300]}")
    return source.replace(old, new, 1)


def main() -> None:
    source = FILE.read_text(encoding="utf-8").replace("\r\n", "\n")

    # 1) Add REGIME_UPDATED_EVENT handling to process_event.
    old = (
        "        if event_type == \"OPTION_CHAIN_UPDATED_EVENT\":\n"
        "            return self.process_chain(payload)\n"
        "        return []\n"
    )
    new = (
        "        if event_type == \"OPTION_CHAIN_UPDATED_EVENT\":\n"
        "            return self.process_chain(payload)\n"
        "        if event_type == \"REGIME_UPDATED_EVENT\":\n"
        "            self.process_regime(payload)\n"
        "            return []\n"
        "        return []\n"
    )
    source = _replace(source, old, new)

    # 2) Add process_regime method that caches the authoritative regime snapshot.
    old_method_anchor = (
        "    def process_tick(self, payload: dict[str, Any]) -> dict[str, Any] | None:\n"
    )
    new_method = (
        "    def process_regime(self, payload: dict[str, Any]) -> None:\n"
        "        \"\"\"Cache the authoritative regime snapshot from the RegimeEngine.\n"
        "\n"
        "        The RegimeManager publishes REGIME_UPDATED_EVENT with a RegimeSnapshot\n"
        "        dict. We cache it here so feature vectors can fall back to the real\n"
        "        market regime instead of defaulting to UNKNOWN when the chain snapshot\n"
        "        does not carry its own regime. This is a pure projection of the\n"
        "        authoritative engine output (no regime computation in Layer 4).\n"
        "        \"\"\"\n"
        "        if not isinstance(payload, dict):\n"
        "            return\n"
        "        regime = payload.get(\"regime\") or payload.get(\"market_regime\")\n"
        "        if regime:\n"
        "            self.latest_regime = dict(payload)\n"
        "\n"
        "    def process_tick(self, payload: dict[str, Any]) -> dict[str, Any] | None:\n"
    )
    source = _replace(source, old_method_anchor, new_method)

    # 3) Fall back to latest_regime when chain snapshot lacks regime metadata.
    old_regime = (
        "        market_regime = chain_snapshot.get(\"market_regime\") or self.latest_regime or {}\n"
        "        regime_label = market_regime.get(\"trend\", market_regime.get(\"regime\", \"UNKNOWN\")) if isinstance(market_regime, dict) else \"UNKNOWN\"\n"
        "        volatility_regime = market_regime.get(\"volatility\", chain_snapshot.get(\"expiry_state\", \"NORMAL\")) if isinstance(market_regime, dict) else chain_snapshot.get(\"expiry_state\", \"NORMAL\")\n"
    )
    new_regime = (
        "        # Use the authoritative regime snapshot when the chain snapshot does\n"
        "        # not carry its own regime. latest_regime is populated from the\n"
        "        # REGIME_UPDATED_EVENT published by the RegimeManager (single owner).\n"
        "        market_regime = chain_snapshot.get(\"market_regime\") or self.latest_regime or {}\n"
        "        if isinstance(market_regime, dict) and market_regime.get(\"regime\"):\n"
        "            regime_label = market_regime.get(\"regime\", \"UNKNOWN\")\n"
        "        else:\n"
        "            regime_label = market_regime.get(\"trend\", market_regime.get(\"regime\", \"UNKNOWN\")) if isinstance(market_regime, dict) else \"UNKNOWN\"\n"
        "        if isinstance(market_regime, dict) and market_regime.get(\"volatility_regime\"):\n"
        "            volatility_regime = market_regime.get(\"volatility_regime\")\n"
        "        else:\n"
        "            volatility_regime = market_regime.get(\"volatility\", chain_snapshot.get(\"expiry_state\", \"NORMAL\")) if isinstance(market_regime, dict) else chain_snapshot.get(\"expiry_state\", \"NORMAL\")\n"
    )
    source = _replace(source, old_regime, new_regime)

    FILE.write_text(source, encoding="utf-8")
    print("feature_service.py wired to authoritative regime data.")

    # 4) Subscribe the FeatureManager to REGIME_UPDATED_EVENT so it routes the
    #    authoritative regime snapshot into feature_service.process_regime().
    FM = pathlib.Path(__file__).resolve().parents[1] / "backend_v2" / "layer4_features" / "feature_manager.py"
    fm_source = FM.read_text(encoding="utf-8").replace("\r\n", "\n")

    old_sub = (
        "        def _option_chain_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:\n"
        "            return self._handle_event(\"OPTION_CHAIN_UPDATED_EVENT\", payload, **kwargs)\n"
        "\n"
        "        self.bus.subscribe(\"TICK_UPDATE_EVENT\", _tick_cb)\n"
        "        self.bus.subscribe(\"OPTION_CHAIN_UPDATED_EVENT\", _option_chain_cb)\n"
        "        self._subscription_count = 2\n"
    )
    new_sub = (
        "        def _option_chain_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:\n"
        "            return self._handle_event(\"OPTION_CHAIN_UPDATED_EVENT\", payload, **kwargs)\n"
        "\n"
        "        def _regime_cb(payload: dict[str, Any] | None = None, **kwargs: Any) -> None:\n"
        "            return self._handle_event(\"REGIME_UPDATED_EVENT\", payload, **kwargs)\n"
        "\n"
        "        self.bus.subscribe(\"TICK_UPDATE_EVENT\", _tick_cb)\n"
        "        self.bus.subscribe(\"OPTION_CHAIN_UPDATED_EVENT\", _option_chain_cb)\n"
        "        self.bus.subscribe(\"REGIME_UPDATED_EVENT\", _regime_cb)\n"
        "        self._subscription_count = 3\n"
    )
    if old_sub not in fm_source:
        if "REGIME_UPDATED_EVENT" not in fm_source:
            raise RuntimeError("feature_manager subscription pattern not found")
    else:
        fm_source = fm_source.replace(old_sub, new_sub, 1)
        FM.write_text(fm_source, encoding="utf-8")
        print("feature_manager.py subscribed to REGIME_UPDATED_EVENT.")


if __name__ == "__main__":
    main()
