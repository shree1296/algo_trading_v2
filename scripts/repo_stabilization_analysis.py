"""
Repository Stabilization Analysis Script
=========================================
Gathers data needed to plan Phase 1 (Repository Stabilization) of the
MASTER IMPLEMENTATION PLAN:

  1. Line counts for all Python/TS files (identify >800 line files)
  2. Duplicate implementations (from reports/phase1_repository_audit/duplicates.json)
  3. Root-level debug/fix/tmp scripts (candidates for dead code removal)
  4. .bak files (deprecated module markers)
  5. phase1_patches presence (Phase 1 rollback artifacts)
  6. Git status summary

Run:  python scripts/repo_stabilization_analysis.py
"""

from __future__ import annotations

import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
THRESHOLD_LINES = 800

# Directories to skip (vendored, build output, git, caches)
SKIP_DIRS = {
    ".git",
    "node_modules",
    ".pytest_cache",
    "logs",
    "debug_reports",
    "reports",
    "dist",
    "build",
    "__pycache__",
    ".vscode",
    ".agents",
    "storage",
}

LARGE_FILE_EXTS = {".py", ".ts", ".tsx", ".js", ".jsx"}

ROOT_DEBUG_PREFIXES = (
    "debug_",
    "diag_",
    "diagnose_",
    "fix_",
    "patch_",
    "tmp_",
    "cert_probe",
    "test_",
    "refine_",
    "rewrite_",
    "remove_",
    "revert_",
    "verify_",
    "monitor_",
    "lookup_",
    "inspect_",
    "generate_",
    "restart_",
    "apply_ui",
    "analyze_",
    "cleanup_",
    "commit_all",
    "execution_engine",
    "launch",
    "live_event_loop",
    "mi_complete_backend_wiring",
    "patch_lifecycle",
    "patch_stage3",
    "phase1_repository_verifier",
    "phase2_root_cause_verifier",
    "repo_stabilization_audit",
    "search",
    "scripts_patch_stage2",
    "single_test",
)


def collect_files(root: Path) -> list[Path]:
    """Return all files under root, skipping SKIP_DIRS."""
    result: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(root):
        # Prune skip dirs in-place
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            result.append(Path(dirpath) / name)
    return result


def line_count(path: Path) -> int:
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            return sum(1 for _ in fh)
    except OSError:
        return -1


def summarize_large_files(files: list[Path]) -> list[tuple[int, Path]]:
    large = []
    for p in files:
        if p.suffix in LARGE_FILE_EXTS:
            n = line_count(p)
            if n >= THRESHOLD_LINES:
                large.append((n, p))
    large.sort(reverse=True)
    return large


def summarize_duplicates() -> None:
    dup_path = REPO_ROOT / "reports/phase1_repository_audit/duplicates.json"
    print("=" * 90)
    print("DUPLICATE IMPLEMENTATIONS (reports/phase1_repository_audit/duplicates.json)")
    print("=" * 90)
    if not dup_path.exists():
        print("  duplicates.json not found")
        return
    data = json.loads(dup_path.read_text(encoding="utf-8"))
    for category, mapping in data.items():
        if not isinstance(mapping, dict):
            continue
        real_dups = 0
        for name, paths in mapping.items():
            # Filter out phase1_patches (rollback archive) - those are intentional
            active = [p for p in paths if "phase1_patches" not in p]
            if len(active) >= 2:
                real_dups += 1
                print(f"\n  [{category}] {name}")
                for p in active:
                    print(f"      - {p}")
        if real_dups == 0:
            print(f"\n  [{category}] (none active)")
    print()


def summarize_root_scripts() -> None:
    print("=" * 90)
    print("ROOT-LEVEL SCRIPTS (candidates for consolidation / archive)")
    print("=" * 90)
    root = REPO_ROOT
    all_files = sorted(root.iterdir())
    debug_like = []
    for p in all_files:
        if p.is_file() and p.suffix == ".py":
            if p.name.startswith(ROOT_DEBUG_PREFIXES):
                debug_like.append(p)
    print(f"  Total root .py files: {len([p for p in all_files if p.is_file() and p.suffix == '.py'])}")
    print(f"  Debug/fix/tmp/test-like root scripts: {len(debug_like)}")
    for p in debug_like:
        n = line_count(p)
        print(f"      {n:6d} lines  {p.name}")
    print()


def summarize_backup_files(files: list[Path]) -> None:
    print("=" * 90)
    print(".BAK / PATCH / SCRATCH ARTIFACTS")
    print("=" * 90)
    baks = [p for p in files if p.suffix == ".bak"]
    patches = [p for p in files if "patches" in p.parts]
    print(f"  .bak files: {len(baks)}")
    for p in baks:
        print(f"      - {p.relative_to(REPO_ROOT)}")
    print(f"\n  phase1_patches dir file count: {len(patches)}")
    print()


def summarize_git() -> None:
    print("=" * 90)
    print("GIT STATUS (summary)")
    print("=" * 90)
    try:
        res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "status", "--short"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        lines = [ln for ln in res.stdout.splitlines() if ln.strip()]
        print(f"  Changed/untracked entries: {len(lines)}")
        staged = [ln for ln in lines if ln.startswith(("M ", "A ", "D ", "R ", "C "))]
        unstaged = [ln for ln in lines if ln.startswith((" M", " D", "??"))]
        print(f"  Staged: {len(staged)}, Unstaged/untracked: {len(unstaged)}")
        # Show recent tags
        tag_res = subprocess.run(
            ["git", "-C", str(REPO_ROOT), "tag", "--sort=-creatordate"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        tags = [t for t in tag_res.stdout.splitlines() if t.strip()][:10]
        print(f"  Recent tags ({len(tags)}): {', '.join(tags) if tags else '(none)'}")
    except Exception as exc:  # noqa: BLE001
        print(f"  git status failed: {exc}")
    print()


def main() -> None:
    print("#" * 90)
    print("# REPO STABILIZATION ANALYSIS")
    print(f"# Root: {REPO_ROOT}")
    print("#" * 90)

    files = collect_files(REPO_ROOT)
    print(f"\nTotal files (excluding skips): {len(files)}")

    large = summarize_large_files(files)
    print("=" * 90)
    print(f"FILES >= {THRESHOLD_LINES} LINES (candidates for splitting)")
    print("=" * 90)
    print(f"  Count: {len(large)}")
    for n, p in large[:60]:
        rel = p.relative_to(REPO_ROOT)
        print(f"  {n:6d} lines  {rel}")
    print()

    summarize_duplicates()
    summarize_root_scripts()
    summarize_backup_files(files)
    summarize_git()

    print("#" * 90)
    print("# ANALYSIS COMPLETE")
    print("#" * 90)


if __name__ == "__main__":
    main()

