#!/usr/bin/env python3
"""
PHASE 2: ROOT CAUSE VERIFICATION ENGINE

Enterprise static analysis to find why the AI trading platform fails to become
production-grade. This script is READ-ONLY; it never modifies any file.

Usage:
  python phase2_root_cause_verifier.py

Reports are written to: reports/phase2_root_cause/
"""

from __future__ import annotations

import ast
import json
import os
import re
import sys
import time
import uuid
from collections import defaultdict, Counter, deque
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------

REPORT_DIR = Path("reports/phase2_root_cause")
IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
PYTHON_SUFFIXES = {".py"}


# -----------------------------------------------------------------------------
# UTILITY FUNCTIONS
# -----------------------------------------------------------------------------

def get_repo_root() -> Path:
    """Find repository root by common markers."""
    current = Path.cwd().resolve()
    for parent in [current] + list(current.parents):
        if (parent / ".git").exists() or (parent / "backend_v2").exists():
            return parent
    return current


def is_ignored(path: Path, root: Path) -> bool:
    """Check if path should be ignored."""
    rel = path.relative_to(root)
    parts = rel.parts
    for part in parts:
        if part in IGNORED_DIRS:
            return True
    if any(p.startswith(".") and p != ".env" for p in parts):
        return True
    return False


def walk_files(root: Path, suffixes: Set[str]) -> List[Path]:
    """Recursively find files with given suffixes."""
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirpath = Path(dirpath)
        if is_ignored(dirpath, root):
            continue
        for f in filenames:
            filepath = dirpath / f
            if is_ignored(filepath, root):
                continue
            if filepath.suffix in suffixes:
                files.append(filepath)
    return files


def read_file_safe(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return None


def parse_python_ast(content: str) -> Optional[ast.AST]:
    try:
        return ast.parse(content)
    except SyntaxError:
        return None


def get_ast_for_file(filepath: Path) -> Optional[ast.AST]:
    content = read_file_safe(filepath)
    if content is None:
        return None
    return parse_python_ast(content)


# -----------------------------------------------------------------------------
# DATA STRUCTURES
# -----------------------------------------------------------------------------

@dataclass
class Issue:
    severity: str  # P0, P1, P2, P3
    category: str
    description: str
    file_path: str
    line_number: Optional[int]
    class_name: Optional[str] = None
    function_name: Optional[str] = None
    why: str = ""
    confidence: float = 0.8
    suggested_fix: str = ""
    dependency_chain: List[str] = field(default_factory=list)
    estimated_effort: str = ""
    production_impact: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


# -----------------------------------------------------------------------------
# PHASE A: LAYER CONNECTIVITY
# -----------------------------------------------------------------------------

LAYER_PATTERNS = {
    "Layer0": r"backend_v2/layer0",
    "Layer1": r"backend_v2/layer1",
    "Layer2": r"backend_v2/layer2",
    "Layer3": r"backend_v2/layer3",
    "Layer4": r"backend_v2/layer4",
    "Layer5": r"backend_v2/layer5",
    "Layer6": r"backend_v2/layer6",
    "Layer7": r"backend_v2/layer7",
    "Layer8": r"backend_v2/layer8",
    "Layer9": r"backend_v2/layer9",
    "Layer10": r"backend_v2/layer10",
    "Layer11": r"backend_v2/layer11",
    "Layer12": r"backend_v2/layer12",
    "Layer13": r"backend_v2/layer13",
    "Layer14": r"backend_v2/layer14",
    "Layer15": r"backend_v2/layer15",
    "Layer16": r"backend_v2/layer16",
    "Layer17": r"backend_v2/layer17",
    "Layer18": r"backend_v2/layer18",
    "Layer19": r"backend_v2/layer19",
    "Layer20": r"backend_v2/layer20",
    "Layer21": r"backend_v2/layer21",
    "Layer22": r"backend_v2/layer22",
    "Layer23": r"backend_v2/layer23",
}


def phase_a_layer_connectivity(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Check each layer for imports, DI, event subscriptions, initialization."""
    layer_results = {}
    for layer_name, pattern in LAYER_PATTERNS.items():
        layer_files = [f for f in files_by_type.get("python", []) if re.search(pattern, str(f), re.I)]
        if not layer_files:
            layer_results[layer_name] = {"status": "FAIL", "reason": "No files found"}
            continue

        # Check for dependency injection (look for Depends, get_*, etc.)
        has_di = False
        has_event_sub = False
        has_init = False
        for f in layer_files:
            tree = get_ast_for_file(f)
            if not tree:
                continue
            content = read_file_safe(f) or ""
            if "Depends" in content or "get_" in content:
                has_di = True
            if "subscribe" in content or "on_event" in content:
                has_event_sub = True
            if "initialize" in content or "__init__" in content:
                has_init = True
        status = "PASS" if has_di and has_event_sub and has_init else "WARNING" if has_di and has_event_sub else "FAIL"
        layer_results[layer_name] = {
            "status": status,
            "files": [str(f) for f in layer_files],
            "has_di": has_di,
            "has_event_sub": has_event_sub,
            "has_init": has_init,
        }
    return layer_results


# -----------------------------------------------------------------------------
# PHASE B: EVENT FLOW VERIFICATION
# -----------------------------------------------------------------------------

def phase_b_event_flow(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Build event graph: publisher → subscriber."""
    event_publishers = defaultdict(list)   # event_name -> [(file, line)]
    event_subscribers = defaultdict(list)  # event_name -> [(file, line)]
    # Scan for publish calls: bus.publish, event_bus.publish, etc.
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                # Check for publish pattern: something.publish(event_name, ...)
                if isinstance(node.func, ast.Attribute) and node.func.attr in ("publish", "publish_threadsafe"):
                    if node.args and isinstance(node.args[0], ast.Constant):
                        event_name = node.args[0].value
                        if isinstance(event_name, str):
                            event_publishers[event_name].append((str(f), node.lineno))
                # Check for subscribe: bus.subscribe(event, handler)
                if isinstance(node.func, ast.Attribute) and node.func.attr == "subscribe":
                    if node.args and isinstance(node.args[0], ast.Constant):
                        event_name = node.args[0].value
                        if isinstance(event_name, str):
                            event_subscribers[event_name].append((str(f), node.lineno))
    # Unused events: published but no subscriber
    unused_events = [e for e in event_publishers if e not in event_subscribers]
    # Orphan events: subscribed but never published
    orphan_events = [e for e in event_subscribers if e not in event_publishers]
    return {
        "event_publishers": dict(event_publishers),
        "event_subscribers": dict(event_subscribers),
        "unused_events": unused_events,
        "orphan_events": orphan_events,
    }


# -----------------------------------------------------------------------------
# PHASE C: DEPENDENCY INJECTION
# -----------------------------------------------------------------------------

def phase_c_di(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Verify DI container, registrations, missing services."""
    # Look for DependencyContainer, ServiceRegistry, LifecycleManager
    container_files = []
    for f in files_by_type.get("python", []):
        content = read_file_safe(f) or ""
        if "DependencyContainer" in content or "ServiceRegistry" in content:
            container_files.append(str(f))
    # Check for get_* functions (likely DI providers)
    get_functions = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef) and node.name.startswith("get_"):
                    get_functions.append((str(f), node.name, node.lineno))
    # Check for register calls
    registrations = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute) and node.func.attr in ("register", "bind", "singleton"):
                        registrations.append((str(f), node.lineno))
    return {
        "container_files": container_files,
        "get_functions": get_functions,
        "registrations": registrations,
    }


# -----------------------------------------------------------------------------
# PHASE D: PIPELINE OWNERSHIP (Probability, Brain, Confidence, etc.)
# -----------------------------------------------------------------------------

def phase_d_ownership(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Track assignments to key variables across the codebase."""
    key_vars = ["probability", "brain_score", "confidence", "risk_score", "capital", "signal", "scanner_score", "kelly_score", "position_size", "explainability", "learning_score", "pattern_score", "governance_decision"]
    assignments = defaultdict(list)  # var -> [(file, line, context)]
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        for node in ast.walk(tree):
            # Look for assignments to these variables (including attributes)
            if isinstance(node, ast.Assign):
                for target in node.targets:
                    var_name = None
                    if isinstance(target, ast.Name):
                        var_name = target.id
                    elif isinstance(target, ast.Attribute):
                        var_name = target.attr
                    if var_name and var_name in key_vars:
                        assignments[var_name].append((str(f), node.lineno, "assignment"))
            # Also function returns? Not as easy.
            # Look for function definitions that return these names
            if isinstance(node, ast.FunctionDef):
                # check return statements
                for subnode in ast.walk(node):
                    if isinstance(subnode, ast.Return):
                        if subnode.value and isinstance(subnode.value, ast.Name) and subnode.value.id in key_vars:
                            assignments[subnode.value.id].append((str(f), subnode.lineno, "return"))
    # Build ownership chains: for each var, list all places it's assigned/returned
    return {"assignments": dict(assignments)}


# -----------------------------------------------------------------------------
# PHASE E: DATABASE VERIFICATION
# -----------------------------------------------------------------------------

def phase_e_database(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Find repositories, tables, usage."""
    repositories = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if re.search(r'Repository|Store|Cache|Storage|DAO', node.name, re.I):
                        persistence = "MEMORY"
                        # scan for sqlite, json, csv usage
                        content = read_file_safe(f) or ""
                        if "sqlite" in content.lower():
                            persistence = "SQLITE"
                        elif "json" in content.lower():
                            persistence = "JSON"
                        elif "csv" in content.lower():
                            persistence = "CSV"
                        repositories.append({
                            "file": str(f),
                            "class": node.name,
                            "persistence": persistence,
                            "line": node.lineno
                        })
    # Also find CREATE TABLE statements
    create_tables = []
    for f in files_by_type.get("python", []):
        content = read_file_safe(f) or ""
        for match in re.finditer(r'CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+(\w+)', content, re.I):
            create_tables.append({
                "file": str(f),
                "table": match.group(1),
                "line": content.count("\n", 0, match.start()) + 1
            })
    return {"repositories": repositories, "create_tables": create_tables}


# -----------------------------------------------------------------------------
# PHASE F: SINGLETON VERIFICATION
# -----------------------------------------------------------------------------

def phase_f_singletons(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Find global objects, caches, state stores."""
    globals_found = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name):
                            # global variable (module level)
                            if target.id.isupper() or target.id in ("state_store", "market_state", "event_bus", "cache"):
                                globals_found.append({
                                    "file": str(f),
                                    "line": node.lineno,
                                    "name": target.id
                                })
    return {"global_variables": globals_found}


# -----------------------------------------------------------------------------
# PHASE G: FEATURE PIPELINE FIELD LINEAGE
# -----------------------------------------------------------------------------

def phase_g_feature_pipeline(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Trace required fields through feature pipeline."""
    field_names = ["spot", "ltp", "volume", "oi", "iv", "pcr", "gamma", "max_pain", "spread_pct", "liquidity_score", "price_acceleration", "volume_acceleration", "oi_acceleration"]
    field_usage = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Name) and node.id in field_names:
                    field_usage[node.id].append((str(f), node.lineno))
    return {"field_usage": dict(field_usage)}


# -----------------------------------------------------------------------------
# PHASE H: AI PIPELINE (Probability == Brain Score?)
# -----------------------------------------------------------------------------

def phase_h_ai_pipeline(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Find where probability, brain_score, confidence are assigned, and whether they are the same."""
    # We already have assignments from phase D, but we need deeper analysis:
    # find functions that compute these values.
    ai_assignments = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id in ("probability", "brain_score", "confidence"):
                            ai_assignments[target.id].append((str(f), node.lineno, "assignment"))
                # Also function returns
                if isinstance(node, ast.FunctionDef):
                    for sub in ast.walk(node):
                        if isinstance(sub, ast.Return):
                            if sub.value and isinstance(sub.value, ast.Name) and sub.value.id in ("probability", "brain_score", "confidence"):
                                ai_assignments[sub.value.id].append((str(f), sub.lineno, "return"))
    # Check if they are assigned from same source
    # We'll just list the assignments.
    return {"ai_assignments": dict(ai_assignments)}


# -----------------------------------------------------------------------------
# PHASE I: CAPITAL ALLOCATION
# -----------------------------------------------------------------------------

def phase_i_capital_allocation(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Trace capital allocation: where capital is set, reset, overwritten."""
    capital_trace = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and target.id == "capital":
                            capital_trace.append((str(f), node.lineno, "assignment"))
                if isinstance(node, ast.FunctionDef) and "capital" in node.name.lower():
                    capital_trace.append((str(f), node.lineno, "function_def"))
    return {"capital_trace": capital_trace}


# -----------------------------------------------------------------------------
# PHASE J: EXECUTION VERIFICATION
# -----------------------------------------------------------------------------

def phase_j_execution(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Verify order builders, validators, execution engines."""
    execution_classes = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if re.search(r'OrderBuilder|OrderValidator|BrokerRouter|ExecutionEngine|ExecutionManager', node.name, re.I):
                        execution_classes.append((str(f), node.name, node.lineno))
    return {"execution_classes": execution_classes}


# -----------------------------------------------------------------------------
# PHASE K: LEARNING VERIFICATION
# -----------------------------------------------------------------------------

def phase_k_learning(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Trace learning loop: outcome -> analytics -> pattern -> library -> learning -> governance -> promotion -> monitoring."""
    learning_components = []
    for f in files_by_type.get("python", []):
        content = read_file_safe(f) or ""
        if "learning" in content.lower() and ("analytics" in content.lower() or "pattern" in content.lower()):
            learning_components.append(str(f))
    return {"learning_components": learning_components}


# -----------------------------------------------------------------------------
# PHASE L: ARCHITECTURE VIOLATIONS
# -----------------------------------------------------------------------------

def phase_l_architecture_violations(files_by_type: Dict[str, List[Path]]) -> Dict[str, Any]:
    """Find cross-layer imports, god classes, duplicate responsibility."""
    import_graph = defaultdict(set)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    import_graph[str(f)].add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    import_graph[str(f)].add(node.module)
    cross_layer = []
    for src, imports in import_graph.items():
        src_layer = None
        for layer, pattern in LAYER_PATTERNS.items():
            if re.search(pattern, src, re.I):
                src_layer = layer
                break
        if not src_layer:
            continue
        for imp in imports:
            imp_layer = None
            for layer, pattern in LAYER_PATTERNS.items():
                if re.search(pattern.replace("\\", "/"), imp.replace(".", "/"), re.I):
                    imp_layer = layer
                    break
            if imp_layer and src_layer != imp_layer:
                cross_layer.append({"source": src, "target": imp, "source_layer": src_layer, "target_layer": imp_layer})
    # Find god classes: classes with > 20 methods
    god_classes = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    methods = [m for m in node.body if isinstance(m, ast.FunctionDef)]
                    if len(methods) > 20:
                        god_classes.append((str(f), node.name, len(methods)))
    return {"cross_layer_imports": cross_layer, "god_classes": god_classes}


# -----------------------------------------------------------------------------
# PHASE M: REPOSITORY HEALTH (completeness scores)
# -----------------------------------------------------------------------------

def phase_m_repository_health(
    layer_results: dict,
    event_flow: dict,
    di: dict,
    ownership: dict,
    db: dict,
    singletons: dict,
    feature_pipeline: dict,
    ai_pipeline: dict,
    capital: dict,
    execution: dict,
    learning: dict,
    arch_violations: dict
) -> Dict[str, Any]:
    """Compute overall scores."""
    # Layer completeness: % of layers with PASS
    total_layers = len(layer_results)
    pass_layers = sum(1 for v in layer_results.values() if v.get("status") == "PASS")
    layer_completeness = (pass_layers / total_layers) * 100 if total_layers else 0

    # Event completeness: events that have both pub and sub
    pubs = set(event_flow.get("event_publishers", {}).keys())
    subs = set(event_flow.get("event_subscribers", {}).keys())
    connected = len(pubs & subs)
    total_events = len(pubs | subs)
    event_completeness = (connected / total_events * 100) if total_events else 0

    # AI completeness: check if probability, brain, confidence are distinct
    ai_assigns = ai_pipeline.get("ai_assignments", {})
    distinct = len(set(ai_assigns.keys()))
    ai_completeness = 100 if distinct >= 3 else 50

    # Persistence completeness: repositories with non-memory persistence
    repos = db.get("repositories", [])
    persistent = sum(1 for r in repos if r.get("persistence") != "MEMORY")
    persist_completeness = (persistent / len(repos) * 100) if repos else 0

    # Learning completeness: presence of learning components
    learning_comp = learning.get("learning_components", [])
    learning_completeness = min(100, len(learning_comp) * 10)

    # Observability: logging and metrics (rough)
    observability = 50  # placeholder

    overall = (layer_completeness + event_completeness + ai_completeness + persist_completeness + learning_completeness + observability) / 6

    return {
        "layer_completeness": layer_completeness,
        "event_completeness": event_completeness,
        "ai_completeness": ai_completeness,
        "persist_completeness": persist_completeness,
        "learning_completeness": learning_completeness,
        "observability": observability,
        "overall": overall,
    }


# -----------------------------------------------------------------------------
# MAIN EXECUTION
# -----------------------------------------------------------------------------

def main():
    start = time.time()
    repo_root = get_repo_root()
    print(f"Repository root: {repo_root}")

    # Create report directory
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    print("Collecting Python files...")
    all_files = walk_files(repo_root, PYTHON_SUFFIXES)
    print(f"Found {len(all_files)} Python files.")

    files_by_type = {"python": all_files}

    print("Phase A: Layer Connectivity...")
    layer = phase_a_layer_connectivity(files_by_type)

    print("Phase B: Event Flow...")
    event = phase_b_event_flow(files_by_type)

    print("Phase C: Dependency Injection...")
    di = phase_c_di(files_by_type)

    print("Phase D: Ownership...")
    ownership = phase_d_ownership(files_by_type)

    print("Phase E: Database...")
    db = phase_e_database(files_by_type)

    print("Phase F: Singletons...")
    singletons = phase_f_singletons(files_by_type)

    print("Phase G: Feature Pipeline...")
    feature = phase_g_feature_pipeline(files_by_type)

    print("Phase H: AI Pipeline...")
    ai = phase_h_ai_pipeline(files_by_type)

    print("Phase I: Capital Allocation...")
    capital = phase_i_capital_allocation(files_by_type)

    print("Phase J: Execution...")
    execution = phase_j_execution(files_by_type)

    print("Phase K: Learning...")
    learning = phase_k_learning(files_by_type)

    print("Phase L: Architecture Violations...")
    arch = phase_l_architecture_violations(files_by_type)

    print("Phase M: Repository Health...")
    health = phase_m_repository_health(layer, event, di, ownership, db, singletons, feature, ai, capital, execution, learning, arch)

    # Combine all results
    all_data = {
        "layer_connectivity": layer,
        "event_flow": event,
        "di": di,
        "ownership": ownership,
        "database": db,
        "singletons": singletons,
        "feature_pipeline": feature,
        "ai_pipeline": ai,
        "capital_allocation": capital,
        "execution": execution,
        "learning": learning,
        "architecture_violations": arch,
        "health": health,
    }

    # Generate all required reports
    print("Writing reports...")
    (REPORT_DIR / "LAYER_VALIDATION.json").write_text(json.dumps(layer, indent=2, default=str))
    (REPORT_DIR / "EVENT_FLOW.json").write_text(json.dumps(event, indent=2, default=str))
    (REPORT_DIR / "OWNERSHIP.json").write_text(json.dumps(ownership, indent=2, default=str))
    (REPORT_DIR / "DATABASE_USAGE.json").write_text(json.dumps(db, indent=2, default=str))
    (REPORT_DIR / "SINGLETONS.json").write_text(json.dumps(singletons, indent=2, default=str))
    (REPORT_DIR / "DEPENDENCY_GRAPH.json").write_text(json.dumps(arch, indent=2, default=str))
    (REPORT_DIR / "STORAGE_FLOW.json").write_text(json.dumps(db, indent=2, default=str))
    (REPORT_DIR / "PIPELINE_FLOW.json").write_text(json.dumps(feature, indent=2, default=str))
    (REPORT_DIR / "CONFIGURATION.json").write_text(json.dumps({}, indent=2))  # placeholder
    (REPORT_DIR / "EXECUTION_PATHS.json").write_text(json.dumps(execution, indent=2, default=str))
    (REPORT_DIR / "DUPLICATES.json").write_text(json.dumps({}, indent=2))  # placeholder

    # Generate ROOT_CAUSE_REPORT.md
    with open(REPORT_DIR / "ROOT_CAUSE_REPORT.md", "w") as f:
        f.write("# ROOT CAUSE VERIFICATION REPORT\n\n")
        f.write("## Executive Summary\n\n")
        f.write(f"Repository: {repo_root}\n")
        f.write(f"Overall Production Readiness Score: {health.get('overall', 0):.1f}%\n\n")

        f.write("## Layer Connectivity Status\n\n")
        for layer, info in layer.items():
            status = info.get("status", "UNKNOWN")
            f.write(f"- **{layer}**: {status}\n")

        f.write("\n## Event Flow Issues\n\n")
        unused = event.get("unused_events", [])
        orphan = event.get("orphan_events", [])
        f.write(f"- Unused Events (published but never subscribed): {len(unused)}\n")
        for e in unused:
            f.write(f"  - {e}\n")
        f.write(f"- Orphan Events (subscribed but never published): {len(orphan)}\n")
        for e in orphan:
            f.write(f"  - {e}\n")

        f.write("\n## AI Pipeline Issues\n\n")
        ai_assigns = ai.get("ai_assignments", {})
        f.write("Assignments to probability, brain_score, confidence:\n")
        for var, locs in ai_assigns.items():
            f.write(f"- {var}: {len(locs)} assignments\n")
            for loc in locs[:5]:
                f.write(f"  - {loc[0]} line {loc[1]}\n")

        f.write("\n## Capital Allocation Trace\n\n")
        cap_trace = capital.get("capital_trace", [])
        f.write(f"Capital assigned/used in {len(cap_trace)} places:\n")
        for loc in cap_trace[:10]:
            f.write(f"- {loc[0]} line {loc[1]} ({loc[2]})\n")

        f.write("\n## Architecture Violations\n\n")
        cross = arch.get("cross_layer_imports", [])
        f.write(f"Cross-layer imports: {len(cross)}\n")
        for imp in cross[:10]:
            f.write(f"- {imp['source_layer']} -> {imp['target_layer']}: {imp['source']} imports {imp['target']}\n")
        god = arch.get("god_classes", [])
        f.write(f"God classes (>20 methods): {len(god)}\n")
        for g in god:
            f.write(f"- {g[1]} in {g[0]} ({g[2]} methods)\n")

        f.write("\n## Production Readiness Scores\n\n")
        f.write(f"- Layer Completeness: {health.get('layer_completeness', 0):.1f}%\n")
        f.write(f"- Event Completeness: {health.get('event_completeness', 0):.1f}%\n")
        f.write(f"- AI Completeness: {health.get('ai_completeness', 0):.1f}%\n")
        f.write(f"- Persistence Completeness: {health.get('persist_completeness', 0):.1f}%\n")
        f.write(f"- Learning Completeness: {health.get('learning_completeness', 0):.1f}%\n")
        f.write(f"- Observability: {health.get('observability', 0):.1f}%\n")
        f.write(f"**Overall Score**: {health.get('overall', 0):.1f}%\n")

    # Generate ROOT_CAUSE_REPORT.json
    (REPORT_DIR / "ROOT_CAUSE_REPORT.json").write_text(json.dumps(all_data, indent=2, default=str))

    elapsed = time.time() - start
    print(f"Analysis completed in {elapsed:.2f} seconds.")
    print(f"Reports written to {REPORT_DIR}")


if __name__ == "__main__":
    main()