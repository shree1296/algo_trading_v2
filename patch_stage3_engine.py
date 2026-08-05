"""Stage 3 patch: make FeatureEngine consume a precomputed chain_aggregate."""
import io
import re

path = "backend_v2/layer4_features/feature_engine.py"
with io.open(path, "r", encoding="utf-8") as f:
    src = f.read()

# 1. Import ChainAggregator
old_import = "from .market_state_store import state_store"
new_import = "from .market_state_store import state_store\nfrom .chain_aggregate import ChainAggregator"
assert src.count(old_import) == 1, "import anchor not found"
src = src.replace(old_import, new_import)

# 2. Signature + chain_aggregate param
old_sig = (
    "    def build_feature_vector(symbol: str, chain: list[dict[str, Any]], "
    "market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None) -> dict[str, Any]:"
)
new_sig = (
    "    def build_feature_vector(symbol: str, chain: list[dict[str, Any]], "
    "market_data: dict[str, Any] | None, regime_data: dict[str, Any] | None, "
    "chain_aggregate: dict[str, Any] | None = None) -> dict[str, Any]:"
)
assert src.count(old_sig) == 1, "signature anchor not found"
src = src.replace(old_sig, new_sig)

# 3. Insert aggregate resolution before the feature_state line.
anchor_line = "        feature_state, history_depth, history_ready, warmup_progress = FeatureEngine._determine_feature_state()"
assert src.count(anchor_line) == 1, "feature_state anchor not found"
agg_block_lines = list("""
        # ---- Chain-level aggregate (computed once, shared across contracts) ----
        if chain_aggregate is None:
            chain_aggregate = ChainAggregator.compute(chain, market_data, spot_value).get("chain_aggregate")
        else:
            chain_aggregate = chain_aggregate.get("chain_aggregate") if isinstance(chain_aggregate, dict) and "chain_aggregate" in chain_aggregate else chain_aggregate
        chain_aggregate = FeatureEngine._safe_dict(chain_aggregate)
""".splitlines(keepends=True))
agg_block = "".join(agg_block_lines)
src = src.replace(anchor_line, agg_block + anchor_line, 1)

# 4. Replace core feature computation block.
old_core = (
    "        # ---- Core features (single-pass reuse) ----\n"
    "        flow = FeatureEngine._compute_flow_features(chain, spot_value)\n"
    "        momentum = FeatureEngine._compute_momentum_features(spot_value)\n"
    "        technicals = FeatureEngine._compute_technicals(spot_value)          # may return None for indicators\n"
    "        market = FeatureEngine._compute_market_features(market_data, regime_data)\n"
    "        oi_features = FeatureEngine._compute_oi_features(chain, market_data)  # volume_acceleration removed\n"
    "        atm = FeatureEngine._compute_atm_concentration(chain, spot_value)\n"
    "        pcr_features = FeatureEngine._compute_pcr_features(market_data)\n"
    "        greek_features = FeatureEngine._compute_greek_features(chain, spot_value)\n"
    "        volatility_features = FeatureEngine._compute_volatility_features(market_data, technicals, chain)\n"
    "        state_features = FeatureEngine._compute_state_features(\n"
    "            spot_value, max_pain, market_data, atm.get(\"atm_concentration_raw\", 0.0)\n"
    "        )"
)
new_core = (
    "        # ---- Core features ----\n"
    "        # Contract/regime-level features are always computed locally.\n"
    "        momentum = FeatureEngine._compute_momentum_features(spot_value)\n"
    "        technicals = FeatureEngine._compute_technicals(spot_value)          # may return None for indicators\n"
    "        market = FeatureEngine._compute_market_features(market_data, regime_data)\n"
    "        pcr_features = FeatureEngine._compute_pcr_features(market_data)\n"
    "        # Chain-level features: use the shared aggregate when present.\n"
    "        if chain_aggregate:\n"
    '            oi_features = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "total_oi", "delta_oi", "oi_change_pct", "long_oi_pct",\n'
    '                "short_oi_pct", "oi_imbalance", "oi_strength",\n'
    "            ))\n"
    '            atm = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "atm_concentration", "atm_concentration_raw",\n'
    '                "atm_concentration_normalized", "atm_concentration_available",\n'
    "            ))\n"
    '            greek_features = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "delta", "gamma", "theta", "vega", "gamma_k",\n'
    '                "gamma_proxy", "gamma_exposure_pct", "delta_bias", "gamma_bias",\n'
    "            ))\n"
    '            volatility_features = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "iv_proxy", "iv_rank", "volatility_pct", "iv_state",\n'
    '                "avg_ce_iv", "avg_pe_iv", "avg_atm_iv", "avg_otm_iv",\n'
    "            ))\n"
    '            flow = FeatureEngine._subdict(chain_aggregate, (\n'
    '                "oi_buildup", "long_buildup", "short_buildup",\n'
    '                "long_unwinding", "short_covering", "flow_oi_total",\n'
    "            ))\n"
    '            spread_pct = chain_aggregate.get("spread_pct", 0.0)\n'
    '            volatility_features["spread_pct"] = spread_pct\n'
    '            volatility_features["volume_shock"] = (\n'
    '                1.0 if market_data.get("volatility_regime") == "HIGH" else 0.0\n'
    "            )\n"
    "            state_features = FeatureEngine._compute_state_features(\n"
    '                spot_value, max_pain, market_data, atm.get("atm_concentration_raw", 0.0)\n'
    "            )\n"
    "        else:\n"
    "            flow = FeatureEngine._compute_flow_features(chain, spot_value)\n"
    "            oi_features = FeatureEngine._compute_oi_features(chain, market_data)\n"
    "            atm = FeatureEngine._compute_atm_concentration(chain, spot_value)\n"
    "            greek_features = FeatureEngine._compute_greek_features(chain, spot_value)\n"
    "            volatility_features = FeatureEngine._compute_volatility_features(market_data, technicals, chain)\n"
    "            state_features = FeatureEngine._compute_state_features(\n"
    '                spot_value, max_pain, market_data, atm.get("atm_concentration_raw", 0.0)\n'
    "            )"
)
assert src.count(old_core) == 1, "core block anchor not found"
src = src.replace(old_core, new_core)

# 5. Add _subdict helper after _safe_dict.
old_safe = (
    "    @staticmethod\n"
    "    def _safe_dict(value: dict[str, Any] | None) -> dict[str, Any]:\n"
    "        return value if isinstance(value, dict) else {}"
)
new_safe = (
    "    @staticmethod\n"
    "    def _safe_dict(value: dict[str, Any] | None) -> dict[str, Any]:\n"
    "        return value if isinstance(value, dict) else {}\n"
    "\n"
    "    @staticmethod\n"
    "    def _subdict(source: dict[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:\n"
    '        """Extract a subset of keys from a chain aggregate dict."""\n'
    "        return {k: source.get(k) for k in keys}"
)
assert src.count(old_safe) == 1, "safe_dict anchor not found"
src = src.replace(old_safe, new_safe)

with io.open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(src)

compile(src, path, "exec")
print("[OK] feature_engine.py patched for Stage 3 chain aggregation; syntax valid")
