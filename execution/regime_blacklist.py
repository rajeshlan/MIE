# execution/regime_blacklist.py

from pathlib import Path
import json

DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)

BLACKLIST_FILE = DATA_DIR / "regime_blacklist.json"


class RegimeBlacklist:
    def __init__(self):
        self.blacklist = {}

        if BLACKLIST_FILE.exists():
            with open(BLACKLIST_FILE, "r") as f:
                self.blacklist = json.load(f)

    def save(self):
        with open(BLACKLIST_FILE, "w") as f:
            json.dump(self.blacklist, f, indent=2)

    def is_blacklisted(self, strategy: str, regime: str) -> bool:
        return (
            strategy in self.blacklist
            and regime in self.blacklist[strategy]
        )

    def add(self, strategy: str, regime: str, reason: str):
        self.blacklist.setdefault(strategy, {})
        self.blacklist[strategy][regime] = reason
        self.save()
        print(f"⛔ BLACKLISTED {strategy} in {regime} — {reason}")
