from pathlib import Path
from datetime import datetime
import threading

LOG_FILE = Path("backend_v2/logs/index_tick_diagnostics.txt")
LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

_lock = threading.Lock()

def log_index(msg):
    with _lock:
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"{datetime.now()} | {msg}\n")
            f.flush()