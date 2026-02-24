# core/approval_gate.py

from typing import Dict


CONFIDENCE_THRESHOLD = 0.50
ALLOWED_GRADES = {"A", "B", "C"}


def evaluate(decision: Dict, *, mode: str) -> Dict:
    """
    READ-ONLY approval gate.

    Returns a gate annotation dict:
    {
        approved: bool,
        gate_reason: str,
        gate: str
    }
    """

    verdict = decision.get("verdict")
    confidence = decision.get("confidence")
    grade = decision.get("setup_grade") or decision.get("grade")
    reason = decision.get("reason", "")

    # ==================================================
    # PHASE-135 — REVIVAL-AWARE APPROVAL
    # ==================================================
    if decision.get("revival_mode") and confidence is not None:
        confidence *= 0.85  # soft relaxation, NOT bypass

    # ---------------------------
    # 🧪 REPLAY OVERRIDE
    # ---------------------------
    if mode == "REPLAY":
        return {
            "approved": verdict == "APPROVE",
            "gate_reason": "REPLAY_OVERRIDE",
            "gate": "replay",
        }

    # ---------------------------
    # ❌ Verdict must be APPROVE
    # ---------------------------
    if verdict != "APPROVE":
        return {
            "approved": False,
            "gate_reason": "VERDICT_NOT_APPROVE",
            "gate": "verdict",
        }

    # ---------------------------
    # ❌ Confidence check
    # ---------------------------
    if confidence is None or confidence < CONFIDENCE_THRESHOLD:
        return {
            "approved": False,
            "gate_reason": "LOW_CONFIDENCE",
            "gate": "confidence",
        }

    # ---------------------------
    # ❌ Setup grade check
    # ---------------------------
    if grade not in ALLOWED_GRADES:
        return {
            "approved": False,
            "gate_reason": "LOW_SETUP_GRADE",
            "gate": "grade",
        }

    # ---------------------------
    # ✅ PASS
    # ---------------------------
    return {
        "approved": True,
        "gate_reason": "PASSED",
        "gate": "approval",
    }
