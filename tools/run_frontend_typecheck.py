"""Run a clean frontend TypeScript build and capture output to a report file."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(".").resolve()
FRONTEND = ROOT / "frontend"
REPORT = ROOT / "FRONTEND_TYPECHECK_REPORT.txt"


def main() -> int:
    print("Running clean TypeScript build (tsc -b --force) in frontend/ ...")
# Use the local TypeScript binary directly to avoid PATH/npx resolution issues.
    tsc_bin = FRONTEND / "node_modules" / ".bin" / "tsc.cmd"
    if not tsc_bin.exists():
        print(f"FATAL: Cannot find {tsc_bin}")
        return 2
    result = subprocess.run(
        [str(tsc_bin), "-b", "--force"],
        cwd=str(FRONTEND),
        capture_output=True,
        text=True,
    )
    stdout = result.stdout or ""
    stderr = result.stderr or ""
    combined = stdout + stderr
    lines = combined.splitlines()

    # Filter only real TS errors (skip progress noise)
    errors = [ln for ln in lines if "error TS" in ln or "error:" in ln]

    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("=== FRONTEND TYPECHECK REPORT ===\n")
        f.write(f"exit code: {result.returncode}\n")
        f.write(f"stdout lines: {len(stdout.splitlines())}\n")
        f.write(f"stderr lines: {len(stderr.splitlines())}\n")
        f.write("\n--- ERROR LINES ---\n")
        if errors:
            for ln in errors:
                f.write(ln + "\n")
        else:
            f.write("(none)\n")
        f.write("\n--- FULL STDOUT (tail 200) ---\n")
        for ln in stdout.splitlines()[-200:]:
            f.write(ln + "\n")
        f.write("\n--- FULL STDERR (tail 200) ---\n")
        for ln in stderr.splitlines()[-200:]:
            f.write(ln + "\n")

    print(f"\nReport written to {REPORT}")
    print(f"Exit code: {result.returncode}")
    print(f"TS errors: {len(errors)}")
    if errors:
        for ln in errors:
            print("  " + ln)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())

