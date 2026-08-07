"""Report writer — structured validation_report.{json,md,html}.

Phase 0 — stdlib-only. Writes the aggregated validation report to
``governance/artifacts/ci/`` in three forms: machine-consumable JSON, human
Markdown, and browsable HTML.
"""

from __future__ import annotations

import html
import json
import os
from typing import Dict, Any

from .models import ValidationReport

_GOVERNANCE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CI_DIR = os.path.join(_GOVERNANCE_ROOT, "artifacts", "ci")


def write_report(report: ValidationReport) -> Dict[str, str]:
    """Write JSON, MD and HTML reports. Returns a map of format -> path."""
    os.makedirs(CI_DIR, exist_ok=True)
    data = report.to_dict()

    json_path = os.path.join(CI_DIR, "validation_report.json")
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)

    md_lines = ["# Governance Validation Report", "",
                f"- **ERROR/CRITICAL:** {data['error_count']}",
                f"- **WARNING:** {data['warning_count']}",
                f"- **INFO:** {data['info_count']}", ""]
    if data["findings"]:
        md_lines.append("## Findings")
        md_lines.append("")
        md_lines.append("| Severity | Rule | Message | Registry |")
        md_lines.append("|----------|------|---------|----------|")
        for f in data["findings"]:
            md_lines.append(
                f"| {f['severity']} | {f['rule']} | {f['message']} | {f['registry'] or ''} |")
        md_lines.append("")
    md_path = os.path.join(CI_DIR, "validation_report.md")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(md_lines))

    html_rows = []
    for f in data["findings"]:
        html_rows.append(
            "<tr>"
            f"<td>{html.escape(str(f['severity']))}</td>"
            f"<td>{html.escape(str(f['rule']))}</td>"
            f"<td>{html.escape(str(f['message']))}</td>"
            f"<td>{html.escape(str(f['registry'] or ''))}</td>"
            f"<td>{html.escape(str(f['entry_id'] or ''))}</td>"
            "</tr>")
    html_doc = (
        "<!DOCTYPE html><html><head><meta charset='utf-8'>"
        "<title>Governance Validation Report</title></head><body>"
        "<h1>Governance Validation Report</h1>"
        f"<p>ERROR/CRITICAL: {data['error_count']} | WARNING: "
        f"{data['warning_count']} | INFO: {data['info_count']}</p>"
        "<table border='1'><thead><tr><th>Severity</th><th>Rule</th>"
        "<th>Message</th><th>Registry</th><th>Entry</th></tr></thead><tbody>"
        + "".join(html_rows) +
        "</tbody></table></body></html>")
    html_path = os.path.join(CI_DIR, "validation_report.html")
    with open(html_path, "w", encoding="utf-8") as fh:
        fh.write(html_doc)

    return {"json": json_path, "md": md_path, "html": html_path}
