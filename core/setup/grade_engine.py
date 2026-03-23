# core/setup/grade_engine.py

from core.setup.grade_schema import SetupGrade, GRADE_THRESHOLDS
from signals.entry_filter import validate_ltf_entry

class SetupGradeEngine:
    """
    PHASE-111 — SETUP GRADE ENGINE (V2 Refined)
    
    Evaluates signal quality with strict regime-aware thresholds.
    Fixes NULL dashboard values by explicitly mapping setup_grade and reason.
    """

    def evaluate(
        self,
        signal: dict,
        regime: dict,
        confidence: float
    ) -> dict:
        """
        Returns setup grade, score, and final confidence verdict with strict floors.
        """

        # --------------------------------------------------
        # 🛡️ 1. HARD FILTER (LTF Validation)
        # --------------------------------------------------
        if not validate_ltf_entry(
            signal["signal"],
            regime.get("trend"),
            atr=signal.get("atr"),
            price=signal.get("price"),
        ):
            print(f"⛔ [GRADE ENGINE] {signal.get('symbol')} | Failed LTF Entry Validation")
            return None

        score = 0.0
        reasons = []

        # --------------------------------------------------
        # ⚖️ 2. SCORING LOGIC
        # --------------------------------------------------
        
        # Trend alignment (30% weight)
        is_bull_match = regime.get("trend") == "BULL" and signal["signal"] == "BUY"
        is_bear_match = regime.get("trend") == "BEAR" and signal["signal"] == "SELL"
        
        if is_bull_match or is_bear_match:
            score += 0.3
            reasons.append("Trend aligned")
        else:
            reasons.append("Trend mismatch")

        # Volatility regime (20% weight)
        if regime.get("volatility") == "EXPANSION":
            score += 0.2
            reasons.append("Volatility expansion")
        else:
            reasons.append("Volatility compressed")

        # Confidence contribution (30% weight)
        score += min(confidence, 1.0) * 0.3
        reasons.append(f"BaseConf({confidence:.2f})")

        # Risk approval (20% weight)
        if signal.get("approved"):
            score += 0.2
            reasons.append("Risk approved")

        # --------------------------------------------------
        # 🔍 3. GRADE DETERMINATION
        # --------------------------------------------------
        if score >= GRADE_THRESHOLDS[SetupGrade.A_PLUS]:
            grade = SetupGrade.A_PLUS
        elif score >= GRADE_THRESHOLDS[SetupGrade.A]:
            grade = SetupGrade.A
        elif score >= GRADE_THRESHOLDS[SetupGrade.B]:
            grade = SetupGrade.B
        else:
            grade = SetupGrade.SKIP

        # --------------------------------------------------
        # 🚀 4. CONFIDENCE BOOST (Grade-Based)
        # --------------------------------------------------
        boosted_confidence = confidence
        
        if grade == SetupGrade.A_PLUS:
            boosted_confidence += 0.15
            reasons.append("A+ Boost")
        elif grade == SetupGrade.A:
            boosted_confidence += 0.1
            reasons.append("A Boost")
        elif grade == SetupGrade.B:
            boosted_confidence += 0.05
            reasons.append("B Boost")

        # Final clamped confidence
        final_confidence = min(round(boosted_confidence, 3), 1.0)

        # --------------------------------------------------
        # 🚫 5. MIN CONFIDENCE FLOOR
        # --------------------------------------------------
        if confidence < 0.55:
            reasons.append("LOW_CONF_BLOCK")
            return {
                "setup_grade": SetupGrade.SKIP, # FIX: Key mapping
                "grade": SetupGrade.SKIP,
                "score": round(score, 2),
                "confidence": final_confidence,
                "verdict": "REJECT",
                "reason": "Below 0.55 confidence floor", # FIX: String mapping
                "reasons": reasons
            }

        # --------------------------------------------------
        # 🧠 6. SMART THRESHOLDS
        # --------------------------------------------------
        regime_name = regime.get("name", "DEAD")
        
        if regime_name == "TRENDING":
            threshold = 0.65
        elif regime_name == "RANGING":
            threshold = 0.60
        else:
            threshold = 0.62

        verdict = "APPROVE" if final_confidence >= threshold else "REJECT"
        
        # Final formatting for the dashboard ledger
        reason_string = " | ".join(reasons)
        if verdict == "REJECT":
            reason_string += f" (Score {final_confidence} < {threshold})"

        return {
            "setup_grade": grade,      # 🎯 FIX: Matches Dashboard Key
            "grade": grade,            # Keep for backward compatibility
            "score": round(score, 2),
            "confidence": final_confidence,
            "verdict": verdict,
            "threshold_used": threshold,
            "reason": reason_string,    # 🎯 FIX: Matches Dashboard Key
            "reasons": reasons         # Keep as list for internal logic
        }
