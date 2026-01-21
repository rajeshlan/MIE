# execution/shadow_outcome_logger.py

import json
from pathlib import Path
from datetime import datetime

from attribution.trust_updater import update_trust_from_shadow
from attribution.probation_engine import process_shadow_outcome
from storage.trade_log import append_trade  # ✅ PHASE-75 WIRING

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)


def log_shadow_outcome(outcome: dict, trust_store):
    if not outcome:
        return

    payload = {
        **outcome,
        "logged_at": datetime.utcnow().isoformat(),
    }

    # --------------------------------------------------
    # Persist raw shadow outcome (existing behavior)
    # --------------------------------------------------
    file = LOG_DIR / "shadow_outcomes.jsonl"
    with file.open("a", encoding="utf-8") as f:
        f.write(json.dumps(payload, default=str) + "\n")

    # --------------------------------------------------
    # 🔥 TRUST UPDATE HOOK (existing)
    # --------------------------------------------------
    update_trust_from_shadow(outcome, mode=outcome.get("mode", "REPLAY"))

    # --------------------------------------------------
    # 🧪 PHASE-78 — PROBATION ENGINE HOOK (NEW)
    # --------------------------------------------------
    process_shadow_outcome(outcome, trust_store)

    # --------------------------------------------------
    # 📊 PHASE-75 — PERFORMANCE ATTRIBUTION HOOK
    # --------------------------------------------------
    mode = outcome.get("mode", "REPLAY")
    append_trade(outcome, mode=mode)
