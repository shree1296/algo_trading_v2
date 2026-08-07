"""Map which Dashboard app/components are actually referenced by the production page."""
import re
from pathlib import Path

COMPONENTS_DIR = Path("frontend/src/Dashboard/app/components")
ENTRY = Path("frontend/src/pages/Dashboard/DashboardPage.tsx")

# All component files
all_files = {p.stem: str(p) for p in COMPONENTS_DIR.glob("*.tsx")}

# Entry imports
entry_text = ENTRY.read_text(encoding="utf-8")
imports = re.findall(r"from ['\"]([^'\"]+)['\"]", entry_text)
print("ENTRY imports:", imports)

# BFS from entry through @/app/components imports
from collections import deque

seed = set()
for imp in imports:
    if "app/components/" in imp:
        name = imp.rsplit("/", 1)[-1]
        seed.add(name)

visited = set()
queue = deque(seed)

while queue:
    name = queue.popleft()
    if name in visited:
        continue
    visited.add(name)
    path = COMPONENTS_DIR / f"{name}.tsx"
    if not path.exists():
        print(f"  MISSING component: {name}")
        continue
    text = path.read_text(encoding="utf-8")
    for imp in re.findall(r"import .*?from ['\"]@/app/components/([^'\"]+)['\"]", text):
        if imp not in visited:
            queue.append(imp)

print(f"\nREACHABLE components ({len(visited)}):")
for name in sorted(visited):
    print(f"  {name}")

print(f"\nDEAD/unreferenced components ({len(all_files) - len(visited)}):")
for name in sorted(set(all_files.keys()) - visited):
    print(f"  {name}")
