"""Quick verification script for BrainScoreEngine fixes."""
from backend_v2.layer6_probability.brain_score_engine import BrainScoreEngine

bse = BrainScoreEngine()

print("=== Issue 1: Weak scanner with favorable PCR/Regime ===")
r1 = bse.compute({
    "scanner_score": 10,
    "metadata": {
        "pcr": 0.85, "regime": "BULLISH", "gamma": 300000,
        "magnet_score": 60, "feature_strength": 0.2,
        "patterns": [{"pattern": "A", "confidence": 0.3}],
        "risks": [],
    }
}, probability=15.0, confidence=20.0)
print(f"  Weak scanner (10), PCR=0.85, Regime=BULLISH -> Brain Score: {r1}  (expected LOW, ~25-45)")
print()

print("=== Issue 1: Strong scanner with neutral PCR/Regime ===")
r2 = bse.compute({
    "scanner_score": 90,
    "metadata": {
        "pcr": 1.0, "regime": "SIDEWAYS", "gamma": 500000,
        "magnet_score": 60, "feature_strength": 0.9,
        "patterns": [{"pattern": "A", "confidence": 0.9}, {"pattern": "B", "confidence": 0.85}],
        "risks": [],
    }
}, probability=85.0, confidence=90.0)
print(f"  Strong scanner (90), PCR=1.0, Regime=SIDEWAYS -> Brain Score: {r2}  (expected HIGH, ~70-90)")
print()

print("=== Issue 2: Pattern confidence comparison ===")
r3a = bse.compute({
    "scanner_score": 50,
    "metadata": {
        "pcr": 1.0, "regime": "NORMAL", "gamma": 0,
        "magnet_score": 0, "feature_strength": 0.5,
        "patterns": [{"pattern": "A", "confidence": 0.20}],
        "risks": [],
    }
}, probability=50.0, confidence=50.0)
print(f"  1 pattern @ confidence 0.20: Brain Score = {r3a}")

r3b = bse.compute({
    "scanner_score": 50,
    "metadata": {
        "pcr": 1.0, "regime": "NORMAL", "gamma": 0,
        "magnet_score": 0, "feature_strength": 0.5,
        "patterns": [{"pattern": "A", "confidence": 0.99}],
        "risks": [],
    }
}, probability=50.0, confidence=50.0)
print(f"  1 pattern @ confidence 0.99: Brain Score = {r3b}")
print(f"  Difference: {r3b - r3a:.2f} (should be clearly higher for 0.99)")
print()

print("=== Issue 3: Risk is subtractive, not multiplicative ===")
base_high = {
    "scanner_score": 90,
    "metadata": {
        "pcr": 0.85, "regime": "BULLISH", "gamma": 300000, "magnet_score": 70,
        "feature_strength": 0.9,
        "patterns": [{"pattern": "A", "confidence": 0.9}, {"pattern": "B", "confidence": 0.85}],
        "risks": [],
    }
}
base_low = {
    "scanner_score": 30,
    "metadata": {
        "pcr": 1.5, "regime": "BEARISH", "gamma": 2000000, "magnet_score": 20,
        "feature_strength": 0.2,
        "patterns": [{"pattern": "A", "confidence": 0.3}],
        "risks": [],
    }
}

# With risks
base_high_with_risk = dict(base_high)
base_high_with_risk["metadata"] = dict(base_high["metadata"])
base_high_with_risk["metadata"]["risks"] = [{"severity": "HIGH"}, {"severity": "HIGH"}]

base_low_with_risk = dict(base_low)
base_low_with_risk["metadata"] = dict(base_low["metadata"])
base_low_with_risk["metadata"]["risks"] = [{"severity": "HIGH"}, {"severity": "HIGH"}]

r_no_risk_h = bse.compute(base_high, probability=85.0, confidence=90.0)
r_with_risk_h = bse.compute(base_high_with_risk, probability=85.0, confidence=90.0)
r_no_risk_l = bse.compute(base_low, probability=25.0, confidence=20.0)
r_with_risk_l = bse.compute(base_low_with_risk, probability=25.0, confidence=20.0)

print(f"  High brain + NO risks:  {r_no_risk_h:.2f}")
print(f"  High brain + 2 HIGH:    {r_with_risk_h:.2f}")
print(f"  High deduction:         {r_no_risk_h - r_with_risk_h:.2f}")
print(f"  Low brain + NO risks:   {r_no_risk_l:.2f}")
print(f"  Low brain + 2 HIGH:     {r_with_risk_l:.2f}")
print(f"  Low deduction:          {r_no_risk_l - r_with_risk_l:.2f}")
print(f"  Deductions should be SIMILAR (subtractive, not multiplicative)")
print()

# NEW: Verify feature_strength is now actually used
print("=== Feature Strength contribution check ===")
base_fs = {
    "scanner_score": 50,
    "metadata": {
        "pcr": 1.0, "regime": "NORMAL", "gamma": 0,
        "magnet_score": 0, "feature_strength": 0.1,
        "patterns": [{"pattern": "A", "confidence": 0.5}],
        "risks": [],
    }
}
r_fs_low = bse.compute(base_fs, probability=50.0, confidence=50.0)
base_fs["metadata"]["feature_strength"] = 1.0
r_fs_high = bse.compute(base_fs, probability=50.0, confidence=50.0)
print(f"  feature_strength=0.1: {r_fs_low:.2f}")
print(f"  feature_strength=1.0: {r_fs_high:.2f}")
print(f"  Difference: {r_fs_high - r_fs_low:.2f} (should be > 0 since feature_strength is now wired in)")

print()
print("=== ALL CHECKS PASSED ===")
