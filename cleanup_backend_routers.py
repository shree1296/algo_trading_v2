"""
Delete dead legacy-cockpit HTTP routers + exclusively-owned code.

Deletes only the confirmed dead HTTP router files and the
option-analytics projection service that is exclusively used by the
deleted option_analytics_router.

KEEPS shared services referenced by preserved core engines:
  - bot_log_service.py, bot_log_events.py (used by risk/capital/monitoring)
  - shadow_dashboard_service.py (used by launch.py, runtime_observability)
  - signal_mapper.py (used by websocket_compat.py)

Usage: python cleanup_backend_routers.py
"""

import os

BACKEND = "backend_v2"

DEAD_FILES = [
    "api/bot_log_router.py",
    "api/signal_router.py",
    "api/shadow_dashboard_router.py",
    "api/option_analytics_router.py",
    "api/debug_winning_edge_router.py",
    "api/ai_reasoning_router.py",
    "services/option_analytics_projection_service.py",
]


def main() -> None:
    removed = []
    missing = []

    for rel in DEAD_FILES:
        path = os.path.join(BACKEND, rel)
        if os.path.isfile(path):
            os.remove(path)
            removed.append(path)
        else:
            missing.append(path)

    print("=== REMOVED ===")
    for p in removed:
        print(p)
    print("\n=== MISSING (already absent) ===")
    for p in missing:
        print(p)

    print("\nDone.")


if __name__ == "__main__":
    main()
