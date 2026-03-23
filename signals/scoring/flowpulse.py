from __future__ import annotations

import math


class FlowPulseEngine:
    """
    Lightweight order-flow proxy from candle stream.
    Produces stable score + direction + confidence for gating/ranking.
    """

    def __init__(self, lookback: int = 30):
        self.lookback = lookback

    def evaluate(self, df, signal: str | None) -> dict:
        if df is None or len(df) < max(self.lookback, 12):
            return {"flow_score": 0.0, "direction": "NEUTRAL", "confidence": 0.0}

        view = df.tail(self.lookback)
        close = view["close"]
        open_ = view["open"]
        high = view["high"]
        low = view["low"]
        volume = view["volume"]

        vol_mean = float(volume.rolling(20, min_periods=10).mean().iloc[-1] or 0.0)
        vol_std = float(volume.rolling(20, min_periods=10).std().fillna(0).iloc[-1] or 0.0)
        dynamic_threshold = vol_mean + 0.75 * vol_std

        # Volume acceleration.
        vol_acc = float((volume.iloc[-1] - volume.iloc[-3]) / max(volume.iloc[-3], 1e-9))
        vol_score = min(max(vol_acc, -1.0), 2.0)

        # Pressure zones proxy using candle body and wick asymmetry.
        body = (close - open_).abs()
        range_ = (high - low).replace(0, 1e-9)
        body_ratio = float((body / range_).tail(8).mean())
        buy_pressure = float(((close - low) / range_).tail(8).mean())
        sell_pressure = float(((high - close) / range_).tail(8).mean())
        pressure_bias = buy_pressure - sell_pressure

        # Noise filter: compress score when market is indecisive.
        indecision = 1.0 - min(max(body_ratio, 0.0), 1.0)
        noise_damping = 1.0 - (0.6 * indecision)

        spike_bonus = 0.2 if float(volume.iloc[-1]) > dynamic_threshold else 0.0
        raw = (0.45 * vol_score) + (0.45 * pressure_bias) + spike_bonus
        stabilized = math.tanh(raw) * noise_damping

        # Direction alignment confidence.
        if stabilized > 0.12:
            direction = "BUY"
        elif stabilized < -0.12:
            direction = "SELL"
        else:
            direction = "NEUTRAL"

        align = 0.0
        if signal in ("BUY", "LONG") and direction == "BUY":
            align = 0.15
        elif signal in ("SELL", "SHORT") and direction == "SELL":
            align = 0.15
        elif signal in ("BUY", "LONG", "SELL", "SHORT") and direction != "NEUTRAL":
            align = -0.15

        flow_score = round(min(max((stabilized + 1.0) * 50.0 + (align * 100.0), 0.0), 100.0), 2)
        confidence = round(min(max(abs(stabilized) + max(align, 0.0), 0.0), 1.0), 4)

        return {
            "flow_score": flow_score,
            "direction": direction,
            "confidence": confidence,
            "dynamic_threshold": round(dynamic_threshold, 6),
            "volume_acceleration": round(vol_acc, 6),
            "pressure_bias": round(pressure_bias, 6),
            "noise_damping": round(noise_damping, 6),
        }
