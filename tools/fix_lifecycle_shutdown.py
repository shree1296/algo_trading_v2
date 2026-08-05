"""Wire EventBus.begin_shutdown() into the lifecycle shutdown sequence."""

import pathlib

FILE = pathlib.Path(__file__).resolve().parents[1] / "backend_v2" / "core" / "lifecycle.py"


def _replace(source: str, old: str, new: str) -> str:
    if old not in source:
        raise RuntimeError(f"Pattern not found:\n{old[:300]}")
    return source.replace(old, new, 1)


def main() -> None:
    source = FILE.read_text(encoding="utf-8").replace("\r\n", "\n")

    # Call begin_shutdown() on the event bus BEFORE clearing subscribers so
    # no new events are accepted and pending tasks are cancelled+drained.
    old = (
        "        event_bus = self.service_registry.get(\"event_bus\")\n"
        "        if event_bus:\n"
        "            try:\n"
        "                if hasattr(event_bus, \"clear\"):\n"
        "                    event_bus.clear()\n"
    )
    new = (
        "        event_bus = self.service_registry.get(\"event_bus\")\n"
        "        if event_bus:\n"
        "            try:\n"
        "                # Graceful shutdown: stop accepting new events, cancel\n"
        "                # pending subscriber tasks, and drop returning to_thread\n"
        "                # callbacks before the executor is destroyed.\n"
        "                if hasattr(event_bus, \"begin_shutdown\"):\n"
        "                    event_bus.begin_shutdown()\n"
        "                if hasattr(event_bus, \"clear\"):\n"
        "                    event_bus.clear()\n"
    )
    source = _replace(source, old, new)

    FILE.write_text(source, encoding="utf-8")
    print("lifecycle.py shutdown wired to begin_shutdown().")


if __name__ == "__main__":
    main()
