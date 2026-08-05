from __future__ import annotations

import time
from dataclasses import dataclass, field


@dataclass
class RuntimeState:
    boot_time: float | None = None
    runtime_mode: str = "NOT_STARTED"
    market_status: str = "NOT_STARTED"
    scheduler_status: str = "NOT_STARTED"
    heartbeat_status: str = "NOT_STARTED"
    overall_health: str = "NOT_STARTED"
    last_updated: float = field(default_factory=time.time)

    def touch(self) -> None:
        self.last_updated = time.time()
