#!/usr/bin/env python3
"""
dump_reports_to_md.py

Reads every file from:
  - reports/phase1_repository_audit/
  - reports/phase2_root_cause/

and writes them into a single Markdown file (report_dump.md) for easy inspection/analysis.
"""

import os
import sys
from pathlib import Path

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------

REPORT_DIRS = [
    Path("reports/phase1_repository_audit"),
    Path("reports/phase2_root_cause"),
]
OUTPUT_FILE = Path("report_dump.md")

# Map file extensions to Markdown code-block language tags
LANG_MAP = {
    ".json": "json",
    ".md": "markdown",
    ".txt": "text",
    ".py": "python",
    ".yml": "yaml",
    ".yaml": "yaml",
    ".toml": "toml",
    ".csv": "csv",
    ".sql": "sql",
    ".html": "html",
    ".css": "css",
    ".js": "javascript",
    ".ts": "typescript",
    ".jsx": "jsx",
    ".tsx": "tsx",
}


def get_language(filepath: Path) -> str:
    """Return the appropriate language tag based on file extension."""
    ext = filepath.suffix.lower()
    return LANG_MAP.get(ext, "text")  # fallback to plain text


def main():
    # Check that report directories exist
    missing = [d for d in REPORT_DIRS if not d.exists()]
    if missing:
        print("Error: The following report directories were not found:")
        for d in missing:
            print(f"  - {d}")
        sys.exit(1)

    print(f"Output will be written to: {OUTPUT_FILE}")

    # Open output file with UTF-8 encoding
    with open(OUTPUT_FILE, "w", encoding="utf-8") as out:
        out.write("# Full Dump of Phase 1 & Phase 2 Reports\n\n")
        out.write(f"Generated: {__import__('datetime').datetime.now().isoformat()}\n\n")

        # Process each root directory
        for root_dir in REPORT_DIRS:
            out.write(f"## Directory: `{root_dir}`\n\n")
            # Walk the directory tree
            for filepath in sorted(root_dir.rglob("*")):
                if not filepath.is_file():
                    continue
                relative = filepath.relative_to(root_dir.parent)  # keep full relative path
                out.write(f"### File: `{relative}`\n\n")
                # Read file content
                try:
                    content = filepath.read_text(encoding="utf-8")
                except Exception as e:
                    content = f"[ERROR reading file: {e}]"
                # Determine language
                lang = get_language(filepath)
                # Write as fenced code block
                out.write(f"```{lang}\n")
                out.write(content)
                if not content.endswith("\n"):
                    out.write("\n")  # ensure trailing newline
                out.write("```\n\n")

    print(f"Done. Dump written to {OUTPUT_FILE.absolute()}")


if __name__ == "__main__":
    main()