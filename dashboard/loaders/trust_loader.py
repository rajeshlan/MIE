# dashboard/loaders/trust_loader.py

from execution.trust_store import TrustStore


def load_trust():
    try:
        store = TrustStore()
        snapshot = store.snapshot()
        return snapshot if snapshot else {}
    except Exception:
        return {}
