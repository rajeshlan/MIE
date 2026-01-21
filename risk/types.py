# risk/types.py

from dataclasses import dataclass


@dataclass
class RiskDecision:
    allowed: bool
    size: float
