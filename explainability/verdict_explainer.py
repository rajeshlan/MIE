from core.types import Verdict

def explain_verdict(verdict, notes=None):
    notes = notes or []

    if verdict == Verdict.APPROVE:
        return {
            "summary": "Trade approved — all conditions satisfied",
            "details": notes
        }

    if verdict == Verdict.BLOCK:
        return {
            "summary": "Trade blocked — risk or structure invalid",
            "details": notes
        }

    if verdict == Verdict.SKIP:
        return {
            "summary": "No trade — market conditions not actionable",
            "details": notes
        }

    return {
        "summary": "Unknown verdict",
        "details": notes
    }
