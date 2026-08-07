"""Fix the dedented bus.subscribe line in test_bus.py."""
path = r"c:/Users/Romala/algo_trading_v2/backend_v2/tests/eventbus/test_bus.py"
with open(path, "r", encoding="utf-8") as fh:
    lines = fh.readlines()

out = []
replaced = False
for line in lines:
    if line.startswith('bus.subscribe("EVENT.SCANNER.HIT", on_event)'):
        out.append('        bus.subscribe("EVENT.SCANNER.HIT", on_event)\n')
        replaced = True
    else:
        out.append(line)

with open(path, "w", encoding="utf-8") as fh:
    fh.writelines(out)
print("replaced:", replaced)
