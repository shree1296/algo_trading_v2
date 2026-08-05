"""
Script to find and remove debug logs (e.g., `DEBUG: KITE_API_KEY`) from Python files.

Usage:
    python remove_debug_logs.py [--dry-run] [--pattern "DEBUG: KITE_API_KEY"]

Options:
    --dry-run: Only show files and lines to be modified (no changes made).
    --pattern: Custom regex pattern to search for (default: "DEBUG: KITE_API_KEY").
"""

import os
import re
import argparse
import sys
from pathlib import Path

# Default pattern to search for
DEFAULT_PATTERN = r"DEBUG:\s*KITE_API_KEY"

def find_and_remove_debug_logs(
    root_dir: str = "backend",
    pattern: str = DEFAULT_PATTERN,
    dry_run: bool = False,
) -> None:
    """
    Search for and remove debug logs matching the given pattern.

    Args:
        root_dir: Directory to search (default: "backend").
        pattern: Regex pattern to match debug logs.
        dry_run: If True, only print findings without modifying files.
    """
    root_path = Path(root_dir)
    if not root_path.exists():
        print(f"Error: Directory '{root_dir}' does not exist.")
        return

    # Compile the regex pattern
    regex = re.compile(pattern)
    files_to_modify = []

    # Search for matching lines in Python files
    for py_file in root_path.rglob("*.py"):
        with open(py_file, "r", encoding="utf-8") as f:
            lines = f.readlines()

        matches = []
        for line_num, line in enumerate(lines, start=1):
            if regex.search(line):
                matches.append((line_num, line.strip()))

        if matches:
            files_to_modify.append((py_file, matches))

    # Print findings
    if not files_to_modify:
        print(f"No debug logs matching '{pattern}' found in {root_dir}/")
        return

    print(f"Found {len(files_to_modify)} file(s) with debug logs matching '{pattern}':\n")
    for file_path, matches in files_to_modify:
        print(f"📄 File: {file_path}")
        for line_num, line in matches:
            print(f"   Line {line_num}: {line}")
        print()

    # Confirm before modifying
    if dry_run:
        print("🔍 Dry run: No files were modified.")
        return

    confirm = input("⚠️  Do you want to remove/comment out these lines? (y/n): ").strip().lower()
    if confirm != "y":
        print("❌ Aborted. No files were modified.")
        return

    # Remove or comment out the lines
    for file_path, matches in files_to_modify:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # Backup the original file
        backup_path = file_path.with_suffix(".py.bak")
        with open(backup_path, "w", encoding="utf-8") as f:
            f.writelines(lines)

        # Modify the file
        modified = False
        for line_num, _ in matches:
            # Convert to 0-based index
            idx = line_num - 1
            if idx < len(lines):
                # Comment out the line
                if not lines[idx].strip().startswith("#"):
                    lines[idx] = f"# {lines[idx]}"
                    modified = True

        if modified:
            with open(file_path, "w", encoding="utf-8") as f:
                f.writelines(lines)
            print(f"✅ Modified: {file_path} (backup: {backup_path})")
        else:
            print(f"⚠️  No changes made to: {file_path}")

    print("\n🎉 Done! Debug logs have been commented out.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Find and remove debug logs (e.g., `DEBUG: KITE_API_KEY`) from Python files."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only show files and lines to be modified (no changes made).",
    )
    parser.add_argument(
        "--pattern",
        type=str,
        default=DEFAULT_PATTERN,
        help="Regex pattern to search for (default: 'DEBUG: KITE_API_KEY').",
    )
    parser.add_argument(
        "--dir",
        type=str,
        default="backend",
        help="Directory to search (default: 'backend').",
    )
    args = parser.parse_args()

    find_and_remove_debug_logs(
        root_dir=args.dir,
        pattern=args.pattern,
        dry_run=args.dry_run,
    )