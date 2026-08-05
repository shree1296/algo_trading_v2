# tools/root_cause_validator_sys_exit.py

from pathlib import Path

print("\n=== VALIDATOR sys.exit USAGE ===\n")

for file in Path("backend/tests").rglob("*.py"):

    text = file.read_text(encoding="utf-8", errors="ignore")

    if "sys.exit(" in text:

        print(file)