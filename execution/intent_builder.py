# execution/intent_builder.py

from execution.intent import ExecutionIntent
import logging

logger = logging.getLogger("MIE")

def build_execution_intent(decision: dict, mode: str):
    """
    Canonical ExecutionIntent builder.
    This is the ONLY allowed way to construct an intent.
    
    ✔ 🧠 DYNAMIC LEVERAGE: 10x for Majors, 15x for Alts.
    ✔ 🛑 HARD APPROVAL: Only moves forward if decision['approved'] is True.
    ✔ 🛠️ FIX: Force-synced intent.approved with decision.approved.
    """

    # --------------------------------------------------
    # 🛑 1. HARD APPROVAL GATE
    # --------------------------------------------------
    # Strict execution policy: ONLY explicit approval can reach execution.
    is_decision_approved = decision.get("approved") is True
    
    if not is_decision_approved:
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
        symbol = decision.get("symbol")
        
        # Normalize the trade side (Handle BUY/SELL vs LONG/SHORT)
        raw_side = decision.get("side") or decision.get("signal")
        side = "LONG" if raw_side in ["BUY", "LONG"] else "SHORT"

        # --------------------------------------------------
        # 🧠 3. SMART DYNAMIC LEVERAGE
        # --------------------------------------------------
        if "leverage" in decision:
            leverage = int(decision["leverage"])
        elif symbol in ["BTCUSDT", "ETHUSDT"]:
            leverage = 10
        else:
            leverage = 15

        # --------------------------------------------------
        # 🏗️ 4. CONSTRUCT INTENT OBJECT (STRICT SCHEMA)
        # --------------------------------------------------
        intent = ExecutionIntent(
            symbol=symbol,
            side=side,
            entry=decision.get("entry"),
            stop=decision.get("stop"),
            target=decision.get("target"),
            timeframe=decision.get("timeframe"),
            confidence=float(decision.get("confidence", 0.0)),
            rr=decision.get("rr", 1.5),
            strategy=decision.get("strategy", "UNKNOWN"),
            regime=decision.get("regime", "UNKNOWN"),
            trust_score=decision.get("trust_score", 1.0),
            reason=decision.get("reason", "Technical Signal"),
            mode=mode,
            leverage=leverage,
        )
        
        # --------------------------------------------------
        # ✅ DATA HYDRATION (PHASE-116)
        # --------------------------------------------------
        intent.setup_grade = decision.get("setup_grade")
        intent.flow_score = decision.get("flow_score")

        intent.ict_mss = decision.get("ict_mss")
        intent.ict_liquidity_pool = decision.get("ict_liquidity_pool")
        intent.ict_liquidity_sweep = decision.get("ict_liquidity_sweep")
        intent.ict_mtf_bias = decision.get("ict_mtf_bias")

        # --------------------------------------------------
        # 🔥 5. CRITICAL FIX — FORCE CONSISTENCY
        # --------------------------------------------------
        # Explicitly syncing intent approval with original decision
        intent.approved = is_decision_approved
        intent.approval_source = "decision.approved"

        # 🧪 MANDATORY DEBUG
        print(f"DEBUG → INTENT BUILT: {intent.symbol} | approved={intent.approved} | strategy={intent.strategy}")

        logger.info(
            "✅ INTENT GENERATED | %s | Side: %s | Lev: %sx | Grade: %s | Mode: %s", 
            intent.symbol, intent.side, intent.leverage, intent.setup_grade, intent.mode
        )
        return intent

    except KeyError as e:
        logger.error(f"❌ INTENT BUILD FAILED | Missing required field: {e}")
        return None
    except Exception as e:
        logger.error(f"❌ INTENT BUILD CRITICAL ERROR | {str(e)}")
        return None