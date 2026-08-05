"""Analyze Dashboard component CSS classes to find which are missing/undefined."""
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")

DASH_DIR = os.path.join(os.getcwd(), "frontend", "src", "Dashboard")
CSS_DIR = os.path.join(DASH_DIR, "styles")

# Collect all className strings from .tsx files
class_pattern = re.compile(r'className\s*=\s*[{"\'`]([^"\'`]+)')
used_classes = set()

for root, _dirs, files in os.walk(DASH_DIR):
    for fname in files:
        if not fname.endswith(".tsx"):
            continue
        path = os.path.join(root, fname)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        for m in class_pattern.finditer(content):
            for token in m.group(1).split():
                token = token.strip()
                if token:
                    used_classes.add(token)

# Collect all CSS selectors defined in Dashboard styles
css_selectors = set()
for root, _dirs, files in os.walk(CSS_DIR):
    for fname in files:
        if not fname.endswith(".css"):
            continue
        path = os.path.join(root, fname)
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        # simple class selector extraction
        for m in re.finditer(r"\.([a-zA-Z][\w-]*)", content):
            css_selectors.add(m.group(1))

# Report
print("=== CSS CLASSES USED IN DASHBOARD COMPONENTS ===")
for c in sorted(used_classes):
    defined = c in css_selectors
    marker = "OK" if defined else "MISSING"
    print(f"[{marker}] .{c}")

print("\n=== CSS SELECTORS DEFINED IN dashboard.css ===")
for c in sorted(css_selectors):
    print(f"  .{c}")
