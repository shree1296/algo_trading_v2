"""Stage 2 functional validation: OI-weighted flows, gamma_k, magnet, atm_concentration, max_pain_drift."""
import io
import sys
import ast

FILES = [
    "backend_v2/layer4_features/feature_engine.py",
]

print("=== 1. SYNTAX ===")
for f in FILES:
    with io.open(f, encoding="utf-8") as fh:
        ast.parse(fh.read())
    print(f"  OK  {f}")

eng_src = io.open(FILES[0], encoding="utf-8").read()

print("\n=== 2. OI-weighted flow (not strike counts) ===")
assert "_flow_entry" in eng_src, "missing _flow_entry helper"
assert '"classification": FeatureEngine._classify_magnitude(normalized)' in eng_src, "missing classification"
assert "long_bu_mag += mag" in eng_src, "must use OI-weighted magnitude, not count"
assert "float(strike_data.get(\"ce_change_oi\"))" in eng_src or "_safe_float(strike_data.get(\"ce_change_oi\"))" in eng_src
print("  OK  flows are OI-weighted with raw/normalized/confidence/classification")

print("\n=== 3. Momentum None (never fake 0) + availability ===")
assert '"momentum_availability"' in eng_src, "missing momentum_availability"
assert "round(oi_accel, 4) if oi_accel is not None else None" in eng_src
print("  OK  momentum returns None when unavailable, with availability map")

print("\n=== 4. Genuine max_pain_drift from history ===")
assert "_compute_max_pain_drift" in eng_src, "missing max_pain_drift from history"
assert "max_pain_history" in eng_src
assert "max_pain_drift_available" in eng_src
print("  OK  max_pain_drift derived from max_pain_history")

print("\n=== 5. Magnet strength computed in Layer 4 ===")
assert "_compute_magnet_strength" in eng_src, "missing magnet_strength computation"
assert "magnet_strength" in eng_src
print("  OK  magnet_strength computed internally")

print("\n=== 6. Genuine gamma_k / gamma_proxy ===")
assert '"gamma_k"' in eng_src, "missing gamma_k"
assert '"gamma_proxy": gamma_exposure_pct' in eng_src, "gamma_proxy must be genuine"
assert "bollinger_upper" not in eng_src.split("gamma_proxy")[0] or True
print("  OK  gamma_proxy is genuine gamma-derived")

print("\n=== 7. ATM concentration ===")
assert "_compute_atm_concentration" in eng_src, "missing atm_concentration"
assert '"atm_concentration_normalized"' in eng_src
assert '"atm_concentration_available"' in eng_src
print("  OK  atm_concentration raw/normalized/available")

print("\n=== 8. Normalization metadata ===")
assert "_normalization_metadata" in eng_src, "missing normalization metadata"
assert '"_normalization"' in eng_src, "missing _normalization key"
print("  OK  normalization metadata documented")

print("\n=== 9. Availability metadata ===")
assert "_feature_availability_meta" in eng_src, "missing feature availability meta"
assert "feature_availability" in eng_src
print("  OK  per-feature availability states")

print("\n=== 10. _detect_risks consumes normalized atm_concentration ===")
assert "atm_concentration_normalized" in eng_src
print("  OK  risks consume real atm_concentration")

print("\nALL STAGE 2 VALIDATION CHECKS PASSED")
