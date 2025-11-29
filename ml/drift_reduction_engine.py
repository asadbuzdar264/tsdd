"""
TDSS 3.0 Drift Reduction Engine
NQA A13: Continuous Model Monitoring & Drift Detection
"""

import logging
import time
import threading
import numpy as np
from typing import Dict, Any, List, Deque
from collections import deque

logger = logging.getLogger(__name__)

class DriftReductionEngine:
    """
    NQA A13: Drift Reduction Engine.
    Monitors Model_Prediction_Outcome vs Actual_Market_Outcome.
    Triggers DRIFT_WARNING if average deviation > 1.5% in 1 hour.
    """
    
    def __init__(self, window_size: int = 60):
        # Store last 60 minutes of deviations
        self.deviations: Deque[float] = deque(maxlen=window_size)
        self.running = False
        self.thread = None
        self.drift_threshold = 0.015 # 1.5%
        
    def start(self):
        """Start the monitoring thread."""
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        logger.info("Drift Reduction Engine started.")

    def stop(self):
        """Stop the monitoring thread."""
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)

    def record_prediction_outcome(self, predicted_price: float, actual_price: float):
        """
        Record a new prediction vs actual outcome.
        """
        if predicted_price == 0: return
        
        deviation = abs(predicted_price - actual_price) / actual_price
        self.deviations.append(deviation)
        
        # Log if single deviation is high
        if deviation > 0.02: # 2%
            logger.debug(f"High single deviation detected: {deviation:.4%}")

    def _monitor_loop(self):
        """
        Continuous monitoring loop.
        Checks average deviation every minute.
        """
        while self.running:
            time.sleep(60) # Check every minute
            
            if not self.deviations:
                continue
                
            # Calculate average deviation over the window (last hour)
            avg_deviation = np.mean(self.deviations)
            
            # NQA A13 Condition
            if avg_deviation > self.drift_threshold:
                self._trigger_drift_warning(avg_deviation)

    def _trigger_drift_warning(self, avg_deviation: float):
        """
        Trigger SHS DRIFT_WARNING.
        """
        msg = f"DRIFT_WARNING: Avg Deviation {avg_deviation:.4%} > Threshold {self.drift_threshold:.4%}"
        logger.warning(f"NQA A13 Violation: {msg}")
        
        # In a real system, this would notify the Self-Healing System (SHS)
        # to trigger a retrain or pause trading.
        # For now, we just log the critical warning.
