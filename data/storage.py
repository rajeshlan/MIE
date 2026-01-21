# data/storage.py

from pathlib import Path
import json


class MarketDataStorage:
    """
    Storage layer for market context snapshots.
    """

    def __init__(self, base_dir: str = "storage"):
        self.base_dir = Path(base_dir)
        self.base_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------------
    # 🧠 CONTEXT SNAPSHOT (REPLAY / BACKTEST SAFE)
    # --------------------------------------------------
    def store_snapshot(
        self,
        *,
        symbol: str,
        timeframe: str,
        df,
        timestamp=None,
        regime=None,
        mode: str = "BACKTEST",
    ):
        """
        Store market context snapshot.
        BACKTEST mode is intentionally no-op.
        """

        # -------------------------------
        # 🧪 BACKTEST → NO STORAGE
        # -------------------------------
        if mode == "BACKTEST":
            return

        # -------------------------------
        # 🕒 AUTO TIMESTAMP (SAFE)
        # -------------------------------
        if timestamp is None:
            if df is not None and len(df) > 0 and "timestamp" in df.columns:
                timestamp = df["timestamp"].iloc[-1]
            else:
                timestamp = None

        snapshot = {
            "symbol": symbol,
            "timeframe": timeframe,
            "timestamp": str(timestamp) if timestamp is not None else None,
            "regime": str(regime) if regime else None,
        }

        path = self.base_dir / "context_snapshots.jsonl"
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(snapshot) + "\n")
