import unittest

from execution.intent_builder import build_execution_intent


class TestExecutionGating(unittest.TestCase):
    def _base_decision(self, approved=True):
        return {
            "symbol": "BTCUSDT",
            "timeframe": "5m",
            "approved": approved,
            "verdict": "APPROVE",
            "side": "BUY",
            "entry": 100.0,
            "stop": 99.0,
            "target": 102.0,
            "rr": 2.0,
            "confidence": 0.8,
            "strategy": "TEST_STRATEGY",
            "regime": "TRENDING",
            "trust_score": 1.0,
            "reason": "test",
        }

    def test_intent_requires_explicit_approval(self):
        decision = self._base_decision(approved=False)
        intent = build_execution_intent(decision, mode="REPLAY")
        self.assertIsNone(intent)

    def test_intent_sets_approval_provenance(self):
        decision = self._base_decision(approved=True)
        intent = build_execution_intent(decision, mode="REPLAY")
        self.assertIsNotNone(intent)
        self.assertTrue(getattr(intent, "approved", False))
        self.assertEqual(getattr(intent, "approval_source", ""), "decision.approved")


if __name__ == "__main__":
    unittest.main()
