from backend_v2.layer16_explainability.explainability_engine import ExplainabilityEngine
import backend_v2.core.dependencies as dependencies

# Missing backend owner fallback
for name, value in [
    ("get_strategy_engine", lambda: (_ for _ in ()).throw(RuntimeError("missing"))),
    ("get_pattern_discovery", lambda: (_ for _ in ()).throw(RuntimeError("missing"))),
    ("get_market_context", lambda: (_ for _ in ()).throw(RuntimeError("missing"))),
    ("get_learning_manager", lambda: (_ for _ in ()).throw(RuntimeError("missing"))),
]:
    setattr(dependencies, name, value)

engine = ExplainabilityEngine()
engine.confidence_explainer.explain = lambda payload: {}
reasoning = engine.get_current_reasoning({"action": "BUY_CALL", "probability": 82.0, "confidence": 79.0, "risk": "PASS", "institutionalReasons": [], "state": "ACTIVE"})
assert reasoning["pattern"] == "Not Available"
assert reasoning["regime"] == "Not Available"
assert reasoning["recommendation"] == "Not Available"
assert reasoning["historical_accuracy"] == "Not Available"
assert reasoning["strategy_statistics"] == "Not Available"
assert reasoning["confidence_drivers"] == ["Not Available"]

class FakeStrategyEngine:
    def get_current_strategy(self):
        return {"name": "Momentum Breakout", "statistics": {"win_rate": 0.62, "sample_size": 41}}

    def get_recommendation(self, decision):
        return {"recommendation": "Hold for pullback"}

class FakePatternDiscovery:
    def detect(self, payload):
        return {"pattern": "Bull Flag"}

class FakeMarketContext:
    def get_regime(self):
        return {"regime": "Bullish"}

class FakeLearningManager:
    def get_accuracy_metrics(self):
        return {"overall_accuracy": 0.74}

dependencies.get_strategy_engine = lambda: FakeStrategyEngine()
dependencies.get_pattern_discovery = lambda: FakePatternDiscovery()
dependencies.get_market_context = lambda: FakeMarketContext()
dependencies.get_learning_manager = lambda: FakeLearningManager()
reasoning = engine.get_current_reasoning({"action": "BUY_CALL", "probability": 84.0, "confidence": 81.0, "risk": "PASS", "institutionalReasons": [], "state": "ACTIVE"})
assert reasoning["strategy"] == "Momentum Breakout"
assert reasoning["pattern"] == "Bull Flag"
assert reasoning["regime"] == "Bullish"
assert reasoning["recommendation"] == "Hold for pullback"
assert reasoning["historical_accuracy"] == 0.74
assert reasoning["strategy_statistics"] == {"win_rate": 0.62, "sample_size": 41}
print("explainability_engine_assertions=passed")
