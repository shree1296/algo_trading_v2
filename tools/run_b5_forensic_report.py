#!/usr/bin/env python3

"""
PHASE 2C B5 — Forensic Report Launcher

Runs the read-only B5 forensic scanner and stores the COMPLETE
console output in a text file.

This launcher does not modify production source files.
"""

from __future__ import annotations

import contextlib
import io
import sys
from datetime import datetime
from pathlib import Path


def main() -> int:
    repo_root = Path.cwd()

    scanner_path = (
        repo_root
        / "tools"
        / "b5_find_ev_wiring_files.py"
    )

    output_path = (
        repo_root
        / "PHASE2C_B5_EV_WIRING_FORENSIC.txt"
    )

    if not scanner_path.exists():
        print(
            f"ERROR: Scanner not found:\n"
            f"  {scanner_path}"
        )
        return 1

    # Import the existing read-only scanner.
    sys.path.insert(0, str(scanner_path.parent))

    import b5_find_ev_wiring_files

    captured = io.StringIO()

    started_at = datetime.now()

    with contextlib.redirect_stdout(captured):
        exit_code = b5_find_ev_wiring_files.main()

    finished_at = datetime.now()

    scanner_output = captured.getvalue()

    header = f"""
================================================================================
PHASE 2C B5 — CANONICAL EVENGINE WIRING FORENSIC REPORT
================================================================================

Repository:
    {repo_root}

Scanner:
    {scanner_path}

Report generated:
    {finished_at.isoformat(timespec="seconds")}

Started:
    {started_at.isoformat(timespec="seconds")}

Finished:
    {finished_at.isoformat(timespec="seconds")}

Exit code:
    {exit_code}

MODE:
    READ-ONLY

PRODUCTION FILES MODIFIED:
    NONE

================================================================================
BEGIN COMPLETE FORENSIC OUTPUT
================================================================================

"""

    footer = """

================================================================================
END COMPLETE FORENSIC OUTPUT
================================================================================

IMPORTANT:
    This report is evidence only.
    Do not modify production files based solely on preliminary classifications.
    Verify the actual dependency graph before implementation.

================================================================================
"""

    complete_report = (
        header
        + scanner_output
        + footer
    )

    output_path.write_text(
        complete_report,
        encoding="utf-8",
    )

    print()
    print("=" * 70)
    print("PHASE 2C B5 FORENSIC REPORT COMPLETE")
    print("=" * 70)
    print()
    print(f"Report written to:")
    print(f"  {output_path}")
    print()
    print(f"Size: {output_path.stat().st_size:,} bytes")
    print()
    print("Production source files were NOT modified.")
    print()
    print("Next step:")
    print("Open the TXT report and provide it here for analysis.")
    print("=" * 70)

    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())