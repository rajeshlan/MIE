from grading.rubric import grade_from_score
from grading.types import SetupGrade


class SetupGradeEngine:
    def evaluate(self, signal, confidence: float, regime: dict):
        notes = []
        score = 0.0

        # 1️⃣ Signal existence
        if signal is None:
            notes.append("No valid signal")
            return {
                "grade": SetupGrade.D,
                "score": 0.0,
                "notes": notes
            }

        score += confidence * 0.6

        # 2️⃣ Regime alignment
        if regime.get("expansion"):
            score += 0.25
        else:
            notes.append("Market compressed")

        # 3️⃣ Trend bias
        if regime.get("htf_bias") == signal:
            score += 0.15
        else:
            notes.append("HTF bias not aligned")

        grade_letter = grade_from_score(score)

        return {
            "grade": SetupGrade(grade_letter),
            "score": round(score, 2),
            "notes": notes
        }
