# tools/project_trust.py

from execution.trust_projection_engine import TrustProjectionEngine
from attribution.trust_store import StrategyRegimeTrustStore
from execution.shadow_outcome_aggregator import ShadowOutcomeAggregator


def main():
    print("\n🧠 TRUST PROJECTION — DRY RUN\n")

    trust_store = StrategyRegimeTrustStore.load(mode="REPLAY")
    aggregator = ShadowOutcomeAggregator()

    shadow_outcomes = aggregator.load_exits()

    if not shadow_outcomes:
        print("No shadow exits available yet.")
        return

    engine = TrustProjectionEngine(trust_store)
    projections = engine.project(shadow_outcomes)

    if not projections:
        print("No trust projections available.")
        return

    for p in projections:
        sign = "+" if p.delta >= 0 else ""
        print(
            f"{p.strategy} | {p.regime}\n"
            f"  current   : {p.current}\n"
            f"  projected : {p.projected}  ({sign}{p.delta})\n"
            f"  samples   : {p.samples}\n"
        )


if __name__ == "__main__":
    main()
