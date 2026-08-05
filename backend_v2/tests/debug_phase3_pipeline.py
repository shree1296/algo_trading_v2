import sys
from pathlib import Path

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import requests
import json
import importlib


print("=" * 100)
print("PHASE 3 PIPELINE ROOT CAUSE ANALYZER")
print("=" * 100)


# -------------------------------------------------------
# Helper
# -------------------------------------------------------

def safe_call(title, func):
    print("\n" + "=" * 80)
    print(title)
    print("=" * 80)
    try:
        return func()
    except Exception as e:
        print("ERROR:", e)
        return None


# -------------------------------------------------------
# 1. API CHECK
# -------------------------------------------------------

def api_check():
    url = "http://127.0.0.1:8000/api/v1/dashboard/analytics"

    r = requests.get(url, timeout=10)

    print("HTTP:", r.status_code)

    try:
        payload = r.json()
    except Exception:
        print(r.text)
        return

    print(json.dumps(payload, indent=4))


safe_call("1. DASHBOARD API", api_check)


# -------------------------------------------------------
# 2. Outcome Repository
# -------------------------------------------------------

def outcome_repo():
    module = importlib.import_module(
        "backend_v2.storage.outcome_repository"
    )

    repo = module.OutcomeRepository()

    outcomes = repo.list_outcomes()

    print("Repository object:", id(repo))
    print("Outcome Count:", len(outcomes))

    if outcomes:
        print("Latest Outcome")
        print(json.dumps(outcomes[-1], indent=4))
    else:
        print("NO OUTCOMES FOUND")


safe_call("2. OUTCOME REPOSITORY", outcome_repo)


# -------------------------------------------------------
# 3. Prediction Repository
# -------------------------------------------------------

def prediction_repo():

    module = importlib.import_module(
        "backend_v2.storage.prediction_repository"
    )

    repo = module.PredictionRepository()

    all_predictions = repo.get_all()

    print("Prediction Count:", len(all_predictions))

    waiting = repo.get_waiting_predictions()
    evaluated = repo.get_evaluated_predictions()
    learned = repo.get_learned_predictions()

    print("Waiting:", len(waiting))
    print("Evaluated:", len(evaluated))
    print("Learned:", len(learned))

    if evaluated:
        print(json.dumps(evaluated[-1], indent=4))


safe_call("3. PREDICTION REPOSITORY", prediction_repo)


# -------------------------------------------------------
# 4. Analytics Repository
# -------------------------------------------------------

def analytics_repo():

    module = importlib.import_module(
        "backend_v2.storage.analytics_repository"
    )

    repo = module.AnalyticsRepository()

    perf = repo.list("PERFORMANCE_METRICS")

    print("Performance Records:", len(perf))

    if perf:
        print(json.dumps(perf[-1], indent=4))
    else:
        print("NO PERFORMANCE METRICS")


safe_call("4. ANALYTICS REPOSITORY", analytics_repo)


# -------------------------------------------------------
# 5. Performance Engine
# -------------------------------------------------------

def performance_engine():

    outcome_module = importlib.import_module(
        "backend_v2.storage.outcome_repository"
    )

    perf_module = importlib.import_module(
        "backend_v2.layer11_analytics.performance_engine"
    )

    repo = outcome_module.OutcomeRepository()

    outcomes = repo.list_outcomes()

    engine = perf_module.PerformanceEngine()

    result = engine.evaluate(outcomes)

    print(json.dumps(result, indent=4))


safe_call("5. PERFORMANCE ENGINE", performance_engine)


# -------------------------------------------------------
# 6. Analytics Manager
# -------------------------------------------------------

def analytics_manager():

    analytics_module = importlib.import_module(
        "backend_v2.layer11_analytics.analytics_manager"
    )

    outcome_module = importlib.import_module(
        "backend_v2.storage.outcome_repository"
    )

    analytics_repo_module = importlib.import_module(
        "backend_v2.storage.analytics_repository"
    )

    outcome_repo = outcome_module.OutcomeRepository()

    analytics_repo = analytics_repo_module.AnalyticsRepository()

    manager = analytics_module.AnalyticsManager(
        repository=analytics_repo,
        outcome_repository=outcome_repo,
    )

    print("Outcome Repo ID :", id(outcome_repo))
    print("Manager Repo ID :", id(manager.outcome_repository))

    dashboard = manager.get_latest_dashboard()

    print(json.dumps(dashboard, indent=4))


safe_call("6. ANALYTICS MANAGER", analytics_manager)


# -------------------------------------------------------
# 7. Duplicate Route Check
# -------------------------------------------------------

def route_check():

    import requests

    data = requests.get(
        "http://127.0.0.1:8000/openapi.json"
    ).json()

    paths = data.get("paths", {})

    analytics_paths = [
        p for p in paths.keys()
        if "dashboard/analytics" in p
    ]

    print("Analytics Endpoints")

    for p in analytics_paths:
        print(" ", p)

    print()

    print("Count:", len(analytics_paths))


safe_call("7. ROUTES", route_check)


print("\n" + "=" * 100)
print("INTERPRETATION")
print("=" * 100)

print("""
If:

Outcome Count = 0
-----------------
Layer10 is never saving outcomes.

Evaluated = 0
-------------
OutcomeEvaluator is not evaluating predictions.

Performance Records = 0
-----------------------
AnalyticsManager never persists PERFORMANCE_METRICS.

Performance Engine returns metrics but API still returns zeros
--------------------------------------------------------------
AnalyticsManager is not using PerformanceEngine.

Outcome Repo IDs differ
-----------------------
Dependency Injection problem.

Multiple dashboard/analytics routes
-----------------------------------
Duplicate routing still exists.
""")