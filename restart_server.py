"""Phase 1.5 helper — restart the backend_v2 server cleanly.

- Finds the PID listening on 127.0.0.1:8000 and kills it.
- Starts the server detached with PYTHONIOENCODING=utf-8.
- Waits for /health to return 200.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
import urllib.request

HOST = "127.0.0.1"
PORT = 8000
HEALTH_URL = f"http://{HOST}:{PORT}/health"
LOG_PATH = os.path.join("backend_v2", "logs", "phase1_5_restart3.log")


def find_pid_on_port() -> int | None:
    """Return the PID listening on the target port (Windows)."""
    try:
        out = subprocess.check_output(
            ["netstat", "-ano"], text=True, errors="replace"
        )
        for line in out.splitlines():
            if f"{HOST}:{PORT}" in line and "LISTENING" in line:
                parts = line.split()
                if parts:
                    return int(parts[-1])
    except Exception:
        pass
    return None


def kill_pid(pid: int) -> bool:
    try:
        subprocess.run(["taskkill", "/PID", str(pid), "/F"], check=True)
        return True
    except Exception:
        return False


def wait_health(timeout: float = 120.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(HEALTH_URL, timeout=5) as r:
                if r.status == 200:
                    print(f"HEALTH HTTP {r.status}")
                    return True
        except Exception:
            pass
        time.sleep(3)
    print("HEALTH NOT REACHABLE")
    return False


def start_server() -> None:
    """Start the server detached via cmd with PYTHONIOENCODING=utf-8."""
    cmd = (
        "set PYTHONIOENCODING=utf-8&& cd /d "
        + os.getcwd()
        + f" && {sys.executable} backend_v2\\launch.py > {LOG_PATH} 2>&1"
    )
    subprocess.Popen(
        ["cmd.exe", "/c", cmd],
        creationflags=getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        | getattr(subprocess, "DETACHED_PROCESS", 0),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
    )
    print(f"Server start command issued. Log -> {LOG_PATH}")


def main() -> None:
    pid = find_pid_on_port()
    if pid is not None:
        print(f"Killing existing server PID {pid}")
        kill_pid(pid)
        time.sleep(2)
    else:
        print("No existing server on port 8000")

    start_server()
    ok = wait_health()
    if not ok:
        print("Server did not become healthy — check log:", LOG_PATH)
        sys.exit(1)
    print("Server is UP.")


if __name__ == "__main__":
    main()

