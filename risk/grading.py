# risk/grading.py

from attribution.store import SetupAttributionStore

# --------------------------------------------------
# 🧠 PHASE-22 — SHARED ATTRIBUTION STORE (READ-ONLY)
# --------------------------------------------------
_attribution = SetupAttributionStore()


def grade_setup(decision: dict) -> str:
    """
    Grades setup quality based purely on confidence,
    with a soft, attribution-aware upgrade (Phase-22).

    ❌ No downgrades
    ❌ No blocking
    ❌ No confidence changes
    """

    confidence = decision.get("confidence")

    if confidence is None:
        return "F"

    try:
        confidence = float(confidence)
    except (TypeError, ValueError):
        return "F"

    # --------------------------------------------------
    # 🔢 BASE GRADE (UNCHANGED LOGIC)
    # --------------------------------------------------
    if confidence >= 0.8:
        grade = "A"
    elif confidence >= 0.65:
        grade = "B"
    elif confidence >= 0.5:
        grade = "C"
    else:
        grade = "F"

    # --------------------------------------------------
    # 🧠 PHASE-22 — ATTRIBUTION-AWARE GRADE UPGRADE
    # --------------------------------------------------
    setup_id = decision.get("setup_id")

    if setup_id:
        trust = _attribution.get_trust_score(setup_id)

        # Max one-step upgrade only
        if grade == "C" and trust >= 0.62:
            grade = "B"
        elif grade == "B" and trust >= 0.65:
            grade = "A"

    return grade
