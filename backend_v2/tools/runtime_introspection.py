"""
Find AnalyticsService wiring.

Run:

python backend_v2/tools/find_analytics_service.py
"""

from pathlib import Path
import ast

ROOT = Path("backend_v2")

SEARCH = [
    "class AnalyticsService",
    "def get_dashboard_analytics",
    "analytics_service =",
    "AnalyticsService(",
    "get_analytics_service",
    "get_dashboard_summary",
    "get_dashboard_analytics(",
    "Depends(get_analytics_service)",
]

print("=" * 100)
print("ANALYTICS SERVICE DISCOVERY")
print("=" * 100)

for py in ROOT.rglob("*.py"):

    try:
        text = py.read_text(encoding="utf8")
    except Exception:
        continue

    matches = []

    for keyword in SEARCH:
        if keyword in text:
            matches.append(keyword)

    if matches:
        print(f"\n{py}")

        for m in matches:
            print(f"   ✓ {m}")

print("\n")
print("=" * 100)
print("CLASS / METHOD DETAILS")
print("=" * 100)

for py in ROOT.rglob("*.py"):

    try:
        tree = ast.parse(py.read_text(encoding="utf8"))
    except Exception:
        continue

    for node in tree.body:

        if isinstance(node, ast.ClassDef):

            if node.name == "AnalyticsService":

                print("\nFILE:", py)
                print("CLASS:", node.name)

                methods = []

                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        methods.append(item.name)

                print("\nMethods:")

                for m in methods:
                    print("   ", m)

print("\n")
print("=" * 100)
print("DEPENDENCY PROVIDERS")
print("=" * 100)

for py in ROOT.rglob("*.py"):

    try:
        text = py.read_text(encoding="utf8")
    except Exception:
        continue

    if "def get_analytics_service" in text:

        print("\n", py)

        for i, line in enumerate(text.splitlines(), start=1):

            if "def get_analytics_service" in line:

                print(f"\nLine {i}")

                for j in range(i - 2, min(i + 15, len(text.splitlines()))):

                    print(f"{j+1:4d}: {text.splitlines()[j]}")

print("\n")
print("=" * 100)
print("CALL SITES")
print("=" * 100)

for py in ROOT.rglob("*.py"):

    try:
        text = py.read_text(encoding="utf8")
    except Exception:
        continue

    if ".get_dashboard_analytics(" in text:

        print(py)

print("\n")
print("=" * 100)
print("DONE")
print("=" * 100)