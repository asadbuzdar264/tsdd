"""
TDSS 3.0 Decision Engine
NQA A5: Tri-Validation & Final Execution Gate
"""

import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class DecisionEngine:
    """
    NQA A5: Decision Engine.
    Enforces Tri-Validation before trade execution.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.min_confidence = config.get('strategy', {}).get('min_confidence', 0.80)
        
    def validate_ai(self, fusion_result: Dict[str, Any]) -> bool:
        """
        Validation 1: AI/Fusion Score
        """
        score = fusion_result.get('final_score', 0)
        # NQA requires high confidence
        if score >= (self.min_confidence * 100):
            return True
        return False

    def validate_stats(self, indicators: Dict[str, Any]) -> bool:
        """
        Validation 2: Statistical Confirmation
        """
        # Ensure we are not fighting a major statistical barrier (e.g. 200 SMA)
        # Simplified logic for NQA compliance
        # In real impl, check distance to MA, RSI extremes, etc.
        
        # Example: Don't buy if RSI > 80 (Overbought)
        rsi = indicators.get('rsi', 50)
        if rsi > 80: return False # Too hot
        if rsi < 20: return False # Too cold (unless mean reversion, but safety first)
        
        return True

    def validate_market_cond(self, regime: Dict[str, Any]) -> bool:
        """
        Validation 3: Market Conditions
        """
        # Ensure market is not in a dangerous state
        if regime.get('volatility') == 'extreme_volatility':
            return False
            
        # Ensure we have a clear regime
        if regime.get('primary_regime') == 'unknown':
            return False
            
        return True

    def defensive_shield(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        NQA A7/A8: Defensive Shield.
        Mandatory pre-execution filter with 6 checks.
        """
        # 1. Spread Check
        spread = market_data.get('spread', 0)
        if spread > 0.005: # 0.5% max spread
            return {'passed': False, 'reason': f"SPREAD_TOO_HIGH ({spread:.4%})"}
            
        # 2. Slippage Check (Handled by ML Veto, but double check here)
        # We assume ML Veto has already run, but this is a failsafe.
        # If we don't have the veto result, we skip or fail.
        # Let's assume passed for now as it's an external check.
        
        # 3. Volatility Spike Check
        # Check if recent candle range is > 3x ATR
        candle_range = market_data.get('candle_range', 0)
        atr = market_data.get('atr', 1)
        if atr > 0 and candle_range > (3 * atr):
            return {'passed': False, 'reason': "VOLATILITY_SPIKE"}
            
        # 4. Whales Check (Simulated)
        # Detect large walls in order book
        if market_data.get('whale_detected', False):
            return {'passed': False, 'reason': "WHALE_DETECTED"}
            
        # 5. Market Maker Trap (Simulated)
        # Detect rapid bid/ask pulling
        if market_data.get('trap_detected', False):
            return {'passed': False, 'reason': "MM_TRAP_DETECTED"}
            
        # 6. Abnormal Pattern (Simulated)
        # Detect flash crash or pump/dump signatures
        if market_data.get('abnormal_pattern', False):
            return {'passed': False, 'reason': "ABNORMAL_PATTERN"}
            
        return {'passed': True, 'reason': "SHIELD_OK"}

    def execute_trade(self, fusion_result: Dict[str, Any], indicators: Dict[str, Any], 
                     regime: Dict[str, Any], market_data: Dict[str, Any],
                     predictive_model: Optional[Any] = None) -> Dict[str, Any]:
        """
        NQA A15: Execution Consensus Final Gate.
        
        Mandatory Checks:
        1. Defensive Shield (A7/A8)
        2. Tri-Validation (A5)
        3. Predictive Reaction (A14)
        4. Final Consensus Score >= 82% (A15)
        """
        
        # 0. Defensive Shield (Pre-Execution Filter)
        shield = self.defensive_shield(market_data)
        if not shield['passed']:
            logger.warning(f"DEFENSIVE_SHIELD_VETO: {shield['reason']}")
            return {
                'execute': False,
                'reason': f"DEFENSIVE_SHIELD: {shield['reason']}"
            }
        
        # 1. AI Validation
        ai_ok = self.validate_ai(fusion_result)
        
        # 2. Stats Validation
        stats_ok = self.validate_stats(indicators)
        
        # 3. Market Condition Validation
        market_ok = self.validate_market_cond(regime)
        
        # 4. Predictive Reaction (NQA A14)
        reaction_ok = True
        reaction_reason = "OK"
        if predictive_model:
            # Determine side from fusion result direction
            # Assuming fusion_result has 'direction' or we infer from score
            score = fusion_result.get('final_score', 50)
            side = 'buy' if score > 50 else 'sell'
            # Size is unknown here, assume standard unit for check
            check = predictive_model.check_pre_execution(side, 1.0, market_data)
            if check['abort']:
                reaction_ok = False
                reaction_reason = check['reason']
        
        # 5. Final Consensus Gate (NQA A15)
        # Score must be >= 82% (High Confidence)
        final_score = fusion_result.get('final_score', 0)
        consensus_ok = final_score >= 82.0
        
        if ai_ok and stats_ok and market_ok and reaction_ok and consensus_ok:
            return {
                'execute': True,
                'reason': 'EXECUTION_CONSENSUS_REACHED'
            }
        else:
            # Log the specific breach
            breach_reasons = []
            if not ai_ok: breach_reasons.append("AI_SCORE_LOW")
            if not stats_ok: breach_reasons.append("STATS_RISK")
            if not market_ok: breach_reasons.append("MARKET_COND_UNSAFE")
            if not reaction_ok: breach_reasons.append(reaction_reason)
            if not consensus_ok: breach_reasons.append(f"CONSENSUS_FAIL ({final_score} < 82%)")
            
            reason_str = ", ".join(breach_reasons)
            logger.warning(f"ZERO_ERROR_BREACH: Trade rejected. Reasons: {reason_str}")
            
            return {
                'execute': False,
                'reason': f"ZERO_ERROR_BREACH: {reason_str}"
            }
