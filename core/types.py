from enum import Enum


class Verdict(Enum):
    APPROVE = "APPROVE"
    BLOCK = "BLOCK"
    SKIP = "SKIP"
    IDLE = "IDLE"
