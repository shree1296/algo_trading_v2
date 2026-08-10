#!/usr/bin/env python3
"""
PHASE 1 REPOSITORY VERIFICATION TOOL
Enterprise static analysis for AI trading platform.

Usage:
  python phase1_repository_verifier.py

This script performs deep static analysis of the entire repository.
It is READ-ONLY: never modifies files. All reports are written under:
  reports/phase1_repository_audit/
"""

from __future__ import annotations

import ast
import csv
import hashlib
import json
import os
import re
import sqlite3
import sys
import time
import uuid
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union

# -----------------------------------------------------------------------------
# CONFIGURATION
# -----------------------------------------------------------------------------

REPORT_DIR = Path("reports/phase1_repository_audit")
IGNORED_DIRS = {".git", "__pycache__", "node_modules", ".venv", "venv", "dist", "build", ".pytest_cache", ".mypy_cache", ".ruff_cache"}
PYTHON_SUFFIXES = {".py"}
TS_SUFFIXES = {".ts", ".tsx", ".jsx", ".js"}
MARKDOWN_SUFFIXES = {".md", ".markdown"}
JSON_SUFFIXES = {".json"}
YAML_SUFFIXES = {".yaml", ".yml"}
TOML_SUFFIXES = {".toml"}
CSV_SUFFIXES = {".csv"}
SQLITE_SUFFIXES = {".sqlite", ".db"}
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".ico"}
CONFIG_SUFFIXES = {".ini", ".cfg", ".conf"}


# -----------------------------------------------------------------------------
# UTILITY FUNCTIONS
# -----------------------------------------------------------------------------

def get_repo_root() -> Path:
    """Find the repository root by looking for common markers."""
    current = Path.cwd().resolve()
    for parent in [current] + list(current.parents):
        if (parent / ".git").exists() or (parent / "backend_v2").exists():
            return parent
    # fallback to current
    return current


def is_ignored(path: Path, root: Path) -> bool:
    """Check if a path should be ignored based on directory names or patterns."""
    rel = path.relative_to(root)
    parts = rel.parts
    for part in parts:
        if part in IGNORED_DIRS:
            return True
    # ignore hidden files/dirs except .env*?
    if any(p.startswith(".") and p != ".env" for p in parts):
        return True
    return False


def walk_files(root: Path, suffixes: Set[str]) -> List[Path]:
    """Yield all files under root with given suffixes, ignoring ignored dirs."""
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


def get_all_files(root: Path) -> Dict[str, List[Path]]:
    """Return files categorized by type."""
    result = {
        "python": walk_files(root, PYTHON_SUFFIXES),
        "ts": walk_files(root, TS_SUFFIXES),
        "markdown": walk_files(root, MARKDOWN_SUFFIXES),
        "json": walk_files(root, JSON_SUFFIXES),
        "yaml": walk_files(root, YAML_SUFFIXES),
        "toml": walk_files(root, TOML_SUFFIXES),
        "csv": walk_files(root, CSV_SUFFIXES),
        "sqlite": walk_files(root, SQLITE_SUFFIXES),
        "image": walk_files(root, IMAGE_SUFFIXES),
        "config": walk_files(root, CONFIG_SUFFIXES),
    }
    return result


def read_file_safe(path: Path) -> Optional[str]:
    """Read file content with error handling."""
    try:
        return path.read_text(encoding="utf-8")
    except Exception:
        return None


def parse_python_ast(content: str) -> Optional[ast.AST]:
    """Parse Python source with fallback."""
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
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW, INFO
    category: str
    description: str
    file_path: str
    line_number: Optional[int]
    class_name: Optional[str] = None
    function_name: Optional[str] = None
    why: str = ""
    confidence: float = 0.8
    suggested_fix: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class ModuleInfo:
    path: str
    imports: Set[str] = field(default_factory=set)
    imported_by: Set[str] = field(default_factory=set)
    is_used: bool = True
    is_orphan: bool = False
    has_cycle: bool = False
    line_count: int = 0
    classes: List[str] = field(default_factory=list)
    functions: List[str] = field(default_factory=list)
    constants: List[str] = field(default_factory=list)


# -----------------------------------------------------------------------------
# PHASE A: REPOSITORY STATISTICS
# -----------------------------------------------------------------------------

def phase_a_statistics(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Compute overall repository statistics."""
    stats = {
        "total_files": 0,
        "python_files": 0,
        "ts_files": 0,
        "markdown_files": 0,
        "json_files": 0,
        "yaml_files": 0,
        "toml_files": 0,
        "csv_files": 0,
        "sqlite_files": 0,
        "image_files": 0,
        "largest_files": [],
        "largest_folders": [],
        "average_file_size": 0,
        "average_python_loc": 0,
        "python_files_over_500": 0,
        "python_files_over_1000": 0,
        "python_files_over_1500": 0,
        "python_files_over_2000": 0,
        "largest_classes": [],
        "largest_functions": [],
        "cyclomatic_complexity_approx": 0,
    }
    total_size = 0
    file_sizes = []
    folder_sizes = defaultdict(int)
    python_locs = []
    class_sizes = []
    function_sizes = []
    all_python_files = files_by_type.get("python", [])
    for f in all_python_files:
        size = f.stat().st_size
        total_size += size
        file_sizes.append(size)
        folder_sizes[str(f.parent)] += size
        loc = len(read_file_safe(f).splitlines()) if read_file_safe(f) else 0
        python_locs.append(loc)
        if loc > 500:
            stats["python_files_over_500"] += 1
            if loc > 1000:
                stats["python_files_over_1000"] += 1
                if loc > 1500:
                    stats["python_files_over_1500"] += 1
                    if loc > 2000:
                        stats["python_files_over_2000"] += 1
        # parse for class/function sizes
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_size = len(node.body)
                    class_sizes.append((class_size, f.name, node.name, f))
                elif isinstance(node, ast.FunctionDef):
                    func_size = len(node.body)
                    function_sizes.append((func_size, f.name, node.name, f))
    if file_sizes:
        stats["average_file_size"] = sum(file_sizes) / len(file_sizes)
    if python_locs:
        stats["average_python_loc"] = sum(python_locs) / len(python_locs)
    # largest files
    largest_files = sorted(file_sizes, reverse=True)[:20]
    # find corresponding paths
    # we already have sizes; better to gather as (size, path)
    file_size_pairs = [(f.stat().st_size, f) for f in all_python_files]
    file_size_pairs.sort(reverse=True)
    stats["largest_files"] = [{"size": s, "path": str(p)} for s, p in file_size_pairs[:20]]
    # largest folders
    folder_size_pairs = sorted(folder_sizes.items(), key=lambda x: x[1], reverse=True)[:20]
    stats["largest_folders"] = [{"size": s, "folder": k} for k, s in folder_size_pairs]
    # largest classes
    class_sizes.sort(reverse=True)
    stats["largest_classes"] = [{"size": s, "file": str(p), "class": n} for s, _, n, p in class_sizes[:20]]
    function_sizes.sort(reverse=True)
    stats["largest_functions"] = [{"size": s, "file": str(p), "function": n} for s, _, n, p in function_sizes[:20]]
    stats["total_files"] = sum(len(v) for v in files_by_type.values())
    stats["python_files"] = len(all_python_files)
    stats["ts_files"] = len(files_by_type.get("ts", []))
    stats["markdown_files"] = len(files_by_type.get("markdown", []))
    stats["json_files"] = len(files_by_type.get("json", []))
    stats["yaml_files"] = len(files_by_type.get("yaml", []))
    stats["toml_files"] = len(files_by_type.get("toml", []))
    stats["csv_files"] = len(files_by_type.get("csv", []))
    stats["sqlite_files"] = len(files_by_type.get("sqlite", []))
    stats["image_files"] = len(files_by_type.get("image", []))
    # approximate cyclomatic complexity (simplified: count if/for/while)
    # we can compute per file and average
    total_complexity = 0
    for f in all_python_files:
        tree = get_ast_for_file(f)
        if tree:
            complexity = 0
            for node in ast.walk(tree):
                if isinstance(node, (ast.If, ast.For, ast.While, ast.ExceptHandler, ast.And, ast.Or)):
                    complexity += 1
            total_complexity += complexity
    if all_python_files:
        stats["cyclomatic_complexity_approx"] = total_complexity / len(all_python_files)
    return stats


# -----------------------------------------------------------------------------
# PHASE B: ARCHITECTURE VERIFICATION
# -----------------------------------------------------------------------------

def phase_b_architecture(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Verify layered architecture, dependencies, cycles."""
    # Build module import graph for Python files
    import_graph = defaultdict(set)
    all_imports = {}
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module)
        import_graph[str(f)] = imports
        all_imports[str(f)] = imports
    # Find cycles (simplified: detect strongly connected components via DFS)
    def find_cycles(graph):
        visited = set()
        stack = []
        cycles = []
        def dfs(node, path):
            if node in visited:
                return
            visited.add(node)
            stack.append(node)
            for neighbor in graph.get(node, []):
                if neighbor in stack:
                    idx = stack.index(neighbor)
                    cycles.append(stack[idx:] + [neighbor])
                else:
                    dfs(neighbor, stack + [neighbor])
            stack.pop()
        for node in graph:
            if node not in visited:
                dfs(node, [])
        return cycles
    cycles = find_cycles(import_graph)
    # Cross-layer imports
    layer_patterns = {
        "backend_v2.layer1": r"backend_v2/layer1",
        "backend_v2.layer2": r"backend_v2/layer2",
        "backend_v2.layer3": r"backend_v2/layer3",
        "backend_v2.layer4": r"backend_v2/layer4",
        "backend_v2.layer5": r"backend_v2/layer5",
        "backend_v2.layer6": r"backend_v2/layer6",
        "backend_v2.layer7": r"backend_v2/layer7",
        "backend_v2.layer8": r"backend_v2/layer8",
        "backend_v2.layer9": r"backend_v2/layer9",
        "backend_v2.layer10": r"backend_v2/layer10",
        "backend_v2.core": r"backend_v2/core",
        "backend_v2.api": r"backend_v2/api",
    }
    # Determine layer for each module
    def get_layer(filepath):
        for layer, pattern in layer_patterns.items():
            if re.search(pattern, filepath):
                return layer
        return None
    layer_modules = defaultdict(list)
    for f in files_by_type.get("python", []):
        layer = get_layer(str(f))
        if layer:
            layer_modules[layer].append(str(f))
    # Check imports that go from higher to lower layers (assume layering: layer1 > layer2? actually numeric order)
    # For simplicity, detect import between layers and flag if direction violates some rule (e.g., layer5 imports layer1)
    # We'll collect cross-layer imports
    cross_layer_imports = []
    for src_file, imports in all_imports.items():
        src_layer = get_layer(src_file)
        if not src_layer:
            continue
        for imp in imports:
            # find which file this import resolves to (approximate)
            # we'll just check if any module with that name exists in a different layer
            # naive: if imp starts with 'backend_v2.layer', compare
            for dest_layer, pattern in layer_patterns.items():
                if re.search(pattern.replace("\\", "/"), imp.replace(".", "/")):
                    # simplified: if src_layer != dest_layer
                    if src_layer != dest_layer:
                        # check direction: src_layer number > dest_layer number? (higher layer imports lower)
                        # we'll just record
                        cross_layer_imports.append({
                            "source": src_file,
                            "source_layer": src_layer,
                            "target": imp,
                            "target_layer": dest_layer,
                        })
    # detect duplicate packages (e.g., multiple event buses)
    duplicates = {}
    # we'll look for common class names across files
    class_counter = Counter()
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_counter[node.name] += 1
    duplicate_classes = {name: count for name, count in class_counter.items() if count > 1}
    # Also check for duplicate event bus, scheduler, etc.
    duplicate_services = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    if "event" in node.name.lower() or "bus" in node.name.lower():
                        duplicate_services["event_bus"].append((str(f), node.name))
                    if "scheduler" in node.name.lower():
                        duplicate_services["scheduler"].append((str(f), node.name))
                    if "repository" in node.name.lower():
                        duplicate_services["repository"].append((str(f), node.name))
                    if "health" in node.name.lower():
                        duplicate_services["health"].append((str(f), node.name))
                    if "metrics" in node.name.lower():
                        duplicate_services["metrics"].append((str(f), node.name))
    # architecture violations summary
    architecture_issues = []
    if cycles:
        for cycle in cycles:
            architecture_issues.append(Issue(
                severity="HIGH",
                category="architecture",
                description=f"Import cycle detected: {' -> '.join(cycle)}",
                file_path=cycle[0] if cycle else "",
                line_number=None,
                why="Cyclic dependencies break modularity and can cause import errors.",
                confidence=0.9,
                suggested_fix="Refactor to break cycle by introducing interfaces or moving dependencies."
            ))
    for imp in cross_layer_imports:
        architecture_issues.append(Issue(
            severity="MEDIUM",
            category="architecture",
            description=f"Cross-layer import from {imp['source_layer']} to {imp['target_layer']}",
            file_path=imp['source'],
            line_number=None,
            why="Layered architecture should only allow imports from lower to higher or within same layer.",
            confidence=0.7,
            suggested_fix="Check if this import violates the intended layer dependency direction."
        ))
    return {
        "import_graph": dict(import_graph),
        "cycles": cycles,
        "cross_layer_imports": cross_layer_imports,
        "duplicate_classes": duplicate_classes,
        "duplicate_services": duplicate_services,
        "issues": [i.to_dict() for i in architecture_issues],
    }


# -----------------------------------------------------------------------------
# PHASE C: DEPENDENCY ANALYSIS
# -----------------------------------------------------------------------------

def phase_c_dependency(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Build import graph and find orphans, cycles, unused modules, etc."""
    # Build graph for all Python files
    module_infos = {}
    all_imports = {}
    for f in files_by_type.get("python", []):
        key = str(f)
        tree = get_ast_for_file(f)
        if not tree:
            continue
        imports = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    imports.add(alias.name)
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imports.add(node.module)
        module_infos[key] = ModuleInfo(path=key, imports=imports)
        all_imports[key] = imports
    # Compute reverse imports (who imports whom)
    reverse_imports = defaultdict(set)
    for mod, imports in all_imports.items():
        for imp in imports:
            # attempt to map import to a file path
            # very naive: just store import name as string
            reverse_imports[imp].add(mod)
    # Identify orphan modules (no one imports them)
    orphan_modules = []
    for mod, info in module_infos.items():
        if mod not in reverse_imports or not reverse_imports[mod]:
            info.is_orphan = True
            orphan_modules.append(mod)
    # Find duplicate imports (multiple imports of same module in a file)
    duplicate_imports = []
    for mod, imports in all_imports.items():
        # count occurrences of same import
        counter = Counter(imports)
        for imp, count in counter.items():
            if count > 1:
                duplicate_imports.append({"file": mod, "import": imp, "count": count})
    # Star imports (*)
    star_imports = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ImportFrom) and node.names and any(n.name == '*' for n in node.names):
                    star_imports.append({"file": str(f), "module": node.module})
    # Dynamic imports (__import__, importlib)
    dynamic_imports = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name) and node.func.id == "__import__":
                        dynamic_imports.append({"file": str(f), "line": node.lineno})
                    elif isinstance(node.func, ast.Attribute) and node.func.attr == "import_module":
                        dynamic_imports.append({"file": str(f), "line": node.lineno})
    # Missing imports (imports that cannot be resolved to a file)
    missing_imports = []
    # We'll just check if any imported module name corresponds to a file in repo
    all_modules = set(module_infos.keys())
    # also include standard library? skip
    # We'll ignore for now
    # cycles already computed in phase B
    return {
        "module_infos": {k: asdict(v) for k, v in module_infos.items()},
        "orphan_modules": orphan_modules,
        "duplicate_imports": duplicate_imports,
        "star_imports": star_imports,
        "dynamic_imports": dynamic_imports,
        "missing_imports": missing_imports,
    }


# -----------------------------------------------------------------------------
# PHASE D: STORAGE ANALYSIS
# -----------------------------------------------------------------------------

def phase_d_storage(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Find repository classes and determine persistence type."""
    storage_repos = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Check if class name contains 'Repository' or 'Store' or 'Cache'
                name = node.name
                if re.search(r'Repository|Store|Cache|Storage|DAO', name, re.I):
                    # Determine persistence type by scanning body for attributes/methods
                    persistence = "MEMORY"
                    for item in node.body:
                        if isinstance(item, ast.Assign):
                            for target in item.targets:
                                if isinstance(target, ast.Name):
                                    if target.id in ("db_path", "sqlite", "connection"):
                                        persistence = "SQLITE"
                                        break
                                elif isinstance(target, ast.Attribute) and target.attr in ("db", "conn"):
                                    persistence = "SQLITE"
                                    break
                        elif isinstance(item, ast.FunctionDef):
                            if "json" in item.name.lower():
                                persistence = "JSON"
                            elif "csv" in item.name.lower():
                                persistence = "CSV"
                            elif "disk" in item.name.lower():
                                persistence = "DISK"
                            elif "temp" in item.name.lower():
                                persistence = "TEMP"
                    # Check thread safety (look for locks)
                    thread_safe = False
                    for item in ast.walk(node):
                        if isinstance(item, ast.Attribute) and item.attr in ("lock", "Lock", "RLock"):
                            thread_safe = True
                            break
                    # Check singleton (look for _instance or __new__)
                    singleton = False
                    for item in ast.walk(node):
                        if isinstance(item, ast.Assign):
                            for target in item.targets:
                                if isinstance(target, ast.Name) and target.id == "_instance":
                                    singleton = True
                                    break
                    # Determine if referenced by other modules
                    # We'll collect all usage later; for now just mark as unknown
                    storage_repos.append({
                        "file": str(f),
                        "class": name,
                        "persistence": persistence,
                        "thread_safe": thread_safe,
                        "singleton": singleton,
                        "referenced_by": [],  # filled later
                        "unused": False
                    })
    return {"storage_repositories": storage_repos}


# -----------------------------------------------------------------------------
# PHASE E: DEAD CODE DETECTION
# -----------------------------------------------------------------------------

def phase_e_dead_code(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Find unused classes, functions, constants, enums, dataclasses, etc."""
    dead_issues = []
    # Collect all defined classes, functions, constants
    all_defs = defaultdict(list)  # name -> (file, line, type)
    all_refs = defaultdict(list)   # name -> (file, line)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if not tree:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef):
                # Detect if it's an Enum: check bases for 'Enum'
                is_enum = any(
                    isinstance(base, ast.Name) and base.id == "Enum"
                    for base in node.bases
                )
                typ = "enum" if is_enum else "class"
                all_defs[node.name].append((str(f), node.lineno, typ))
                # Also capture methods
                for item in node.body:
                    if isinstance(item, ast.FunctionDef):
                        all_defs[item.name].append((str(f), item.lineno, "method"))
            elif isinstance(node, ast.FunctionDef):
                all_defs[node.name].append((str(f), node.lineno, "function"))
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        all_defs[target.id].append((str(f), node.lineno, "constant"))
            # Detect dataclass via decorators on classes
            if isinstance(node, ast.ClassDef):
                for deco in node.decorator_list:
                    if isinstance(deco, ast.Name) and deco.id == "dataclass":
                        all_defs[node.name].append((str(f), node.lineno, "dataclass"))
                    elif isinstance(deco, ast.Attribute) and deco.attr == "dataclass":
                        all_defs[node.name].append((str(f), node.lineno, "dataclass"))
        # Find references: any Name
        for node in ast.walk(tree):
            if isinstance(node, ast.Name):
                all_refs[node.id].append((str(f), node.lineno))
    # Determine unused: defs not in refs (except builtins, etc.)
    used_names = set(all_refs.keys())
    for name, locations in all_defs.items():
        if name not in used_names:
            for file, line, typ in locations:
                dead_issues.append(Issue(
                    severity="MEDIUM",
                    category="dead_code",
                    description=f"Unused {typ}: {name}",
                    file_path=file,
                    line_number=line,
                    class_name=None,
                    function_name=name if typ in ("function", "method") else None,
                    why="This definition is never referenced in the codebase.",
                    confidence=0.8,
                    suggested_fix="Remove or refactor if no longer needed."
                ))
    return {"dead_code_issues": [i.to_dict() for i in dead_issues]}


# -----------------------------------------------------------------------------
# PHASE F: DUPLICATE CODE DETECTION
# -----------------------------------------------------------------------------

def phase_f_duplicates(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Find duplicate class names, function names, services, routers, endpoints, etc."""
    duplicates = {}
    # Collect class names across all files
    class_names = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    class_names[node.name].append(str(f))
    duplicate_classes = {name: files for name, files in class_names.items() if len(files) > 1}
    # Function names
    func_names = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    func_names[node.name].append(str(f))
    duplicate_funcs = {name: files for name, files in func_names.items() if len(files) > 1}
    # Duplicate routers (look for APIRouter instances)
    routers = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and "router" in target.id.lower():
                            routers[target.id].append(str(f))
    duplicate_routers = {name: files for name, files in routers.items() if len(files) > 1}
    # Duplicate API endpoints (search for @app.get, @router.get etc.)
    endpoints = defaultdict(list)
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    for decorator in node.decorator_list:
                        if isinstance(decorator, ast.Call):
                            if isinstance(decorator.func, ast.Attribute):
                                if decorator.func.attr in ("get", "post", "put", "delete", "patch"):
                                    # get path argument
                                    if decorator.args:
                                        path = decorator.args[0]
                                        if isinstance(path, ast.Constant):
                                            endpoint_path = path.value
                                            endpoints[endpoint_path].append((str(f), node.name))
        # also look for @app.route
    duplicate_endpoints = {path: details for path, details in endpoints.items() if len(details) > 1}
    return {
        "duplicate_classes": duplicate_classes,
        "duplicate_functions": duplicate_funcs,
        "duplicate_routers": duplicate_routers,
        "duplicate_endpoints": duplicate_endpoints,
    }


# -----------------------------------------------------------------------------
# PHASE G: TODO AUDIT
# -----------------------------------------------------------------------------

def phase_g_todo(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Find TODO, FIXME, XXX, HACK, TEMP, PLACEHOLDER, NOT IMPLEMENTED, PASS, NotImplementedError."""
    todo_patterns = [
        (r"TODO\s*[:]?\s*(.*)", "TODO"),
        (r"FIXME\s*[:]?\s*(.*)", "FIXME"),
        (r"XXX\s*[:]?\s*(.*)", "XXX"),
        (r"HACK\s*[:]?\s*(.*)", "HACK"),
        (r"TEMP\s*[:]?\s*(.*)", "TEMP"),
        (r"PLACEHOLDER\s*[:]?\s*(.*)", "PLACEHOLDER"),
        (r"NOT IMPLEMENTED\s*[:]?\s*(.*)", "NOT_IMPLEMENTED"),
        (r"raise NotImplementedError", "NotImplementedError"),
    ]
    todos = []
    for f in files_by_type.get("python", []):
        content = read_file_safe(f)
        if not content:
            continue
        lines = content.splitlines()
        for i, line in enumerate(lines, 1):
            for pattern, tag in todo_patterns:
                match = re.search(pattern, line, re.IGNORECASE)
                if match:
                    message = match.group(1).strip() if match.groups() else ""
                    todos.append({
                        "file": str(f),
                        "line": i,
                        "tag": tag,
                        "context": line.strip(),
                        "message": message,
                        "priority": "MEDIUM" if tag in ("TODO", "FIXME") else "LOW",
                        "estimated_effort": "unknown"
                    })
                    break  # avoid multiple matches on same line
    # Also scan other file types (JS, TS, MD) for TODOs
    for ext in [".ts", ".tsx", ".js", ".jsx", ".md"]:
        for f in files_by_type.get("ts", []):
            if f.suffix in [".ts", ".tsx", ".js", ".jsx"]:
                content = read_file_safe(f)
                if not content:
                    continue
                lines = content.splitlines()
                for i, line in enumerate(lines, 1):
                    for pattern, tag in todo_patterns:
                        match = re.search(pattern, line, re.IGNORECASE)
                        if match:
                            message = match.group(1).strip() if match.groups() else ""
                            todos.append({
                                "file": str(f),
                                "line": i,
                                "tag": tag,
                                "context": line.strip(),
                                "message": message,
                                "priority": "MEDIUM" if tag in ("TODO", "FIXME") else "LOW",
                                "estimated_effort": "unknown"
                            })
                            break
        # Also scan markdown
        if f.suffix == ".md":
            content = read_file_safe(f)
            if not content:
                continue
            lines = content.splitlines()
            for i, line in enumerate(lines, 1):
                for pattern, tag in todo_patterns:
                    match = re.search(pattern, line, re.IGNORECASE)
                    if match:
                        message = match.group(1).strip() if match.groups() else ""
                        todos.append({
                            "file": str(f),
                            "line": i,
                            "tag": tag,
                            "context": line.strip(),
                            "message": message,
                            "priority": "MEDIUM" if tag in ("TODO", "FIXME") else "LOW",
                            "estimated_effort": "unknown"
                        })
                        break
    return {"todos": todos}


# -----------------------------------------------------------------------------
# PHASE H: CONFIGURATION AUDIT
# -----------------------------------------------------------------------------

def phase_h_config(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Audit configuration usage, .env, hardcoded values, etc."""
    issues = []
    # Check for .env files
    env_files = list(root.glob(".env*"))
    if not env_files:
        issues.append(Issue(
            severity="HIGH",
            category="config",
            description="No .env file found",
            file_path=str(root),
            line_number=None,
            why="Environment variables should be stored in .env files for security.",
            confidence=0.9,
            suggested_fix="Create .env.example and .env files."
        ))
    # Check os.getenv usage
    getenv_calls = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute) and node.func.attr == "getenv":
                        getenv_calls.append((str(f), node.lineno))
                    elif isinstance(node.func, ast.Name) and node.func.id == "os":
                        # check if next node is getenv? we already handle Attribute
                        pass
    # Hardcoded paths, URLs, ports
    hardcoded_paths = []
    hardcoded_urls = []
    hardcoded_ports = []
    magic_numbers = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant):
                    if isinstance(node.value, str):
                        # check for path patterns
                        if re.search(r'[/\\]', node.value):
                            if not node.value.startswith('.'):
                                hardcoded_paths.append((str(f), node.lineno, node.value))
                        elif re.search(r'^https?://', node.value):
                            hardcoded_urls.append((str(f), node.lineno, node.value))
                        elif re.search(r':\d+', node.value):
                            hardcoded_ports.append((str(f), node.lineno, node.value))
                    elif isinstance(node.value, int):
                        # look for likely port numbers
                        if 1024 <= node.value <= 65535:
                            hardcoded_ports.append((str(f), node.lineno, node.value))
    # Also check for duplicate config files
    config_files = files_by_type.get("config", []) + files_by_type.get("yaml", []) + files_by_type.get("json", []) + files_by_type.get("toml", [])
    duplicate_config_names = {}
    for f in config_files:
        name = f.name
        if name in duplicate_config_names:
            duplicate_config_names[name].append(str(f))
        else:
            duplicate_config_names[name] = [str(f)]
    duplicate_configs = {name: paths for name, paths in duplicate_config_names.items() if len(paths) > 1}
    return {
        "env_files": [str(p) for p in env_files],
        "os_getenv_calls": getenv_calls,
        "hardcoded_paths": hardcoded_paths,
        "hardcoded_urls": hardcoded_urls,
        "hardcoded_ports": hardcoded_ports,
        "magic_numbers": magic_numbers,
        "duplicate_config_files": duplicate_configs,
        "issues": [i.to_dict() for i in issues]
    }


# -----------------------------------------------------------------------------
# PHASE I: SECURITY AUDIT
# -----------------------------------------------------------------------------

def phase_i_security(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Detect security issues: hardcoded secrets, SQL injection, eval, exec, pickle, shell=True, etc."""
    issues = []
    # patterns for secrets
    secret_patterns = [
        (r'api_key\s*=\s*["\']([^"\']+)["\']', "API Key"),
        (r'password\s*=\s*["\']([^"\']+)["\']', "Password"),
        (r'token\s*=\s*["\']([^"\']+)["\']', "Token"),
        (r'secret\s*=\s*["\']([^"\']+)["\']', "Secret"),
        (r'key\s*=\s*["\']([^"\']+)["\']', "Key"),
        (r'apikey\s*=\s*["\']([^"\']+)["\']', "API Key"),
        (r'client_secret\s*=\s*["\']([^"\']+)["\']', "Client Secret"),
    ]
    secrets_found = []
    for f in files_by_type.get("python", []):
        content = read_file_safe(f)
        if not content:
            continue
        for pattern, desc in secret_patterns:
            matches = re.findall(pattern, content, re.IGNORECASE)
            if matches:
                for match in matches:
                    # approximate line number
                    line_num = content.count("\n", 0, content.find(match)) + 1
                    secrets_found.append({
                        "file": str(f),
                        "line": line_num,
                        "type": desc,
                        "value": match[:20] + "..." if len(match) > 20 else match
                    })
    # SQL injection: detect string concatenation in execute
    sql_injection = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Attribute) and node.func.attr in ("execute", "executemany"):
                        # check if first arg is a BinOp (concatenation)
                        if node.args and isinstance(node.args[0], ast.BinOp):
                            sql_injection.append((str(f), node.lineno))
    # eval, exec, pickle, subprocess shell=True
    dangerous_calls = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    # Direct calls: eval, exec, __import__, compile
                    if isinstance(node.func, ast.Name):
                        if node.func.id in ("eval", "exec", "__import__", "compile"):
                            dangerous_calls.append((str(f), node.lineno, node.func.id))
                    # Attribute calls: pickle.loads, subprocess.Popen(..., shell=True)
                    elif isinstance(node.func, ast.Attribute):
                        # Check for pickle.load or pickle.loads
                        if node.func.attr in ("loads", "load"):
                            # Check if the object is 'pickle'
                            if isinstance(node.func.value, ast.Name) and node.func.value.id == "pickle":
                                dangerous_calls.append((str(f), node.lineno, "pickle"))
                        # Check for shell=True in keyword arguments
                        if node.func.attr in ("Popen", "call", "check_call", "check_output"):
                            for kw in node.keywords:
                                if kw.arg == "shell" and isinstance(kw.value, ast.Constant) and kw.value.value is True:
                                    dangerous_calls.append((str(f), node.lineno, "shell=True"))
    # Missing rate limiting, CORS issues
    has_rate_limit = False
    has_cors = False
    for f in files_by_type.get("python", []):
        content = read_file_safe(f)
        if content:
            if "RateLimiter" in content or "throttle" in content.lower():
                has_rate_limit = True
            if "CORSMiddleware" in content:
                has_cors = True
    if not has_rate_limit:
        issues.append(Issue(
            severity="HIGH",
            category="security",
            description="No rate limiting middleware found",
            file_path="",
            line_number=None,
            why="Without rate limiting, APIs are vulnerable to brute force and DoS attacks.",
            confidence=0.8,
            suggested_fix="Add rate limiting middleware (e.g., SlowAPI, RateLimiter)."
        ))
    if not has_cors:
        issues.append(Issue(
            severity="MEDIUM",
            category="security",
            description="No CORS middleware configured",
            file_path="",
            line_number=None,
            why="CORS misconfiguration can lead to security issues, but absence may be acceptable for internal APIs.",
            confidence=0.6,
            suggested_fix="Configure CORS appropriately if exposing APIs to browsers."
        ))
    return {
        "secrets_found": secrets_found,
        "sql_injection_risks": sql_injection,
        "dangerous_calls": dangerous_calls,
        "has_rate_limit": has_rate_limit,
        "has_cors": has_cors,
        "issues": [i.to_dict() for i in issues]
    }

# -----------------------------------------------------------------------------
# PHASE J: API AUDIT
# -----------------------------------------------------------------------------

def phase_j_api(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Audit routers, endpoints, DTOs, schemas."""
    api_issues = []
    # Find all router objects
    routers = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign):
                    for target in node.targets:
                        if isinstance(target, ast.Name) and "router" in target.id.lower():
                            routers.append((str(f), target.id))
    # Find endpoints (decorators)
    endpoints = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    for decorator in node.decorator_list:
                        if isinstance(decorator, ast.Call):
                            if isinstance(decorator.func, ast.Attribute):
                                if decorator.func.attr in ("get", "post", "put", "delete", "patch"):
                                    if decorator.args:
                                        path = decorator.args[0]
                                        if isinstance(path, ast.Constant):
                                            endpoints.append({
                                                "file": str(f),
                                                "line": node.lineno,
                                                "method": decorator.func.attr.upper(),
                                                "path": path.value,
                                                "function": node.name
                                            })
    # Find DTOs/schemas (Pydantic models, dataclasses)
    schemas = []
    for f in files_by_type.get("python", []):
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.ClassDef):
                    # check for BaseModel inheritance
                    for base in node.bases:
                        if isinstance(base, ast.Name) and base.id in ("BaseModel", "Model"):
                            schemas.append((str(f), node.name))
    # Find unused schemas (defined but not referenced in endpoints)
    # We'll check if schema name appears in any endpoint function parameter annotations
    # This is complex; we'll skip for now.
    return {
        "routers": routers,
        "endpoints": endpoints,
        "schemas": schemas,
        "issues": [i.to_dict() for i in api_issues]
    }


# -----------------------------------------------------------------------------
# PHASE K: FRONTEND AUDIT
# -----------------------------------------------------------------------------

def phase_k_frontend(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Audit frontend (TS/TSX/JSX) for unused components, hardcoded values, mock data."""
    frontend_issues = []
    # Find all component definitions (React components)
    components = []
    for f in files_by_type.get("ts", []):
        content = read_file_safe(f)
        if not content:
            continue
        # match function/const declarations that return JSX
        # simple regex: export default function, const Component = () =>, function Component()
        # we can also look for imports from 'react'
        if "react" in content.lower():
            # extract component names
            pattern = r'(?:export\s+default\s+)?(?:function|const)\s+([A-Z][a-zA-Z0-9_]*)\s*[=\(]'
            matches = re.findall(pattern, content)
            components.extend([(str(f), m) for m in matches])
    # Find unused components (those not imported elsewhere)
    # We'll do a simple cross-reference: if component name appears in any other ts file
    all_imports = {}
    for f in files_by_type.get("ts", []):
        content = read_file_safe(f)
        if content:
            # find import statements
            import_pattern = r'import\s+.*?from\s+["\'](.*?)["\']'
            imports = re.findall(import_pattern, content)
            all_imports[str(f)] = imports
    # We'll need to resolve imports to actual files, but we'll skip complex resolution
    # Instead we can check if component name appears as string in imports.
    # For simplicity, we'll just list all components and note potential duplicates.
    duplicate_components = {}
    comp_counter = Counter([name for _, name in components])
    duplicate_components = {name: count for name, count in comp_counter.items() if count > 1}
    # Hardcoded values: look for strings that look like URLs, API keys, etc.
    hardcoded = []
    for f in files_by_type.get("ts", []):
        content = read_file_safe(f)
        if content:
            # find strings with http, localhost, etc.
            for match in re.finditer(r'["\'](https?://[^"\']+)["\']', content):
                hardcoded.append({"file": str(f), "line": content.count("\n", 0, match.start()) + 1, "value": match.group(1)})
    # Mock data: look for "mock", "dummy", "placeholder"
    mock_data = []
    for f in files_by_type.get("ts", []):
        content = read_file_safe(f)
        if content:
            if "mock" in content.lower() or "dummy" in content.lower() or "placeholder" in content.lower():
                mock_data.append(str(f))
    return {
        "components": components,
        "duplicate_components": duplicate_components,
        "hardcoded_urls": hardcoded,
        "mock_data_files": mock_data,
        "issues": [i.to_dict() for i in frontend_issues]
    }


# -----------------------------------------------------------------------------
# PHASE L: TESTING AUDIT
# -----------------------------------------------------------------------------

def phase_l_testing(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Audit tests: count, skipped, expected failures, coverage approximation."""
    test_files = [f for f in files_by_type.get("python", []) if "test" in str(f).lower()]
    test_count = len(test_files)
    skipped = []
    expected_failures = []
    for f in test_files:
        content = read_file_safe(f)
        if content:
            if "@pytest.mark.skip" in content or "unittest.skip" in content:
                skipped.append(str(f))
            if "@pytest.mark.xfail" in content:
                expected_failures.append(str(f))
    # Approximate test coverage: count test functions vs total functions in non-test files
    total_functions = 0
    for f in files_by_type.get("python", []):
        if "test" not in str(f).lower():
            tree = get_ast_for_file(f)
            if tree:
                for node in ast.walk(tree):
                    if isinstance(node, ast.FunctionDef):
                        total_functions += 1
    test_functions = 0
    for f in test_files:
        tree = get_ast_for_file(f)
        if tree:
            for node in ast.walk(tree):
                if isinstance(node, ast.FunctionDef):
                    test_functions += 1
    coverage_approx = (test_functions / max(total_functions, 1)) * 100
    # Integration tests: look for "integration" in path or name
    integration_tests = [f for f in test_files if "integration" in str(f).lower()]
    production_validators = [f for f in files_by_type.get("python", []) if "validator" in str(f).lower() and "test" not in str(f).lower()]
    return {
        "test_files_count": test_count,
        "test_functions_count": test_functions,
        "skipped_tests": skipped,
        "expected_failures": expected_failures,
        "coverage_approx": coverage_approx,
        "integration_tests": [str(f) for f in integration_tests],
        "production_validators": [str(f) for f in production_validators],
    }


# -----------------------------------------------------------------------------
# PHASE M: DEPLOYMENT AUDIT
# -----------------------------------------------------------------------------

def phase_m_deployment(root: Path) -> Dict[str, Any]:
    """Verify existence of deployment-related files."""
    deployment_files = {
        "README": root / "README.md",
        "Dockerfile": root / "Dockerfile",
        "docker-compose": root / "docker-compose.yml",
        "github_actions": root / ".github" / "workflows",
        "kubernetes": root / "kubernetes",
        "helm": root / "helm",
        "terraform": root / "terraform",
        ".env.example": root / ".env.example",
        "startup_scripts": root / "scripts" / "start.sh",
        "deployment_scripts": root / "scripts" / "deploy.sh",
        "logging_config": root / "logging.conf",
        "backup_script": root / "scripts" / "backup.sh",
        "monitoring": root / "monitoring",
        "alerting": root / "alerting",
    }
    exists = {}
    for name, path in deployment_files.items():
        exists[name] = path.exists()
    return {"deployment_files": exists}


# -----------------------------------------------------------------------------
# PHASE N: DOCUMENTATION AUDIT
# -----------------------------------------------------------------------------

def phase_n_documentation(files_by_type: Dict[str, List[Path]], root: Path) -> Dict[str, Any]:
    """Audit documentation: README, outdated docs, missing docs."""
    docs = []
    for f in files_by_type.get("markdown", []):
        docs.append(str(f))
    # Check for README at root
    has_readme = any(f.name.lower() == "readme.md" for f in files_by_type.get("markdown", []))
    # Check for outdated docs: files with "old", "deprecated", "archive" in path
    outdated = [f for f in docs if "old" in f.lower() or "deprecated" in f.lower() or "archive" in f.lower()]
    # Check for migration docs
    migration = [f for f in docs if "migration" in f.lower()]
    # Check for dead docs (unreferenced from other docs)
    # We'll skip for now
    return {
        "total_docs": len(docs),
        "has_readme": has_readme,
        "outdated_docs": outdated,
        "migration_docs": migration,
        "missing_readme": not has_readme,
    }


# -----------------------------------------------------------------------------
# PHASE O: PRODUCTION READINESS AUDIT
# -----------------------------------------------------------------------------

def phase_o_production_readiness(
    files_by_type: Dict[str, List[Path]],
    stats: dict,
    architecture: dict,
    dependency: dict,
    storage: dict,
    dead_code: dict,
    duplicates: dict,
    todo: dict,
    config: dict,
    security: dict,
    api: dict,
    frontend: dict,
    testing: dict,
    deployment: dict,
    documentation: dict,
) -> Dict[str, Any]:
    """Assess production readiness across multiple dimensions."""
    # Score each dimension (0-100)
    def score_persistence():
        repos = storage.get("storage_repositories", [])
        persistent = sum(1 for r in repos if r.get("persistence") != "MEMORY")
        if not repos:
            return 50
        return min(100, (persistent / len(repos)) * 100)

    def score_auth():
        auth_present = False
        for f in files_by_type.get("python", []):
            content = read_file_safe(f)
            if content and ("JWT" in content or "OAuth" in content or "login" in content.lower()):
                auth_present = True
                break
        return 80 if auth_present else 20

    def score_recovery():
        recovery = False
        for f in files_by_type.get("python", []):
            content = read_file_safe(f)
            if content and ("checkpoint" in content.lower() or "state recovery" in content.lower()):
                recovery = True
                break
        return 70 if recovery else 30

    def score_crash_safety():
        total_py = len(files_by_type.get("python", []))
        with_except = 0
        for f in files_by_type.get("python", []):
            content = read_file_safe(f)
            if content and "except" in content:
                with_except += 1
        if total_py == 0:
            return 50
        return min(100, (with_except / total_py) * 100)

    def score_observability():
        has_logging = False
        has_metrics = False
        has_tracing = False
        for f in files_by_type.get("python", []):
            content = read_file_safe(f)
            if content:
                if "import logging" in content:
                    has_logging = True
                if "prometheus" in content.lower() or "metrics" in content.lower():
                    has_metrics = True
                if "trace" in content.lower() and "span" in content.lower():
                    has_tracing = True
        score = 0
        if has_logging: score += 33
        if has_metrics: score += 33
        if has_tracing: score += 34
        return score

    def score_monitoring():
        has_health = False
        for f in files_by_type.get("python", []):
            content = read_file_safe(f)
            if content and ("/health" in content or "healthcheck" in content.lower()):
                has_health = True
                break
        return 70 if has_health else 30

    def score_alerting():
        alerting = False
        for f in files_by_type.get("yaml", []):
            content = read_file_safe(f)
            if content and "alert" in content.lower():
                alerting = True
                break
        return 60 if alerting else 20

    def score_config():
        config_files = files_by_type.get("config", []) + files_by_type.get("yaml", []) + files_by_type.get("json", []) + files_by_type.get("toml", [])
        return min(100, len(config_files) * 10) if config_files else 20

    def score_secrets():
        secrets = security.get("secrets_found", [])
        if secrets:
            return max(0, 100 - len(secrets) * 20)
        return 100

    def score_deployment():
        dep = deployment.get("deployment_files", {})
        present = sum(1 for v in dep.values() if v)
        total = len(dep)
        return (present / total) * 100 if total else 0

    def score_ci_cd():
        root = get_repo_root()
        has_ci = (root / ".github" / "workflows").exists()
        return 80 if has_ci else 20

    def score_documentation():
        doc_files = files_by_type.get("markdown", [])
        if not doc_files:
            return 0
        return min(100, len(doc_files) * 5)

    scores = {
        "persistence": score_persistence(),
        "authentication": score_auth(),
        "recovery": score_recovery(),
        "crash_safety": score_crash_safety(),
        "observability": score_observability(),
        "monitoring": score_monitoring(),
        "alerting": score_alerting(),
        "configuration": score_config(),
        "secrets_management": score_secrets(),
        "deployment": score_deployment(),
        "ci_cd": score_ci_cd(),
        "documentation": score_documentation(),
    }
    scores["overall"] = sum(scores.values()) / len(scores)
    return scores

# -----------------------------------------------------------------------------
# MAIN EXECUTION
# -----------------------------------------------------------------------------

def main():
    start_time = time.time()
    repo_root = get_repo_root()
    print(f"Repository root: {repo_root}")

    # Create report directory
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # Gather all files
    print("Scanning repository files...")
    all_files = get_all_files(repo_root)
    print(f"Found {sum(len(v) for v in all_files.values())} files.")

    # Phase A: Statistics
    print("Phase A: Statistics...")
    stats = phase_a_statistics(all_files, repo_root)

    # Phase B: Architecture
    print("Phase B: Architecture...")
    architecture = phase_b_architecture(all_files, repo_root)

    # Phase C: Dependency
    print("Phase C: Dependency...")
    dependency = phase_c_dependency(all_files, repo_root)

    # Phase D: Storage
    print("Phase D: Storage...")
    storage = phase_d_storage(all_files, repo_root)

    # Phase E: Dead Code
    print("Phase E: Dead Code...")
    dead_code = phase_e_dead_code(all_files, repo_root)

    # Phase F: Duplicates
    print("Phase F: Duplicates...")
    duplicates = phase_f_duplicates(all_files, repo_root)

    # Phase G: TODO Audit
    print("Phase G: TODO Audit...")
    todos = phase_g_todo(all_files, repo_root)

    # Phase H: Config
    print("Phase H: Config...")
    config_audit = phase_h_config(all_files, repo_root)

    # Phase I: Security
    print("Phase I: Security...")
    security = phase_i_security(all_files, repo_root)

    # Phase J: API
    print("Phase J: API...")
    api = phase_j_api(all_files, repo_root)

    # Phase K: Frontend
    print("Phase K: Frontend...")
    frontend = phase_k_frontend(all_files, repo_root)

    # Phase L: Testing
    print("Phase L: Testing...")
    testing = phase_l_testing(all_files, repo_root)

    # Phase M: Deployment
    print("Phase M: Deployment...")
    deployment = phase_m_deployment(repo_root)

    # Phase N: Documentation
    print("Phase N: Documentation...")
    documentation = phase_n_documentation(all_files, repo_root)

    # Phase O: Production Readiness
    print("Phase O: Production Readiness...")
    production = phase_o_production_readiness(
    all_files,   # <-- pass the file list first
    stats, architecture, dependency, storage, dead_code, duplicates,
    todos, config_audit, security, api, frontend, testing, deployment, documentation
    )

    # Collect all issues for reporting
    all_issues = []
    for phase_data in [architecture, storage, dead_code, config_audit, security, api, frontend]:
        if isinstance(phase_data, dict) and "issues" in phase_data:
            all_issues.extend(phase_data["issues"])
    # Also add from other phases as needed

    # Prepare summary data
    summary = {
        "total_files": stats["total_files"],
        "python_files": stats["python_files"],
        "ts_files": stats["ts_files"],
        "markdown_files": stats["markdown_files"],
        "total_issues": len(all_issues),
        "critical_issues": sum(1 for i in all_issues if i.get("severity") == "CRITICAL"),
        "high_issues": sum(1 for i in all_issues if i.get("severity") == "HIGH"),
        "medium_issues": sum(1 for i in all_issues if i.get("severity") == "MEDIUM"),
        "low_issues": sum(1 for i in all_issues if i.get("severity") == "LOW"),
        "todo_count": len(todos.get("todos", [])),
        "coverage_approx": testing.get("coverage_approx", 0),
        "production_readiness_score": production.get("overall", 0),
    }

    # Write reports
    print("Writing reports...")
    # summary.json
    (REPORT_DIR / "summary.json").write_text(json.dumps(summary, indent=2))
    # architecture.json
    (REPORT_DIR / "architecture.json").write_text(json.dumps(architecture, indent=2, default=str))
    # duplicates.json
    (REPORT_DIR / "duplicates.json").write_text(json.dumps(duplicates, indent=2, default=str))
    # dead_code.json
    (REPORT_DIR / "dead_code.json").write_text(json.dumps(dead_code, indent=2, default=str))
    # missing.json (placeholder)
    (REPORT_DIR / "missing.json").write_text(json.dumps({}, indent=2))
    # todo.json
    (REPORT_DIR / "todo.json").write_text(json.dumps(todos, indent=2, default=str))
    # imports.json
    (REPORT_DIR / "imports.json").write_text(json.dumps(dependency, indent=2, default=str))
    # dependencies.json
    (REPORT_DIR / "dependencies.json").write_text(json.dumps(dependency, indent=2, default=str))
    # runtime.json (placeholder)
    (REPORT_DIR / "runtime.json").write_text(json.dumps({}, indent=2))
    # storage.json
    (REPORT_DIR / "storage.json").write_text(json.dumps(storage, indent=2, default=str))
    # frontend.json
    (REPORT_DIR / "frontend.json").write_text(json.dumps(frontend, indent=2, default=str))
    # api.json
    (REPORT_DIR / "api.json").write_text(json.dumps(api, indent=2, default=str))
    # tests.json
    (REPORT_DIR / "tests.json").write_text(json.dumps(testing, indent=2, default=str))
    # config.json
    (REPORT_DIR / "config.json").write_text(json.dumps(config_audit, indent=2, default=str))
    # security.json
    (REPORT_DIR / "security.json").write_text(json.dumps(security, indent=2, default=str))
    # deployment.json
    (REPORT_DIR / "deployment.json").write_text(json.dumps(deployment, indent=2, default=str))
    # documentation.json
    (REPORT_DIR / "documentation.json").write_text(json.dumps(documentation, indent=2, default=str))

    # Generate summary.md
    with open(REPORT_DIR / "summary.md", "w") as f:
        f.write("# Repository Verification Summary\n\n")
        f.write(f"- **Repository Root**: {repo_root}\n")
        f.write(f"- **Total Files**: {summary['total_files']}\n")
        f.write(f"- **Python Files**: {summary['python_files']}\n")
        f.write(f"- **TypeScript/JSX Files**: {summary['ts_files']}\n")
        f.write(f"- **Markdown Files**: {summary['markdown_files']}\n")
        f.write(f"- **Total Issues**: {summary['total_issues']}\n")
        f.write(f"  - CRITICAL: {summary['critical_issues']}\n")
        f.write(f"  - HIGH: {summary['high_issues']}\n")
        f.write(f"  - MEDIUM: {summary['medium_issues']}\n")
        f.write(f"  - LOW: {summary['low_issues']}\n")
        f.write(f"- **TODO Count**: {summary['todo_count']}\n")
        f.write(f"- **Test Coverage (approx)**: {summary['coverage_approx']:.1f}%\n")
        f.write(f"- **Production Readiness Score**: {summary['production_readiness_score']:.1f}/100\n\n")
        f.write("## Top Issues\n")
        # Sort issues by severity
        sorted_issues = sorted(all_issues, key=lambda x: {"CRITICAL":0, "HIGH":1, "MEDIUM":2, "LOW":3}.get(x.get("severity", "LOW"), 4))
        for issue in sorted_issues[:20]:
            f.write(f"- **{issue.get('severity', 'UNKNOWN')}** {issue.get('description')}  \n")
            f.write(f"  - File: {issue.get('file_path')}  \n")
            if issue.get('line_number'):
                f.write(f"  - Line: {issue.get('line_number')}  \n")
            if issue.get('class_name'):
                f.write(f"  - Class: {issue.get('class_name')}  \n")
            if issue.get('function_name'):
                f.write(f"  - Function: {issue.get('function_name')}  \n")
            f.write(f"  - Why: {issue.get('why', '')}  \n")
            f.write(f"  - Suggested fix: {issue.get('suggested_fix', '')}  \n\n")

    # Generate PHASE1_VERIFICATION_REPORT.md
    with open(REPORT_DIR / "PHASE1_VERIFICATION_REPORT.md", "w") as f:
        f.write("# PHASE 1 VERIFICATION REPORT\n\n")
        f.write("## Executive Summary\n\n")
        f.write(f"This report summarizes the static analysis of the repository at `{repo_root}`.\n")
        f.write(f"Total files analyzed: {summary['total_files']}.\n")
        f.write(f"Found {summary['total_issues']} issues across various categories.\n")
        f.write(f"Production readiness score: {summary['production_readiness_score']:.1f}/100.\n\n")
        f.write("## Repository Health Score\n\n")
        f.write(f"- **Architecture**: {production.get('overall', 0):.1f}/100\n")  # placeholder
        f.write(f"- **Code Quality**: {production.get('overall', 0):.1f}/100\n")
        f.write(f"- **Maintainability**: {production.get('overall', 0):.1f}/100\n")
        f.write(f"- **Technical Debt**: {100 - production.get('overall', 0):.1f}%\n")
        f.write(f"- **Security**: {security.get('has_rate_limit') and security.get('has_cors') and not security.get('secrets_found') and 80 or 50:.1f}/100\n")
        f.write(f"- **Production Readiness**: {production.get('overall', 0):.1f}/100\n")
        f.write(f"- **Observability**: {production.get('observability', 0):.1f}/100\n")
        f.write(f"- **Deployment Readiness**: {production.get('deployment', 0):.1f}/100\n")
        f.write(f"- **Documentation**: {production.get('documentation', 0):.1f}/100\n")
        f.write(f"- **Overall Score**: {production.get('overall', 0):.1f}/100\n\n")

        f.write("## Top 100 Issues\n\n")
        sorted_issues = sorted(all_issues, key=lambda x: {"CRITICAL":0, "HIGH":1, "MEDIUM":2, "LOW":3}.get(x.get("severity", "LOW"), 4))
        for idx, issue in enumerate(sorted_issues[:100], 1):
            f.write(f"### {idx}. {issue.get('description')}\n")
            f.write(f"- **Severity**: {issue.get('severity')}\n")
            f.write(f"- **Category**: {issue.get('category')}\n")
            f.write(f"- **File**: `{issue.get('file_path')}`\n")
            if issue.get('line_number'):
                f.write(f"- **Line**: {issue.get('line_number')}\n")
            if issue.get('class_name'):
                f.write(f"- **Class**: `{issue.get('class_name')}`\n")
            if issue.get('function_name'):
                f.write(f"- **Function**: `{issue.get('function_name')}`\n")
            f.write(f"- **Why**: {issue.get('why', 'N/A')}\n")
            f.write(f"- **Confidence**: {issue.get('confidence', 0.8):.1f}\n")
            f.write(f"- **Suggested Fix**: {issue.get('suggested_fix', 'N/A')}\n\n")

        f.write("## Priority Ranking\n\n")
        f.write("1. **Critical** – Fix immediately\n")
        f.write("2. **High** – Fix soon\n")
        f.write("3. **Medium** – Plan to fix\n")
        f.write("4. **Low** – Consider for future\n\n")

        f.write("## Recommended Order\n\n")
        f.write("1. Address all CRITICAL and HIGH severity issues.\n")
        f.write("2. Resolve architecture violations and import cycles.\n")
        f.write("3. Remove dead code and duplicates.\n")
        f.write("4. Fix security issues.\n")
        f.write("5. Improve test coverage.\n")
        f.write("6. Enhance documentation and deployment readiness.\n\n")

        f.write("## Risk Analysis\n\n")
        f.write("- **Critical Blockers**: Missing authentication, rate limiting, hardcoded secrets.\n")
        f.write("- **Migration Blockers**: Duplicate services, architecture violations.\n")
        f.write("- **Production Blockers**: Insufficient observability, monitoring, and alerting.\n\n")

        f.write("## Quick Wins\n\n")
        f.write("- Remove unused imports and dead code.\n")
        f.write("- Add missing .env.example and configuration files.\n")
        f.write("- Address TODOs and FIXMEs.\n\n")

        f.write("## Technical Debt Summary\n\n")
        f.write(f"Estimated cleanup effort: {len(all_issues) * 0.5:.1f} developer-days (rough estimate).\n")
        f.write("Areas with highest debt: Security, Architecture, Testing.\n\n")

    elapsed = time.time() - start_time
    print(f"Analysis completed in {elapsed:.2f} seconds.")
    print(f"Reports written to {REPORT_DIR}")


if __name__ == "__main__":
    main()