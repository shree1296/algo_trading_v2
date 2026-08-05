import sys
from pathlib import Path

# --------------------------------------------------
# Add project root
# --------------------------------------------------

ROOT = Path(__file__).resolve().parents[2]

if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

print("=" * 100)
print("PHASE 3 DATAFLOW DEBUGGER")
print("=" * 100)

# --------------------------------------------------
# Container
# --------------------------------------------------

from backend_v2.core.dependencies import get_container
from backend_v2.core.lifecycle import LifecycleManager

# Ensure the DependencyContainer is bootstrapped for this debug run.
lm = LifecycleManager()
lm.bootstrap()
container = get_container()

print("\nContainer")
print("-" * 60)

for service in [
    "analytics_manager",
    "analytics_repository",
    "outcome_repository",
    "prediction_repository",
    "outcome_manager",
]:
    obj = container.resolve(service)

    print(f"{service:25} -> {type(obj).__name__ if obj else 'NOT REGISTERED'}")

# --------------------------------------------------
# Outcome Repository
# --------------------------------------------------

print("\nOutcome Repository")
print("-" * 60)

repo = container.resolve("outcome_repository")

if repo:

    outcomes = repo.list_outcomes()

    print("Outcome count :", len(outcomes))

    if outcomes:

        print("\nLatest Outcome")

        print(outcomes[-1])

# --------------------------------------------------
# Prediction Repository
# --------------------------------------------------

print("\nPrediction Repository")
print("-" * 60)

pred_repo = container.resolve("prediction_repository")

if pred_repo:

    preds = pred_repo.get_all()

    print("Prediction count :", len(preds))

    if preds:

        print("\nLatest Prediction")

        print(preds[-1])

# --------------------------------------------------
# Analytics Manager
# --------------------------------------------------

print("\nAnalytics Manager")
print("-" * 60)

manager = container.resolve("analytics_manager")

print("Outcome repository injected :",
      manager.outcome_repository is not None)

if manager.outcome_repository:

    print(
        "Injected outcome count :",
        len(manager.outcome_repository.list_outcomes())
    )

dashboard = manager.get_latest_dashboard()

print("\nDashboard")

print(dashboard)

# --------------------------------------------------
# Performance Engine
# --------------------------------------------------

print("\nPerformance Engine")
print("-" * 60)

engine = manager.performance_engine

if manager.outcome_repository:

    result = engine.evaluate(manager.outcome_repository.list_outcomes())

    print(result)

print("\nDone.")