from __future__ import annotations

from typing import Any

from backend_v2.core.registry import ServiceRegistry


class ExplanationRegistry:
    """Register Layer 16 explainability services in the shared service registry."""

    def __init__(self, registry: ServiceRegistry | None = None) -> None:
        self.registry = registry or ServiceRegistry()

    def register_all(
        self,
        explanation_manager: Any,
        explainability_engine: Any,
        feature_attribution: Any,
        confidence_explainer: Any,
        prediction_trace: Any,
        decision_summary: Any,
        explanation_runtime: Any,
    ) -> None:
        self.registry.register("explanation_manager", explanation_manager)
        self.registry.register("explainability_engine", explainability_engine)
        self.registry.register("feature_attribution", feature_attribution)
        self.registry.register("confidence_explainer", confidence_explainer)
        self.registry.register("prediction_trace", prediction_trace)
        self.registry.register("decision_summary", decision_summary)
        self.registry.register("explanation_runtime", explanation_runtime)
