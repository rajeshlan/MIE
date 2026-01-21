# dashboard/loaders/trust_loader.py

from execution.trust_store import StrategyRegimeTrustStore


def load_trust():
    # Dashboard must always reflect LIVE trust state
    store = StrategyRegimeTrustStore.load(mode="LIVE")
    return store.store
