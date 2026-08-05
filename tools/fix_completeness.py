"""Fix Layer 4 completeness / data-availability tracking.

Root cause: `calculate_completeness` counts every feature equal to 0 as
"missing". Many features are legitimately 0 because their source data is
unavailable during warm-up (history) or because the broker/market does not
provide IV/greeks for the contract. This drives completeness to ~37% and
causes `feature_completeness_low` -> `FEATURE_VECTOR_INVALID`, which blocks
the whole downstream pipeline.

Fix (no fake values): make the engine track which feature groups actually had
valid source data (availability), and compute completeness from that. A
feature is only "present" when its source was available. When history / IV /
greeks become available, availability rises and completeness follows.

This is a targeted, line-based patch applied programmatically to avoid the
edit_file indentation-stripping problem.
"""

import pathlib

FILE = (
    pathlib.Path(__file__).resolve().parents[1]
    / "backend_v2"
    / "layer4_features"
    / "feature_engine.py"
)


def _replace(source: str, old: str, new: str) -> str:
    if old not in source:
        raise RuntimeError(f"Pattern not found:\n{old[:300]}")
    return source.replace(old, new, 1)


def main() -> None:
    source = FILE.read_text(encoding="utf-8").replace("\r\n", "\n")

    # 1) Insert availability tracking right before the max_pain_distance_pct
    #    assignment inside build_feature_vector.
    anchor = (
        "        vector[\"max_pain_distance_pct\"] = "
        "FeatureEngine._compute_max_pain_distance_pct(spot_value, max_pain)"
    )
    if anchor not in source:
        raise RuntimeError("build_feature_vector anchor not found")
    availability_init = (
        "        # Track data availability for accurate completeness scoring.\n"
        "        # A feature is 'present' only when its source data was available.\n"
        "        vector[\"_availability\"] = {\n"
        "            \"flow\": len(chain) > 0,\n"
        "            \"momentum\": len(state_store.close_history) >= 5,\n"
        "            \"technicals\": len(state_store.close_history) >= 2,\n"
        "            \"atr\": len(state_store.high_history) >= 2 and len(state_store.low_history) >= 2,\n"
        "            \"macd\": len(state_store.close_history) >= 2,\n"
        "            \"market\": bool(market_data.get(\"pcr\") is not None or market_data.get(\"flow_bias\")),\n"
        "            \"oi\": any(FeatureEngine._get_contract(r, s).get(\"oi\") for r in chain for s in (\"ce\", \"pe\")),\n"
        "            \"pcr\": market_data.get(\"pcr\") is not None,\n"
        "            \"greeks\": any(FeatureEngine._get_contract(r, s).get(\"delta\") is not None for r in chain for s in (\"ce\", \"pe\")),\n"
        "            \"iv\": (market_data.get(\"iv_proxy\") or market_data.get(\"vix\")) is not None,\n"
        "            \"state\": True,\n"
        "            \"ltp\": market_data.get(\"ltp\") is not None,\n"
        "        }\n"
    )
    source = source.replace(anchor, availability_init + anchor, 1)

    # 2) Replace calculate_completeness with an availability-aware version.
    old_method = (
        "    @staticmethod\n"
        "    def calculate_completeness(vector: dict[str, Any]) -> float:\n"
        "        exclude = {\"completeness_score\", \"regime\", \"trend_regime\", \"volatility_regime\", \"flow_bias\", \"timestamp\", \"feature_explanation\"}\n"
        "        numeric_features = [value for key, value in vector.items() if key not in exclude and isinstance(value, (int, float))]\n"
        "        if not numeric_features:\n"
        "            return 0.0\n"
        "        populated = sum(1 for value in numeric_features if value is not None and value != 0)\n"
        "        return round((populated / len(numeric_features)) * 100, 2)\n"
    )
    new_method = (
        "    @staticmethod\n"
        "    def calculate_completeness(vector: dict[str, Any]) -> float:\n"
        "        \"\"\"Compute completeness from actual data availability.\n"
        "\n"
        "        Instead of treating every zero-valued feature as missing (which\n"
        "        penalizes legitimate warm-up and zero-value features), this uses\n"
        "        the '_availability' map recorded during build_feature_vector().\n"
        "        A feature group is 'present' when its source data was available.\n"
        "        \"\"\"\n"
        "        availability = vector.get(\"_availability\")\n"
        "        if not isinstance(availability, dict):\n"
        "            return 0.0\n"
        "        present = sum(1 for v in availability.values() if v)\n"
        "        total = len(availability)\n"
        "        return round((present / total) * 100, 2) if total else 0.0\n"
    )
    source = _replace(source, old_method, new_method)

    # 3) Drop the internal availability map before returning the vector so
    #    downstream layers and serialization are unaffected.
    old_return = (
        "        vector[\"completeness_score\"] = FeatureEngine.calculate_completeness(vector)\n"
        "        return vector\n"
    )
    new_return = (
        "        vector[\"completeness_score\"] = FeatureEngine.calculate_completeness(vector)\n"
        "        # Drop the internal availability map before returning the vector so\n"
        "        # downstream layers and serialization are unaffected.\n"
        "        vector.pop(\"_availability\", None)\n"
        "        return vector\n"
    )
    source = _replace(source, old_return, new_return)

    FILE.write_text(source, encoding="utf-8")
    print("calculate_completeness patched successfully.")


if __name__ == "__main__":
    main()
