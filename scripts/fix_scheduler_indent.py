"""Fix indentation in scheduler_runtime.py register_jobs method."""
from pathlib import Path

p = Path("backend_v2/layer2_runtime/scheduler_runtime.py")
t = p.read_text(encoding="utf-8")

old = 'self.scheduler.register_job("market_open", self.run_market_open, depends_on=[])\n        self.scheduler.register_job("prediction_cycle"'
new = '        self.scheduler.register_job("market_open", self.run_market_open, depends_on=[])\n        self.scheduler.register_job("prediction_cycle"'

if old in t:
    t = t.replace(old, new)
    p.write_text(t, encoding="utf-8")
    print("fixed market_open indentation")
else:
    print("pattern not found - checking current state")
    # Show the register_jobs region
    for i, line in enumerate(t.splitlines(), 1):
        if "register_jobs" in line or "market_open" in line or "prediction_cycle" in line:
            print(f"{i}: [{line}]")
