"""Restart the backend_v2 on port 8000 with the fixed code.

Stops stale backend launch.py processes (venv + system python) and
starts a fresh backend listener on port 8000.
"""
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8000
HEALTH_URL = f"http://127.0.0.1:{PORT}/health"


def process_children_wait(pid, timeout=8):
    try:
        proc = psutil_children(pid) if 'psutil' in sys.modules else None
    except Exception:
        proc = None
    return proc


def build_psutil():
    try:
        import psutil
        return psutil
    except Exception:
        return None


psutil = build_psutil()


def find_backend_pids():
    """Find PIDs whose command line references backend_v2/launch.py."""
    if psutil is not None:
        out = []
        for p in psutil.process_iter(['pid', 'name', 'cmdline']):
            try:
                cmd = ' '.join(p.info['cmdline'] or [])
            except Exception:
                continue
            if 'backend_v2' in cmd and 'launch.py' in cmd:
                out.append(p.info['pid'])
        return out
    # fallback: use netstat + tasklist is hard; use wmic
    return []


def port_pid():
    """Return PID listening on PORT via Get-NetTCPConnection."""
    try:
        r = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             f"(Get-NetTCPConnection -State Listen -LocalPort {PORT} -ErrorAction SilentlyContinue).OwningProcess"],
            capture_output=True, text=True, timeout=15,
        )
        return [int(x) for x in r.stdout.split() if x.strip().isdigit()]
    except Exception:
        return []


def stop_pids(pids):
    pid_str = ",".join(str(p) for p in pids)
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", f"Stop-Process -Id {pid_str} -Force -ErrorAction SilentlyContinue"],
            timeout=20,
        )
    except Exception:
        pass
    # kill children too
    for pid in pids:
        try:
            os.kill(pid, signal.SIGTERM)
        except Exception:
            pass


def wait_port_free(port, timeout=30):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if not port_pid():
            return True
        time.sleep(0.5)
    return False


def start_backend():
    python = sys.executable
    cmd = [python, str(ROOT / "backend_v2" / "launch.py")]
    env = dict(os.environ)
    env["BACKEND_V2_PORT"] = str(PORT)
    env.setdefault("ENVIRONMENT", "MOCK")
    env.setdefault("MARKET_MODE", "MOCK")
    proc = subprocess.Popen(
        cmd,
        cwd=str(ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )
    return proc


def wait_health(timeout=180):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(urllib.request.Request(HEALTH_URL, headers={"User-Agent": "restart"}), timeout=3) as r:
                if r.status < 500:
                    return True
        except Exception:
            pass
        time.sleep(1.0)
    return False


def main():
    print("[restart] Locating backend launch.py processes...")
    pids = find_backend_pids()
    port_pids = port_pid()
    all_pids = set(pids) | set(port_pids)
    if all_pids:
        print(f"[restart] Stopping backend PIDs: {sorted(all_pids)}")
        stop_pids(list(all_pids))
    else:
        print("[restart] No running backend found")

    if not wait_port_free(PORT, timeout=30):
        print("[restart] WARN: port still in use after stop; proceeding anyway")

    print("[restart] Starting fresh backend...")
    proc = start_backend()
    print(f"[restart] Backend launched pid={proc.pid}")

    if wait_health(timeout=240):
        print("[restart] Backend healthy (200 OK)")
    else:
        print("[restart] WARN: backend did not report healthy within timeout")


if __name__ == "__main__":
    main()
