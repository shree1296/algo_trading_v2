"""PHASE 2A — Deterministic repository audit scanner.

Scans backend_v2 + governance for every term relevant to the Phase 2A audit
objectives (EV, capital, decision, trace, state, ranking) and writes a single
structured inventory to reports/PHASE_2A_RAW_INVENTORY.txt.

This is an AUDIT-ONLY tool. It makes NO code changes.
"""
from __future__ import annotations

import os
import re
import json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TARGETS = ["backend_v2", "governance", "core"]

EV_PATTERNS = [
    r"expected_value", r"expectedValue", r"expected_value_score",
    r"expectedValueScore", r"ev_score", r"evScore", r"compute_ev",
    r"calculate_ev", r"win_probability", r"winProbability", r"p_win",
    r"reward_risk", r"risk_reward", r"rr_ratio", r"probability\s*\*\s*(reward|payoff|profit)",
    r"(reward|payoff|profit)\s*\*\s*probability", r"expected_return", r"expected_profit",
    r"average_win", r"averageWin", r"average_loss", r"averageLoss",
]
CAPITAL_PATTERNS = [
    r"position_size", r"positionSize", r"capital_required", r"capitalRequired",
    r"lot_size", r"lotSize", r"capital_percent", r"capitalPercent",
    r"recommended_capital", r"recommendedCapital", r"capital_efficiency",
    r"capitalEfficiency", r"portfolio_exposure", r"allocate", r"position_size",
    r"qty", r"quantity", r"capital_deployed", r"capital_allocated",
    r"max_exposure", r"maxExposure", r"available_capital", r"availableCapital",
    r"allocated_capital", r"allocatedCapital", r"risk_budget", r"riskBudget",
    r"kelly", r"max_per_trade", r"total_capital",
]
DECISION_PATTERNS = [
    r"\bdecision\b", r"decision_state", r"decisionState", r"decision_score",
    r"decisionScore", r"final_signal", r"finalSignal", r"recommendation",
    r"decision_trace", r"decisionTrace", r"\baccept\b", r"\breject\b",
    r"\bwatch\b", r"\bwait\b", r"scale_in", r"scale_out", r"no_trade",
    r"buy_call", r"buy_put", r"\bACCEPT\b", r"\bREJECT\b", r"\bWATCH\b",
    r"\bWAIT\b", r"\bEXIT\b", r"\bPARTIAL\b",
]
TRACE_PATTERNS = [
    r"decision_trace", r"decisionTrace", r"decision_context", r"decisionContext",
    r"model_version", r"modelVersion", r"\btrace\b", r"reasoning", r"explain",
    r"prediction_trace", r"market_context", r"marketContext",
]
STATE_PATTERNS = [
    r"self\._allocated_count", r"self\._rejected_count", r"self\.previous",
    r"self\.last_plan", r"self\.internal_portfolio", r"self\.cached",
    r"self\.previous_plan", r"self\._state\s*=", r"self\._records",
    r"self\._by_opportunity",
]


def scan_file(path: str) -> dict[str, list[str]]:
    """Return matched patterns per category for a single file."""
    try:
        with open(path, "r", encoding="utf-8", errors="ignore") as fh:
            content = fh.read()
    except OSError:
        return {}
    found: dict[str, list[str]] = {}
    for cat, pats in [
        ("EV", EV_PATTERNS), ("CAPITAL", CAPITAL_PATTERNS),
        ("DECISION", DECISION_PATTERNS), ("TRACE", TRACE_PATTERNS),
        ("STATE", STATE_PATTERNS),
    ]:
        matches: set[str] = set()
        for p in pats:
            try:
                if re.search(p, content, re.IGNORECASE):
                    matches.add(p)
            except re.error:
                continue
        if matches:
            found[cat] = sorted(matches)
    return found


def main() -> None:
    inventory: dict[str, dict[str, list[str]]] = {}
    for target in TARGETS:
        base = os.path.join(ROOT, target)
        if not os.path.isdir(base):
            continue
        for dirpath, _dirnames, filenames in os.walk(base):
            if "tests" in dirpath.split(os.sep):
                continue
            for fn in filenames:
                if not fn.endswith(".py"):
                    continue
                full = os.path.join(dirpath, fn)
                rel = os.path.relpath(full, ROOT)
                res = scan_file(full)
                if res:
                    inventory[rel.replace(os.sep, "/")] = res

    # Also scan test files only for decision-state + EV duplicate detection
    test_inventory: dict[str, dict[str, list[str]]] = {}
    base = os.path.join(ROOT, "backend_v2")
    for dirpath, _dirnames, filenames in os.walk(base):
        if "tests" not in dirpath.split(os.sep):
            continue
        for fn in filenames:
            if not fn.endswith(".py"):
                continue
            full = os.path.join(dirpath, fn)
            rel = os.path.relpath(full, ROOT)
            res = scan_file(full)
            if res:
                test_inventory[rel.replace(os.sep, "/")] = res

    report = [
        "# PHASE 2A RAW INVENTORY (auto-generated; audit-only)",
        f"Generated: {os.path.basename(__file__)}",
        "",
        "## SOURCE FILES (non-test) containing relevant patterns",
        json.dumps(inventory, indent=2, sort_keys=True),
        "",
        "## TEST FILES containing relevant patterns",
        json.dumps(test_inventory, indent=2, sort_keys=True),
        "",
    ]
    outf = os.path.join(ROOT, "reports", "PHASE_2A_RAW_INVENTORY.txt")
    os.makedirs(os.path.dirname(outf), exist_ok=True)
    with open(outf, "w", encoding="utf-8") as fh:
        fh.write("\n".join(report))
    print("WROTE", outf)
    print("source files matched:", len(inventory))
    print("test files matched:", len(test_inventory))


if __name__ == "__main__":
    main()

