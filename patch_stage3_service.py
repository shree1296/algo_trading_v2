"""Stage 3 patch: FeatureEngineeringService computes chain aggregate once per chain."""
import io

path = "backend_v2/layer4_features/feature_service.py"
with io.open(path, "r", encoding="utf-8") as f:
    src = f.read()

# 1. Add import for ChainAggregator
old_import = "from .feature_engine import FeatureEngine"
new_import = "from .feature_engine import FeatureEngine\nfrom .chain_aggregate import ChainAggregator"
assert src.count(old_import) == 1, "import anchor not found"
src = src.replace(old_import, new_import)

# 2. In build_feature_vectors, compute chain aggregate before iterating contracts.
old_build = (
    "    def build_feature_vectors(self, chain_snapshot: dict[str, Any]) -> list[dict[str, Any]]:\n"
    "        strikes = chain_snapshot.get(\"strikes\") or chain_snapshot.get(\"chain\") or []\n"
    "        if not strikes:\n"
    "            return []\n"
    "        market_data = {"
)
new_build = (
    "    def build_feature_vectors(self, chain_snapshot: dict[str, Any]) -> list[dict[str, Any]]:\n"
    "        strikes = chain_snapshot.get(\"strikes\") or chain_snapshot.get(\"chain\") or []\n"
    "        if not strikes:\n"
    "            return []\n"
    "        # ---- Stage 3: Chain-level aggregate (computed ONCE per chain) ----\n"
    "        _chain_spot = chain_snapshot.get(\"spot\", 0.0)\n"
    "        _chain_market_data = {\n"
    '            "spot": _chain_spot,\n'
    '            "pcr": chain_snapshot.get("pcr"),\n'
    '            "max_pain": chain_snapshot.get("max_pain"),\n'
    '            "vix": chain_snapshot.get("vix"),\n'
    '            "spread": chain_snapshot.get("spread"),\n'
    '            "iv_proxy": chain_snapshot.get("iv_proxy"),\n'
    "        }\n"
    "        chain_aggregate = ChainAggregator.compute(strikes, _chain_market_data, _chain_spot)\n"
    "        # ----------------------------------------------------------------\n"
    "        market_data = {"
)
assert src.count(old_build) == 1, "build_feature_vectors anchor not found"
src = src.replace(old_build, new_build)

# 3. Pass chain_aggregate to build_feature_vector inside _build_contract_vector.
old_call = (
    "        feature_vector = self.feature_engine.build_feature_vector(\n"
    "            option_symbol,\n"
    "            [strike_row],\n"
    "            {\n"
    "                **market_data,"
)
new_call = (
    "        feature_vector = self.feature_engine.build_feature_vector(\n"
    "            option_symbol,\n"
    "            [strike_row],\n"
    "            {\n"
    "                **market_data,"
)
# Insert chain_aggregate=chain_aggregate before regime_data closing paren.
# Find the call: ...regime_data}, )
old_call_end = (
    "            },\n"
    "            {\"market_regime\": regime_label, \"volatility_regime\": volatility_regime},\n"
    "        )"
)
new_call_end = (
    "            },\n"
    "            {\"market_regime\": regime_label, \"volatility_regime\": volatility_regime},\n"
    "            chain_aggregate=chain_aggregate,\n"
    "        )"
)
assert src.count(old_call_end) == 1, "build_feature_vector call end anchor not found"
src = src.replace(old_call_end, new_call_end)

with io.open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(src)

compile(src, path, "exec")
print("[OK] feature_service.py patched for Stage 3 chain aggregation; syntax valid")
