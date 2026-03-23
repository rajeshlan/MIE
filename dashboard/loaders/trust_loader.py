# dashboard/loaders/trust_loader.py

from attribution.trust_store import StrategyRegimeTrustStore


def load_trust():
    try:
        replay = StrategyRegimeTrustStore.load(mode="REPLAY")
        live = StrategyRegimeTrustStore.load(mode="LIVE_DRY_RUN")
        trust_map = {}
        for mode_name, src in (("REPLAY", replay), ("LIVE_DRY_RUN", live)):
            for strategy, regimes in src.store.items():
                for regime, stats in regimes.items():
                    trust_map[f"{strategy}|{regime}|{mode_name}"] = {
                        "count": stats.get("samples", stats.get("trades", 0) or 0),
                        "wins": stats.get("wins", 0),
                        "trust": stats.get("trust", 0.0),
                    }
        return trust_map
    except Exception:
        return {}
