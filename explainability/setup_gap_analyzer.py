"""
PHASE-15 — SETUP GAP ANALYZER

Purpose:
- Explain WHY a setup was graded C or B
- Identify what is missing to upgrade it
- Provide structured upgrade hints (no opinions)

This module does NOT approve or block.
It only explains gaps.
"""


def analyze_setup_gaps(decision: dict) -> list[str]:
    """
    Returns a list of human-readable gap explanations.
    """

    gaps = []

    signal = decision.get("signal")
    confidence = decision.get("confidence", 0.0)
    regime = decision.get("regime")
    grade = decision.get("setup_grade") or decision.get("grade")
    strength = decision.get("strength")

    # --------------------------------------------------
    # 1️⃣ LOW CONFIDENCE GAP
    # --------------------------------------------------
    if confidence < 0.6:
        gaps.append(
            f"Low confidence ({confidence:.2f}) — needs stronger momentum confirmation"
        )

    # --------------------------------------------------
    # 2️⃣ STRENGTH GAP
    # --------------------------------------------------
    if strength in ("weak", None):
        gaps.append("Signal strength is weak — no impulsive move detected")

    # --------------------------------------------------
    # 3️⃣ REGIME MISALIGNMENT
    # --------------------------------------------------
    if regime == "RANGING" and signal in ("BUY", "SELL"):
        gaps.append("Directional trade inside ranging regime")

    # --------------------------------------------------
    # 4️⃣ GRADE-SPECIFIC GAPS
    # --------------------------------------------------
    if grade == "C":
        gaps.append("Missing higher-timeframe bias alignment")
        gaps.append("No structural confluence (trend / break / continuation)")

    if grade == "B":
        gaps.append("Good setup but lacks confirmation for A-grade entry")

    # --------------------------------------------------
    # 5️⃣ FALLBACK
    # --------------------------------------------------
    if not gaps:
        gaps.append("No major gaps detected")

    return gaps
