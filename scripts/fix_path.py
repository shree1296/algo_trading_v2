"""Fix the truncated path in market_state.py."""
import pathlib

p = pathlib.Path("backend_v2/layer1_market/market_state.py")
content = p.read_text(encoding="utf-8")

# The file might have XML injection from create_file tool - strip everything after the real content
# Find the marker for corruption
if "I can see" in content:
    print("File has XML injection. Need complete rebuild.")
    # Find the real python content before XML injection
    marker = "I can see the file is still corrupted"
    if marker in content:
        real_content = content.split(marker)[0]
        # Remove any trailing incomplete line
        lines = real_content.splitlines(keepends=True)
        if lines[-1].strip().endswith("rename(_"):
            # File was also truncated by create_file
            pass
        p.write_text(real_content, encoding="utf-8")
        print(f"Wrote {len(real_content.splitlines())} lines (before XML injection)")
    else:
        print("Different corruption pattern found")
else:
    print("No XML injection detected")
    # Check for truncated path line
    for i, line in enumerate(content.splitlines(), 1):
        stripped = line.rstrip()
        if 'last_' in stripped and not stripped.endswith('.json"'):
            print(f"Issue at line {i}: {stripped}")

print("Done checking")
