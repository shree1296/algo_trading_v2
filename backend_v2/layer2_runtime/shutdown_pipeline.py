from __future__ import annotations
import logging

from backend_v2.core.dependency_container import DependencyContainer


logger = logging.getLogger(__name__)
class ShutdownPipeline:
    """Orchestrate the Layer 2 shutdown sequence."""

    def __init__(self, container: DependencyContainer) -> None:
        self.container = container
        self.sequence = [
            "scheduler",
            "heartbeat",
            "market_feed",
            "subscription_manager",
            "client_websocket",
            "market_cache",
            "event_bus",
        ]

    def run(self) -> None:
        for name in self.sequence:
            service = self.container.resolve(name)
            if service is None:
                continue
            self._stop_service(service)

    def _stop_service(self, service: object) -> None:
        for method in ("cancel_all", "stop", "pause", "disconnect", "shutdown"):
            if hasattr(service, method):
                try:
                    getattr(service, method)()
                except Exception:
                    logger.exception("P3-1: suppressed exception in shutdown_pipeline.py:35 function=<module>")
