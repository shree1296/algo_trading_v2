import io

path = r"backend_v2/services/portfolio_service.py"
with io.open(path, "r", encoding="utf-8") as f:
    lines = f.readlines()

out = []
for i, line in enumerate(lines):
    s = line.rstrip("\n")
    # Fix 1: hedge_recommender lost its indentation
    if s == "self._hedge_recommender = HedgeRecommender()":
        out.append("        self._hedge_recommender = HedgeRecommender()\n")
        continue
    # Fix 2: probability line lost its indentation inside _analyze_portfolio dict
    if s == '"probability": self._portfolio_probability.calculate(payload),':
        out.append('                "probability": self._portfolio_probability.calculate(payload),\n')
        continue
    out.append(line)

with io.open(path, "w", encoding="utf-8", newline="\n") as f:
    f.writelines(out)

print("done")
