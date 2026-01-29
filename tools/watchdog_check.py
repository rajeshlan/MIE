import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

# ==========================================
# WATCHDOG CONFIG
# ==========================================
HEARTBEAT_FILE = Path("telemetry/engine_heartbeat.json")
MAX_STALE_SECONDS = 300  # 5 minutes

# ==========================================
# ENGINE START COMMAND (POWERSHELL)
# ==========================================
ENGINE_COMMAND = [
    "powershell",
    "-ExecutionPolicy",
    "Bypass",
    "-File",
    "E:\\Rajesh\\Projects\\market_intelligence_engine\\run_live_engine.ps1"
]

# ==========================================
# HEARTBEAT HELPERS
# ==========================================
def read_heartbeat():
    if not HEARTBEAT_FILE.exists():
        return None

    try:
        with HEARTBEAT_FILE.open() as f:
            return json.load(f)
    except Exception:
        return None


def heartbeat_age_seconds(hb):
    try:
        ts = datetime.fromisoformat(hb["timestamp"])
        now = datetime.now(timezone.utc)
        return (now - ts).total_seconds()
    except Exception:
        return None


# ==========================================
# ENGINE CONTROL
# ==========================================
def restart_engine():
    subprocess.Popen(
        ENGINE_COMMAND,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NEW_CONSOLE,
    )


# ==========================================
# MAIN WATCHDOG LOGIC
# ==========================================
def main():
    hb = read_heartbeat()

    if not hb:
        print("WATCHDOG: No heartbeat found — restarting engine")
        restart_engine()
        return

    age = heartbeat_age_seconds(hb)

    if age is None or age > MAX_STALE_SECONDS:
        print(f"WATCHDOG: Heartbeat stale ({age}s) — restarting engine")
        restart_engine()
    else:
        print(f"WATCHDOG: Engine healthy ({int(age)}s ago)")


if __name__ == "__main__":
    main()
