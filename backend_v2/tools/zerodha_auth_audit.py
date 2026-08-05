#!/usr/bin/env python3
"""
Zerodha Authentication Audit Tool
---------------------------------

READ ONLY.

Scans the repository looking for:

- KiteConnect(...)
- login_url()
- generate_session()
- request_token
- redirect_uri
- api_key
- api_secret
- Zerodha URLs
- Callback endpoints
- Authentication files

Produces:

debug_reports/
    zerodha_auth_audit.md
    zerodha_auth_audit.json
"""

from pathlib import Path
import os
import re
import json
from collections import defaultdict

ROOT = Path.cwd()

REPORT_DIR = ROOT / "debug_reports"
REPORT_DIR.mkdir(exist_ok=True)

SEARCH_TERMS = [
    "KiteConnect",
    "login_url",
    "generate_session",
    "request_token",
    "redirect_uri",
    "api_key",
    "api_secret",
    "kite.trade",
    "kite.zerodha.com",
    "access_token",
    "set_access_token",
]

AUTH_FILE_HINTS = [
    "zerodha",
    "kite",
    "auth",
    "broker",
    "login",
    "token",
]

ROUTE_PATTERNS = [
    re.compile(r'@app\.(get|post)\(["\']([^"\']+)'),
    re.compile(r'@router\.(get|post)\(["\']([^"\']+)'),
]

IMPORT_PATTERN = re.compile(
    r'^\s*(?:from\s+([a-zA-Z0-9_\.]+)\s+import|import\s+([a-zA-Z0-9_\.]+))',
    re.MULTILINE,
)

results = defaultdict(list)

callback_routes = []
login_routes = []
auth_files = []
imports = []

for root, dirs, files in os.walk(ROOT):

    dirs[:] = [
        d for d in dirs
        if d not in {
            ".git",
            ".venv",
            "venv",
            "__pycache__",
            "node_modules",
            ".pytest_cache",
            ".mypy_cache",
        }
    ]

    for file in files:

        if not (
            file.endswith(".py")
            or file.endswith(".env")
            or file.endswith(".yaml")
            or file.endswith(".yml")
            or file.endswith(".json")
            or file.endswith(".toml")
            or file.endswith(".ini")
            or file.endswith(".cfg")
        ):
            continue

        path = Path(root) / file

        try:
            text = path.read_text(
                encoding="utf-8",
                errors="ignore",
            )
        except Exception:
            continue

        lower = path.name.lower()

        if any(k in lower for k in AUTH_FILE_HINTS):
            auth_files.append(str(path.relative_to(ROOT)))

        lines = text.splitlines()

        for lineno, line in enumerate(lines, start=1):

            for term in SEARCH_TERMS:
                if term in line:
                    results[term].append({
                        "file": str(path.relative_to(ROOT)),
                        "line": lineno,
                        "text": line.strip()
                    })

        for patt in ROUTE_PATTERNS:
            for m in patt.finditer(text):

                route = m.group(2)

                if (
                    "login" in route.lower()
                    or "kite" in route.lower()
                    or "zerodha" in route.lower()
                ):
                    login_routes.append({
                        "file": str(path.relative_to(ROOT)),
                        "route": route
                    })

                if (
                    "callback" in route.lower()
                    or "redirect" in route.lower()
                    or "token" in route.lower()
                ):
                    callback_routes.append({
                        "file": str(path.relative_to(ROOT)),
                        "route": route
                    })

        for m in IMPORT_PATTERN.finditer(text):
            mod = m.group(1) or m.group(2)
            imports.append({
                "file": str(path.relative_to(ROOT)),
                "module": mod,
            })

##############################################################

missing_imports = []

for item in imports:

    mod = item["module"]

    if mod.startswith("backend"):

        module_path = ROOT / (mod.replace(".", "/") + ".py")

        package_path = ROOT / mod.replace(".", "/")

        if not module_path.exists() and not package_path.exists():
            missing_imports.append(item)

##############################################################

md = []

md.append("# Zerodha Authentication Audit\n")

md.append("## Authentication Files\n")

if auth_files:
    for f in sorted(auth_files):
        md.append(f"- {f}")
else:
    md.append("_None found_")

md.append("\n---\n")

for term in SEARCH_TERMS:

    md.append(f"## {term}\n")

    if results[term]:

        for r in results[term]:

            md.append(
                f"- {r['file']}:{r['line']}\n"
                f"  `{r['text']}`"
            )

    else:

        md.append("NOT FOUND")

    md.append("")

md.append("---\n")

md.append("## Login Routes\n")

if login_routes:
    for r in login_routes:
        md.append(f"- {r['route']} ({r['file']})")
else:
    md.append("NOT FOUND")

md.append("\n---\n")

md.append("## Callback Routes\n")

if callback_routes:
    for r in callback_routes:
        md.append(f"- {r['route']} ({r['file']})")
else:
    md.append("NOT FOUND")

md.append("\n---\n")

md.append("## Missing Imports\n")

if missing_imports:

    for m in missing_imports:

        md.append(
            f"- {m['file']} imports `{m['module']}` "
            f"(NOT FOUND)"
        )

else:

    md.append("No missing imports detected.")

md.append("\n---\n")

md.append("## Summary\n")

md.append(f"- Authentication files: {len(auth_files)}")
md.append(f"- Login routes: {len(login_routes)}")
md.append(f"- Callback routes: {len(callback_routes)}")
md.append(f"- Missing imports: {len(missing_imports)}")

(REPORT_DIR / "zerodha_auth_audit.md").write_text(
    "\n".join(md),
    encoding="utf-8",
)

json.dump(
    {
        "authentication_files": auth_files,
        "login_routes": login_routes,
        "callback_routes": callback_routes,
        "missing_imports": missing_imports,
        "matches": results,
    },
    open(
        REPORT_DIR / "zerodha_auth_audit.json",
        "w",
        encoding="utf-8",
    ),
    indent=2,
)

print("=" * 70)
print("ZERODHA AUTHENTICATION AUDIT COMPLETE")
print("=" * 70)
print()
print(f"Markdown Report : {REPORT_DIR/'zerodha_auth_audit.md'}")
print(f"JSON Report     : {REPORT_DIR/'zerodha_auth_audit.json'}")
print()
print("Read-only audit completed.")