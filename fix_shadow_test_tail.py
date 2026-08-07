"""
Fix the trailing indentation of the last test in
backend_v2/tests/test_shadow_prediction_validation.py.

The final `test_shadow_report_generator_emits_json_csv_and_markdown`
function's assert block lost indentation during surgical edits.
This rewrites the file with correct indentation.
"""

PATH = "backend_v2/tests/test_shadow_prediction_validation.py"

with open(PATH, "r", encoding="utf-8") as fh:
    content = fh.read()

# Fix the broken tail block.
old_tail = (
    '    report = report_generator.generate_report(trading_date="2026-07-04")\n'
    "\n"
    'assert report["trading_date"] == "2026-07-04"\n'
    '    assert report["total_predictions"] == 1\n'
    '    assert report["wins"] == 1\n'
    '    assert report["json_path"].endswith(".json")\n'
    '    assert report["csv_path"].endswith(".csv")\n'
    '    assert report["markdown_path"].endswith(".md")\n'
)

new_tail = (
    '    report = report_generator.generate_report(trading_date="2026-07-04")\n'
    "\n"
    '    assert report["trading_date"] == "2026-07-04"\n'
    '    assert report["total_predictions"] == 1\n'
    '    assert report["wins"] == 1\n'
    '    assert report["json_path"].endswith(".json")\n'
    '    assert report["csv_path"].endswith(".csv")\n'
    '    assert report["markdown_path"].endswith(".md")\n'
)

if old_tail in content:
    content = content.replace(old_tail, new_tail)
    print("Fixed tail block indentation.")
else:
    print("Target tail block not found — no change made.")

with open(PATH, "w", encoding="utf-8") as fh:
    fh.write(content)

print("Done.")
