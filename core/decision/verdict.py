from enum import Enum


class Verdict(str, Enum):
    EXECUTE = "EXECUTE"
    WAIT = "WAIT"
    BLOCK = "BLOCK"
