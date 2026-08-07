"""Remove dead Dashboard module scaffolding (empty dirs + unused assets).

The Dashboard landing page only uses the components under Dashboard/app/components
and Dashboard/styles/dashboard.css. All other leftover directories (empty) and
unused image assets are dead scaffolding and should be removed.
"""
import os
import shutil
from pathlib import Path

DASH = Path("frontend/src/Dashboard")

# Remove unused image assets (not referenced by kept components)
ASSETS_TO_REMOVE = [
    DASH / "assets",
]

# Empty/leftover directories that are no longer referenced
EMPTY_DIRS = [
    DASH / "hooks",
    DASH / "store",
    DASH / "types",
    DASH / "providers",
    DASH / "services",
    DASH / "Components",
]

removed_dirs = []
removed_files = []

# Remove assets directory tree
for assets in ASSETS_TO_REMOVE:
    if assets.exists():
        shutil.rmtree(assets)
        removed_dirs.append(str(assets))

# Remove leftover empty directories (and any files inside them)
for d in EMPTY_DIRS:
    if d.exists():
        for f in d.rglob("*"):
            if f.is_file():
                f.unlink()
                removed_files.append(str(f))
        shutil.rmtree(d)
        removed_dirs.append(str(d))

# Remove any remaining empty directories under Dashboard (except app/components, styles)
for d in sorted(DASH.rglob("*")):
    if d.is_dir() and d != DASH and d.parent != DASH / "app":
        # Only remove if empty
        try:
            if not any(d.iterdir()):
                d.rmdir()
                removed_dirs.append(str(d))
        except OSError:
            pass

print("=== REMOVED DIRS ===")
for d in removed_dirs:
    print(f"  {d}")
print("\n=== REMOVED FILES ===")
for f in removed_files:
    print(f"  {f}")

# Final structure check
print("\n=== FINAL Dashboard STRUCTURE ===")
for p in sorted(DASH.rglob("*")):
    print(f"  {p.relative_to(DASH)}")
