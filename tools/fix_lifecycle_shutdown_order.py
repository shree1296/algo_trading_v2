"""Fix lifecycle.py shutdown ordering.

Root cause: `shutdown()` in lifecycle.py checks
`hasattr(event_bus, "shutdown")` in Phase 1, but the EventBus class only
exposes `begin_shutdown()` (no `shutdown()` method). Therefore the Phase 1
"stop accepting new events / cancel tasks" is silently skipped, and runtime
services are stopped with the event bus STILL accepting events. Background
callbacks can then attempt to schedule work on a dying executor, producing

    RuntimeError: cannot schedule new futures after interpreter shutdown

Fix: call `begin_shutdown()` in Phase 1 (before any service is stopped) so
the event bus refuses new publishes and cancels pending tasks first.
"""

import pathlib

FILE = (
    pathlib.Path(__file__).resolve().parents[1]
    / "backend_v2"
    / "core"
    / "lifecycle.py"
)


def main() -> None:
    source = FILE.read_text(encoding="utf-8").replace("\r\n", "\n")

    old = (
        "        event_bus = self.service_registry.get(\"event_bus\")\n"
        "        if event_bus is not None and hasattr(event_bus, \"shutdown\"):\n"
        "            try:\n"
        "                logger.info(\"Stopping EventBus (refusing new events, cancelling tasks)...\")\n"
        "                await event_bus.shutdown()\n"
        "                logger.info(\"✅ EventBus stopped\")\n"
        "            except Exception as exc:\n"
        "                logger.error(f\"Error stopping EventBus: {exc}\")\n"
    )
    new = (
        "        event_bus = self.service_registry.get(\"event_bus\")\n"
        "        if event_bus is not None and hasattr(event_bus, \"begin_shutdown\"):\n"
        "            try:\n"
        "                logger.info(\"Stopping EventBus (refusing new events, cancelling tasks)...\")\n"
        "                event_bus.begin_shutdown()\n"
        "                logger.info(\"✅ EventBus stopped\")\n"
        "            except Exception as exc:\n"
        "                logger.error(f\"Error stopping EventBus: {exc}\")\n"
    )
    if old not in source:
        raise RuntimeError("Phase 1 shutdown block not found")
    source = source.replace(old, new, 1)

    FILE.write_text(source, encoding="utf-8")
    print("lifecycle.py Phase 1 shutdown fixed to call begin_shutdown().")


if __name__ == "__main__":
    main()
