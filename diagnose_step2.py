from pathlib import Path

PROJECT_ROOT = r"C:\Users\Romala\algo_trading_v2"

SKIP_DIRS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    ".idea",
    ".vscode",
    "node_modules",
    "dist",
    "build",
}

OUTPUT = "project_files.txt"

project = Path(PROJECT_ROOT)

with open(OUTPUT, "w", encoding="utf-8") as out:
    for f in sorted(project.rglob("*.py")):
        if any(part in SKIP_DIRS for part in f.parts):
            continue

        out.write(str(f.relative_to(project)) + "\n")

print("Done:", OUTPUT)