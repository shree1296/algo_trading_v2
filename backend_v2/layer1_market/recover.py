"""Recovery script to restore market_state.py from backup."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from pathlib import Path

# Paths
src = Path(__file__).resolve()
target = src.parent / "market_state.py"
backup = src.parent / "market_state.py.bak"

if backup.exists():
    data = backup.read_bytes()
    target.write_bytes(data)
    print(f"Restored from backup: {backup} -> {target}")
else:
    print("No backup found at", backup)
    print("Files in layer1_market:")
    for f in src.parent.iterdir():
        print(f"  {f.name}")
