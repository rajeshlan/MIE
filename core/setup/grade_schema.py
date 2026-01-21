from enum import Enum


class SetupGrade(str, Enum):
    A_PLUS = "A+"
    A = "A"
    B = "B"
    SKIP = "SKIP"


GRADE_THRESHOLDS = {
    SetupGrade.A_PLUS: 0.85,
    SetupGrade.A: 0.70,
    SetupGrade.B: 0.55,
}
