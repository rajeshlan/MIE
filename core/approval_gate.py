# core/approval_gate.py

from typing import Dict

# --------------------------------------------------
# ✅ FIX 2: LOWERED THRESHOLD (From 0.50 -> 0.40)
# --------------------------------------------------
# This allows fallback/rescued signals to pass through 
# the final validation layer.
CONFIDENCE_THRESHOLD = 0.40
ALLOWED_GRADES = {"A", "B", "C", "D"}  # Added 'D' for high-volatility setups


def evaluate(decision: Dict, *, mode: str) -> Dict:
    """
    READ-ONLY approval gate.
    Acts as the final sanity check before Risk Evaluation.

    Returns a gate annotation dict:
    {
        "approved": bool,
        "gate_reason": str,
        "gate": str
    }
    """

    verdict = decision.get("verdict")
    confidence = decision.get("confidence")
    grade = decision.get("setup_grade") or decision.get("grade")
    
    # Ensure grade is treated as a string for comparison
    grade = str(grade).upper() if grade else "N/A"

    # ==================================================
    # PHASE-135 — REVIVAL-AWARE APPROVAL
    # ==================================================
    # If the system is in recovery/revival, we apply a slight 
    # multiplier but ensure it doesn't nullify the signal.
    if decision.get("revival_mode") and confidence is not None:
        confidence *= 0.85  

    # ---------------------------
    # 🧪 REPLAY OVERRIDE
    # ---------------------------
    if mode == "REPLAY":
        return {
            "approved": verdict in ["APPROVE", "FALLBACK_APPROVE"],
            "gate_reason": "REPLAY_OVERRIDE",
            "gate": "replay",
        }

    # ---------------------------
    # ❌ Verdict check
    # ---------------------------
    # Support both standard and fallback approvals from SignalEngine
    if verdict not in ["APPROVE", "FALLBACK_APPROVE"]:
        return {
            "approved": False,
            "gate_reason": f"VERDICT_REJECTED: {verdict}",
            "gate": "verdict",
        }

    # ---------------------------
    # ❌ Confidence check
    # ---------------------------
    if confidence is None or confidence < CONFIDENCE_THRESHOLD:
        return {
            "approved": False,
            "gate_reason": f"LOW_CONFIDENCE: {confidence}",
            "gate": "confidence",
        }

    # ---------------------------
    # ❌ Setup grade check
    # ---------------------------
    if grade not in ALLOWED_GRADES:
        return {
            "approved": False,
            "gate_reason": f"UNACCEPTABLE_GRADE: {grade}",
            "gate": "grade",
        }

    # ---------------------------
    # ✅ PASS
    # ---------------------------
    return {
        "approved": True,
        "gate_reason": "PASSED_FINAL_GATE",
        "gate": "approval",
    }
