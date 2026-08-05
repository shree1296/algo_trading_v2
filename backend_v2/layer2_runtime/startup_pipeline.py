from __future__ import annotations

from backend_v2.core.dependency_container import DependencyContainer


class StartupPipeline:
    """Orchestrate the Layer 2 startup sequence."""

    def __init__(self, container: DependencyContainer) -> None:
        self.container = container
        self.steps = [
            "Layer0",
            "Layer1",
            "Runtime Ready",
            "Layer3",
            "Layer4",
            "Layer5",
            "Layer6",
            "Layer7",
            "Layer8",
            "Layer9",
        ]

    def run(self) -> list[str]:
        runtime_manager = self.container.resolve("runtime_manager")
        if runtime_manager:
            runtime_manager.initialize()
        return self.steps

    def get_steps(self) -> list[str]:
        return list(self.steps)
