"""
TDSS 3.0 Safety Guards
Hard stops for volatility, consecutive losses, and spreads.
"""

import logging

logger = logging.getLogger(__name__)

class SafetyGuards:
    """
    Independent risk checks that can veto trades or halt the system.
    """
    
    def __init__(self, config):
        self.max_volatility = config.get("MAX_VOLATILITY", 0.05) # 5% move
        self.max_spread = config.get("MAX_SPREAD", 0.01) # 1% spread
        self.max_consecutive_losses = config.get("MAX_CONSECUTIVE_LOSSES", 5)
        
        self.consecutive_losses = 0
        
    def check_volatility(self, candles) -> bool:
        """Check if recent volatility is too extreme."""
        # Mock logic: Check high-low range of last candle
        if not candles:
            return True
        last = candles[-1]
        change = (last['high'] - last['low']) / last['close']
        if change > self.max_volatility:
            logger.warning(f"Volatility Guard: {change:.2%} > {self.max_volatility:.2%}")
            return False
        return True

    def check_spread(self, bid: float, ask: float) -> bool:
        """Check if spread is too wide."""
        spread = (ask - bid) / bid
        if spread > self.max_spread:
            logger.warning(f"Spread Guard: {spread:.2%} > {self.max_spread:.2%}")
            return False
        return True

    def record_loss(self):
        """Record a losing trade."""
        self.consecutive_losses += 1
        if self.consecutive_losses >= self.max_consecutive_losses:
            logger.critical(f"Consecutive Loss Guard: {self.consecutive_losses} losses. HALTING.")
            return False # Halt signal
        return True

    def record_win(self):
        """Reset loss counter."""
        self.consecutive_losses = 0

    def check_lag(self, latency_ms: float) -> bool:
        """
        NQA A18: Lag & Delay Triggers (PA Optimized).
        Halt if system latency > 500ms (PA Constraint).
        """
        if latency_ms > 500.0:
            logger.critical(f"LAG_TRIGGER: System Latency {latency_ms:.2f}ms > 500ms. HALTING.")
            return False
        return True

    def check_hard_stop(self, current_balance: float, initial_balance: float, 
                       daily_pnl: float) -> bool:
        """
        NQA A19: Hard Stop Triggers.
        Enforce Max Daily Loss and Max Drawdown.
        """
        # 1. Max Daily Loss (0.8% Capital)
        max_daily_loss_pct = 0.008 # 0.8%
        if daily_pnl < -(initial_balance * max_daily_loss_pct):
            logger.critical(f"HARD_STOP: Max Daily Loss Hit ({daily_pnl:.2f} < -{max_daily_loss_pct:.1%}). HALTING.")
            return False
            
        # 2. Max Drawdown (e.g. 10% from peak)
        max_drawdown_pct = 0.10
        drawdown = (initial_balance - current_balance) / initial_balance
        if drawdown > max_drawdown_pct:
            logger.critical(f"HARD_STOP: Max Drawdown Hit ({drawdown:.2%}). HALTING.")
            return False
            
        return True

    def check_three_wrong_signals(self, consecutive_losses: int) -> bool:
        """
        NQA A19: Three Wrong Signals Flag.
        Triggers AI Retrain and Shutdown if 3 consecutive losses occur.
        """
        if consecutive_losses >= 3:
            logger.critical("HARD_STOP: 3 Consecutive Losses (Three Wrong Signals). HALTING for Retrain.")
            return False
        return True
