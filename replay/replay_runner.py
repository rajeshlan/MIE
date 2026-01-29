# replay/replay_runner.py

from replay.replay_engine import ReplayEngine
from execution.state.paper_trade_store import PaperTradeStore
from data.provider import MarketDataProvider


def run_replay(symbol: str):
    provider = MarketDataProvider(live=False)
    engine = ReplayEngine(provider=provider)

    trades = PaperTradeStore.get_by_symbol(symbol)

    for trade in trades:
        events = engine.replay_trade(trade)

        print(f"\n🔁 REPLAY — {symbol}")
        for e in events:
            print(
                f"{e.ts} | {e.event} | price={e.price} "
                f"{'| reason=' + e.reason if e.reason else ''}"
            )
