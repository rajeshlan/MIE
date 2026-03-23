# execution/intent_builder.py

from execution.intent import ExecutionIntent
import logging

logger = logging.getLogger("MIE")

def build_execution_intent(decision: dict, mode: str):
    """
    Canonical ExecutionIntent builder.
    This is the ONLY allowed way to construct an intent.
    
    Ensures that technical signals are transformed into actionable 
    execution instructions with full metadata preservation.
    """

    # --------------------------------------------------
    # 🛑 1. HARD APPROVAL GATE
    # --------------------------------------------------
    # Check if the signal has passed the technical and risk filters.
    # Strict execution policy: ONLY explicit approval can reach execution.
    if decision.get("approved") is not True:
        logger.debug(
            "INTENT SKIPPED | %s | approved=%s verdict=%s",
            decision.get("symbol"),
            decision.get("approved"),
            decision.get("verdict"),
        )
        return None

    # --------------------------------------------------
    # 📝 2. FIELD MAPPING & VALIDATION
    # --------------------------------------------------
    try:
        # Normalize the trade side (Handle BUY/SELL vs LONG/SHORT)
        raw_side = decision.get("side") or decision.get("signal")
        side = "LONG" if raw_side in ["BUY", "LONG"] else "SHORT"

        # --------------------------------------------------
        # 🏗️ 3. CONSTRUCT INTENT OBJECT (STRICT SCHEMA)
        # --------------------------------------------------
        # ✅ REMOVED: is_valid=True (Not supported by ExecutionIntent)
        # ✅ ENSURED: Explicit field mapping from decision dict
        intent = ExecutionIntent(
            symbol=decision.get("symbol"),
            side=side,
            entry=decision.get("entry"),
            stop=decision.get("stop"),
            target=decision.get("target"),
            timeframe=decision.get("timeframe"),  # Crucial for lifecycle monitoring
            confidence=float(decision.get("confidence", 0.0)),
            rr=decision.get("rr", 1.5),
            strategy=decision.get("strategy", "UNKNOWN"),
            regime=decision.get("regime", "UNKNOWN"),
            trust_score=decision.get("trust_score", 1.0),
            reason=decision.get("reason", "Technical Signal"),
            mode=mode,
            leverage=int(decision.get("leverage", 3)),
        )
        # Explicit approval provenance marker for downstream execution guards.
        intent.approved = True
        intent.approval_source = "decision.approved"

        logger.info(f"✅ INTENT GENERATED | {intent.symbol} | {intent.strategy} | {intent.mode}")
        return intent

    except KeyError as e:
        logger.error(f"❌ INTENT BUILD FAILED | Missing required field: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ INTENT BUILD CRITICAL ERROR | {str(e)}")
        return None
