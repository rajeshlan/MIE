import json
import os
import tempfile
import time
import logging
from pathlib import Path
from datetime import datetime, timezone
from threading import Lock

# Configuration
DECISION_FILE = Path("telemetry/decision_log.json")
MAX_DECISIONS = 300
_LOCK = Lock()

logger = logging.getLogger("MIE")

# ==================================================
# 🧠 ULTRA-PRO ATOMIC WRITE (Windows-Safe)
# ==================================================
def atomic_write(path: str, data: list, retries: int = 5, delay: float = 0.2):
    """
    Writes JSON data to a temporary file and replaces the original.
    Prevents file corruption during crashes or simultaneous access.
    """
    directory = os.path.dirname(path)
    if directory:
        os.makedirs(directory, exist_ok=True)

    # Create a secure temporary file
    fd, temp_path = tempfile.mkstemp(dir=directory, suffix=".tmp")

    try:
        with os.fdopen(fd, "w") as tmp:
            json.dump(data, tmp, indent=2)

        # Attempt to replace the target file with the temp file
        for attempt in range(retries):
            try:
                # os.replace is atomic on Unix and handles overwriting on Windows
                os.replace(temp_path, path)
                return
            except PermissionError:
                # Windows often throws PermissionError if the file is being indexed/read
                if attempt < retries - 1:
                    time.sleep(delay)
                else:
                    logger.error(f"❌ atomic_write failed after {retries} retries: {path}")

    except Exception as e:
        logger.error(f"❌ Failed to write decision log: {e}")
    finally:
        # Cleanup temp file if replace failed
        if os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except Exception:
                pass


class DecisionJournal:
    """
    Standardized Journal for recording every strategy decision made.
    This is called ALWAYS, regardless of debug status.
    """

    @staticmethod
    def _load() -> list:
        if not DECISION_FILE.exists():
            return []

        try:
            return json.loads(DECISION_FILE.read_text(encoding="utf-8"))
        except Exception:
            # If file is corrupted, return empty list to reset
            return []

    @classmethod
    def record(cls, decision: dict):
        """
        Main entry point to log a decision. 
        Ensures thread safety and persistence.
        """
        if not decision:
            return

        with _LOCK:
            entries = cls._load()

            # Construct the sanitized journal entry
            entry = {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "symbol": decision.get("symbol"),
                "timeframe": decision.get("timeframe"),
                "strategy": decision.get("strategy"),
                "signal": decision.get("signal"),
                "verdict": str(decision.get("verdict")), # Ensure string for JSON
                "confidence": decision.get("confidence"),
                "setup_grade": decision.get("setup_grade", "B"),
                "regime": decision.get("regime"),
                "approved": bool(decision.get("approved")),
                "block_reason": decision.get("block_reason"),
                "risk_allowed": decision.get("risk_allowed"),
                "final_action": decision.get("final_action"),
                "reason": decision.get("reason", "Auto-generated"),
                "flow_score": decision.get("flow_score", 0.0),
                "ict_mss": decision.get("ict_mss"),
                "lifecycle_state": decision.get("lifecycle_state", "NEW"),
                "entry": decision.get("entry"),
                "stop": decision.get("stop"),
                "target": decision.get("target"),
                "leverage": decision.get("leverage"),
            }

            entries.append(entry)
            
            # Keep log file size manageable
            if len(entries) > MAX_DECISIONS:
                entries = entries[-MAX_DECISIONS:]

            atomic_write(str(DECISION_FILE), entries)
            
            # Log to console for immediate visibility
            status = "✅ APPROVED" if entry["approved"] else f"❌ BLOCKED ({entry['block_reason']})"
            print(f"📒 JOURNAL RECORDED | {entry['symbol']} | {entry['verdict']} | {status}")


# Alias for easier imports in main pipelines
def log_decision(decision: dict):
    """Global helper to ensure record is called always."""
    DecisionJournal.record(decision)