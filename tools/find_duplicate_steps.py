import re
from pathlib import Path
from collections import defaultdict

layers = defaultdict(dict)

# Support files are not validators and must not participate in duplicate-step detection.
SUPPORT_SUFFIXES = (
    "_contracts.py",
    "_constants.py",
    "_config.py",
    "_helpers.py",
    "_utils.py",
)

for file in Path("backend/tests").rglob("*.py"):
    # Exclude support/contract/helper modules before any step-number extraction.
    if any(file.name.endswith(suffix) for suffix in SUPPORT_SUFFIXES):
        continue

    # Only treat *validator modules* as steps.
    # Validator patterns:
    #   - step_*_validator.py
    #   - layer*_validator.py
    if not (file.name.startswith("step_") and file.name.endswith("_validator.py")):
        continue

    layer_match = re.search(r"layer(\d+)", str(file).lower())
    step_match = re.search(r"step_(\d+)", file.name.lower())

    if layer_match and step_match:
        layer = layer_match.group(1)
        step = step_match.group(1)

        if step in layers[layer]:
            print(f"\nDUPLICATE STEP {step} in layer {layer}")
            print("   ", layers[layer][step])
            print("   ", file)
        else:
            layers[layer][step] = file

