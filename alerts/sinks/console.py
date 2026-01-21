# alerts/sinks/console.py

class ConsoleSink:
    def send(self, alert: dict):
        tag = " [SYNTHETIC]" if alert.get("synthetic") else ""

        print(
            f"{alert.get('symbol')} | "
            f"Score={alert.get('score')} | "
            f"Conf={alert.get('confidence')} | "
            f"Trust={alert.get('trust') or '—'} | "
            f"Regime={alert.get('regime')}"
            f"{tag}"
        )
