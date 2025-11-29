"""
TDSS 3.0 Predictive Reaction Model
NQA A14: Pre-Execution Predictive Reaction
"""

import logging
import time
import numpy as np
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class PredictiveReactionModel:
    """
    NQA A14: Predictive Reaction Model.
    Predicts immediate market reaction (100ms horizon) before execution.
    """
    
    def __init__(self):
        self.latency_ms = 100 # Target horizon
        
    def predict_reaction(self, order_side: str, order_size: float, 
                        market_microstructure: Dict[str, Any]) -> Dict[str, Any]:
        """
        Predict the immediate market reaction to an order.
        
        Args:
            order_side: 'buy' or 'sell'
            order_size: Size of the order
            market_microstructure: Dict containing L2/L3 data snapshots
            
        Returns:
            Dict with 'prediction' (positive/negative/neutral) and 'confidence'
        """
        # In a real system, this uses a micro-model trained on tick data.
        # Heuristic Logic for NQA:
        
        # 1. Check for "Toxic Flow" signatures in recent ticks
        # (e.g. rapid cancellations, spoofing patterns)
        toxic_flow = market_microstructure.get('toxic_flow_detected', False)
        
        if toxic_flow:
            return {
                'prediction': 'negative',
                'confidence': 0.95,
                'reason': 'Toxic flow detected'
            }
            
        # 2. Check Order Book Imbalance vs Order Size
        # If we buy into a thinning ask side, price might jump against us (slippage)
        # If we buy into a wall, price might reject (reversal)
        
        imbalance = market_microstructure.get('imbalance', 0) # +1 (Bid heavy) to -1 (Ask heavy)
        
        prediction = 'neutral'
        confidence = 0.5
        reason = 'Normal market'
        
        if order_side == 'buy':
            if imbalance < -0.7: # Heavy Ask wall
                # Buying into resistance
                prediction = 'negative'
                confidence = 0.8
                reason = 'Buying into heavy resistance'
            elif imbalance > 0.7: # Heavy Bid support
                # Buying with support
                prediction = 'positive'
                confidence = 0.8
        elif order_side == 'sell':
            if imbalance > 0.7: # Heavy Bid wall
                # Selling into support
                prediction = 'negative'
                confidence = 0.8
                reason = 'Selling into heavy support'
            elif imbalance < -0.7: # Heavy Ask resistance
                # Selling with resistance
                prediction = 'positive'
                confidence = 0.8
                
        return {
            'prediction': prediction,
            'confidence': confidence,
            'reason': reason
        }

    def check_pre_execution(self, order_side: str, order_size: float, 
                          market_microstructure: Dict[str, Any]) -> Dict[str, Any]:
        """
        NQA A14 Check.
        Returns abort=True if predicted reaction is negative.
        """
        result = self.predict_reaction(order_side, order_size, market_microstructure)
        
        if result['prediction'] == 'negative' and result['confidence'] > 0.7:
            logger.warning(f"NQA A14 Violation: ABORT_PREDICTIVE_REACTION ({result['reason']})")
            return {
                'abort': True,
                'reason': f"ABORT_PREDICTIVE_REACTION: {result['reason']}"
            }
            
        return {'abort': False, 'reason': 'OK'}
