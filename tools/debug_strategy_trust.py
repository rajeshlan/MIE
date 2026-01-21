# tools/debug_strategy_trust.py python -m tools.debug_strategy_trust


from attribution.strategy_trust_store import StrategyTrustStore

store = StrategyTrustStore()

print("\n📊 STRATEGY TRUST SNAPSHOT\n")
for k, v in store.snapshot().items():
    print(f"{k} => trust={v}")
