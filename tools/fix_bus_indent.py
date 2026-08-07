"""Fix the dedented object.__setattr__ line in backend_v2/eventbus/bus.py."""
import io

path = r"c:/Users/Romala/algo_trading_v2/backend_v2/eventbus/bus.py"
with open(path, "r", encoding="utf-8") as fh:
    lines = fh.readlines()

out = []
replaced = False
for line in lines:
    if line.startswith('object.__setattr__(envelope, "processing_time", time.time())'):
        out.append('        object.__setattr__(envelope, "processing_time", time.time())\n')
        replaced = True
    else:
        out.append(line)

with open(path, "w", encoding="utf-8") as fh:
    fh.writelines(out)

print("replaced:", replaced)
