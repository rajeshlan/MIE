from learning.readiness_evaluator import evaluate_learning_readiness

def is_learning_enabled(telemetry: dict, safety: dict) -> bool:
    readiness = evaluate_learning_readiness(telemetry, safety)
    return readiness.ready
