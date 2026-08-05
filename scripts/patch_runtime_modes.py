"""Phase B — Apply runtime-mode gating to backend.

Patches:
  1. config.py      — add RUNTIME_MODE property
  2. lifecycle.py   — gate layer initialization by runtime mode
  3. application.py — gate backtest/replay/learning_service in LIVE_TRADING
  4. scheduler_runtime.py — gate shadow jobs in LIVE_TRADING
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def patch_config() -> bool:
    path = ROOT / "backend_v2" / "config.py"
    text = path.read_text(encoding="utf-8")
    if "RUNTIME_MODE" in text:
        print("[config.py] already patched")
        return False

    insertion = '''
    @property
    def RUNTIME_MODE(self) -> str:
        value = os.getenv("RUNTIME_MODE", "LIVE_TRADING").strip().upper()
        valid = {"LIVE_TRADING", "POST_MARKET", "RESEARCH", "BACKTEST", "MAINTENANCE"}
        if value not in valid:
            print(f"WARNING: RUNTIME_MODE={value} is invalid. Falling back to LIVE_TRADING.")
            return "LIVE_TRADING"
        return value

'''
    # Insert before the closing of the class (after MARKET_MODE property and before KITE_API_KEY check)
    anchor = "    if KITE_API_KEY is None:"
    if anchor not in text:
        print("[config.py] anchor not found")
        return False
    text = text.replace(anchor, insertion + anchor)
    path.write_text(text, encoding="utf-8")
    print("[config.py] patched RUNTIME_MODE property")
    return True


def patch_lifecycle() -> bool:
    path = ROOT / "backend_v2" / "core" / "lifecycle.py"
    text = path.read_text(encoding="utf-8")
    if "runtime_mode" in text and "_is_layer_enabled" in text:
        print("[lifecycle.py] already patched")
        return False

    # Add import at top
    import_anchor = "from .logger import get_logger"
    if import_anchor in text and "runtime_mode" not in text.split("\n")[0:20]:
        text = text.replace(
            import_anchor,
            import_anchor + "\nfrom .runtime_mode import is_layer_enabled, is_live_trading, get_runtime_mode, runtime_mode_metadata",
        )

    # Add helper method after _update_health_component
    helper = '''
    def _is_layer_enabled(self, layer_id: str) -> bool:
        """Return whether a layer is enabled in the current runtime mode."""
        from .runtime_mode import layer_id_to_name
        layer_name = layer_id_to_name(layer_id)
        return is_layer_enabled(layer_name)

    def _layer_gate(self, layer_id: str) -> bool:
        """Return True if a layer should be initialized in the current runtime mode."""
        if not is_layer_enabled(layer_id_to_name(layer_id)):
            from .runtime_mode import get_runtime_mode
            logger.info(
                "Runtime mode %s: layer %s disabled (skipping initialization)",
                get_runtime_mode(),
                layer_id,
            )
            return False
        return True

    def is_live_trading_mode(self) -> bool:
        return is_live_trading()

    def get_runtime_mode_name(self) -> str:
        return get_runtime_mode()

    def runtime_mode_report(self) -> dict:
        return runtime_mode_metadata()
'''
    # insert before `def _update_health_component`
    anchor = "    def _update_health_component(self, name: str, status: str) -> None:"
    if anchor not in text:
        print("[lifecycle.py] _update_health_component anchor not found")
        return False
    text = text.replace(anchor, helper + "\n" + anchor)

    path.write_text(text, encoding="utf-8")
    print("[lifecycle.py] patched layer gate helpers")
    return True


def patch_application() -> bool:
    path = ROOT / "backend_v2" / "core" / "application.py"
    text = path.read_text(encoding="utf-8")
    if "is_live_trading" in text and "runtime_mode" in text:
        print("[application.py] already patched")
        return False

    # Gate backtest/replay runtime init
    anchor = "        lifecycle_manager.initialize_backtest_runtime()\n        lifecycle_manager.initialize_replay_runtime()"
    if anchor in text:
        replacement = (
            "        # Runtime-mode gating: backtest/replay are NOT initialized in LIVE_TRADING.\n"
            "        from backend_v2.core.runtime_mode import is_live_trading\n"
            "        if not is_live_trading():\n"
            "            lifecycle_manager.initialize_backtest_runtime()\n"
            "            lifecycle_manager.initialize_replay_runtime()\n"
            "        else:\n"
            "            logger.info('LIVE_TRADING mode: skipping backtest/replay runtime initialization')\n"
        )
        text = text.replace(anchor, replacement)
    else:
        print("[application.py] backtest/replay anchor not found")

    # Gate learning_service start in LIVE_TRADING
    anchor2 = "        # Start LearningService — projects learning pipeline events into\n"
    if anchor2 in text:
        replacement2 = (
            "        # Start LearningService — projects learning pipeline events into\n"
            "        # the AI Learning page read-model (subscribes to EventBus).\n"
            "        # Runtime-mode gating: skipped in LIVE_TRADING (learning is a POST_MARKET/RESEARCH activity).\n"
            "        from backend_v2.core.runtime_mode import is_live_trading\n"
            "        if not is_live_trading():\n"
            "            learning_service.start()\n"
        )
        # Replace the existing two lines: comment + comment + learning_service.start()
        old_block = (
            "        # Start LearningService — projects learning pipeline events into\n"
            "        # the AI Learning page read-model (subscribes to EventBus).\n"
            "        learning_service.start()\n"
        )
        if old_block in text:
            text = text.replace(old_block, replacement2)
        else:
            print("[application.py] learning_service block not found")
    else:
        print("[application.py] learning_service anchor not found")

    # Gate learning_service.stop in finally
    old_stop = "        learning_service.stop()"
    if old_stop in text:
        text = text.replace(
            old_stop,
            "        from backend_v2.core.runtime_mode import is_live_trading\n"
            "        if not is_live_trading():\n"
            "            learning_service.stop()\n",
        )

    path.write_text(text, encoding="utf-8")
    print("[application.py] patched runtime-mode gating")
    return True


def patch_scheduler_runtime() -> bool:
    path = ROOT / "backend_v2" / "layer2_runtime" / "scheduler_runtime.py"
    text = path.read_text(encoding="utf-8")
    if "is_scheduler_job_enabled" in text:
        print("[scheduler_runtime.py] already patched")
        return False

    # Wrap each shadow job registration in a runtime-mode gate.
    # We'll restructure register_jobs to gate shadow jobs.
    old_start = "    def register_jobs(self) -> None:\n        if self._registered or self.scheduler is None:\n            return\n\n"
    if old_start not in text:
        print("[scheduler_runtime.py] register_jobs start not found")
        return False

    # Build the gated registration: register core jobs always, shadow jobs only if enabled.
    # Simplest: after the core jobs, wrap shadow registration with a check.
    # We'll replace the whole register_jobs body up to the shadow jobs.
    # Core jobs are: market_open, prediction_cycle, option_chain_refresh, feature_refresh,
    # scanner_cycle, probability_cycle, signal_cycle, risk_cycle, execution_cycle,
    # portfolio_refresh, capital_refresh, monitoring_refresh, market_snapshot, market_close, end_of_day
    # Shadow jobs: shadow_prediction_creation, shadow_evaluation, shadow_learning_queue,
    # shadow_daily_report, shadow_research_queue, shadow_promotion_queue, shadow_monitoring_queue

    import_anchor = "from typing import Any"
    if import_anchor in text:
        text = text.replace(
            import_anchor,
            import_anchor + "\nfrom backend_v2.core.runtime_mode import is_scheduler_job_enabled, get_runtime_mode",
        )

    # Replace the shadow job registrations with gated versions.
    shadow_regs = [
        "        self.scheduler.register_job(\"shadow_prediction_creation\", self.run_shadow_prediction_creation, depends_on=[\"prediction_cycle\"])",
        "        self.scheduler.register_job(\"shadow_evaluation\", self.run_shadow_evaluation, depends_on=[\"shadow_prediction_creation\"])",
        "        self.scheduler.register_job(\"shadow_learning_queue\", self.run_shadow_learning_queue, depends_on=[\"shadow_evaluation\"])",
        "        self.scheduler.register_job(\"shadow_daily_report\", self.run_shadow_daily_report, depends_on=[\"shadow_learning_queue\"])",
        "        self.scheduler.register_job(\"shadow_research_queue\", self.run_shadow_research_queue, depends_on=[\"shadow_daily_report\"])",
        "        self.scheduler.register_job(\"shadow_promotion_queue\", self.run_shadow_promotion_queue, depends_on=[\"shadow_research_queue\"])",
        "        self.scheduler.register_job(\"shadow_monitoring_queue\", self.run_shadow_monitoring_queue, depends_on=[\"shadow_promotion_queue\"])",
    ]
    for reg in shadow_regs:
        if reg in text:
            # Extract job name
            m = re.search(r'register_job\("([^"]+)"', reg)
            job_name = m.group(1)
            gated = (
                f"        if is_scheduler_job_enabled(\"{job_name}\"):\n"
                f"            self.scheduler.register_job(\"{job_name}\", self.run_{job_name}, depends_on=[\"{job_name.replace('shadow_', '')}\"])\n"
            )
            text = text.replace(reg, gated.rstrip("\n"))
        else:
            print(f"[scheduler_runtime.py] shadow reg not found: {reg[:60]}...")

    path.write_text(text, encoding="utf-8")
    print("[scheduler_runtime.py] patched shadow job gating")
    return True


if __name__ == "__main__":
    results = []
    results.append(patch_config())
    results.append(patch_lifecycle())
    results.append(patch_application())
    results.append(patch_scheduler_runtime())
    print("\n=== PATCH RESULTS ===")
    for name, changed in zip(
        ["config", "lifecycle", "application", "scheduler_runtime"], results
    ):
        print(f"  {name}: {'patched' if changed else 'no change'}")
    print("Done.")
