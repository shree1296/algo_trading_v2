"""Fix the dedented test_snapshot_returns_copy in test_dead_letter.py."""
path = r"c:/Users/Romala/algo_trading_v2/backend_v2/tests/eventbus/test_dead_letter.py"
with open(path, "r", encoding="utf-8") as fh:
    lines = fh.readlines()

out = []
replaced = False
for line in lines:
    if line.startswith("def test_snapshot_returns_copy(self):"):
        out.append("    def test_snapshot_returns_copy(self):\n")
        replaced = True
    else:
        out.append(line)

with open(path, "w", encoding="utf-8") as fh:
    fh.writelines(out)
print("replaced:", replaced)
