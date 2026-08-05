from pathlib import Path

PROJECT_ROOT = Path(".")   # Run from project root

SEARCH_TERMS = [
    "websocket",
    "database",
    "shadow_dashboard",
    "dashboard",
    "runtime",
    "monitor",
    "health",
    "status",
]

print("=" * 100)
print("SEARCHING FOR PHASE 4 FILES")
print("=" * 100)

matches = []

for file in PROJECT_ROOT.rglob("*.py"):
    name = file.name.lower()

    if any(term in name for term in SEARCH_TERMS):
        matches.append(file)

matches = sorted(matches)

if not matches:
    print("No matching files found.")
else:
    for file in matches:
        print(file)

print()
print("=" * 100)
print("SEARCH COMPLETE")
print("=" * 100)