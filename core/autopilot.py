"""
TDSS 3.0 AutoPilot Engine
The main autonomous loop that manages the trading lifecycle without user interaction.
"""

import time
import logging
import signal
import sys
import os
import json
from datetime import datetime
from typing import Dict, Optional
from dotenv import load_dotenv

# Load Env Vars
load_dotenv()

# Lazy imports
from core.optimization import LazyLoader, memory_monitored, garbage_collect
from core.market_clock import MarketClock, MarketStatus

# Lazy load heavy modules
pd = LazyLoader("pd", globals(), "pandas")
ccxt = LazyLoader("ccxt", globals(), "ccxt")

# Core Components
from core.timeseries import TimeSeries
from core.indicators import IndicatorManager, SMA, RSI, ATR
from core.patterns import PatternManager, Doji
from core.regime import RegimeEngine
from strategy.ruleset import StrategyRuleSet
from engine.risk import RiskEngine
from enterprise.features import get_scb, get_position_sizer, get_tce
from execution.idempotency import get_idempotency_manager
from exchange.rate_limiter import get_rate_limit_manager
from exchange.connector import ExchangeConnector
from core.audit_logger import get_audit_logger

# New V3 Components
from notifications.manager import NotificationManager, NotificationType
from safety.self_healing import SelfHealingSystem
from safety.guards import SafetyGuards

logger = logging.getLogger("AutoPilot")

class AutoPilotState:
    IDLE = "IDLE"
    SCANNING = "SCANNING"
    ANALYZING = "ANALYZING"
    TRADING = "TRADING"
    PAUSED = "PAUSED"
    ERROR = "ERROR"
    SHUTDOWN = "SHUTDOWN"

class AutoPilot:
    """
    Autonomous Trading Engine.
    Runs as a daemon/service.
    """
    
    def __init__(self, config_path: str = "config.py"):
        self.state = AutoPilotState.IDLE
        self.running = False
        self.market_clock = MarketClock(asset_class="CRYPTO") # Default
        self.last_heartbeat = 0
        self.errors_consecutive = 0
        
        # Configuration (Hardcoded for now, should load from file)
        self.config = {
            'risk': {
                'max_drawdown': 0.10,
                'risk_per_trade': 0.02,
                'max_daily_loss': 0.05,
            },
            'strategy': {
                'rsi_oversold': 30,
                'rsi_overbought': 70,
                'min_confidence': 0.70,
            },
            'trading': {
                'initial_capital': 10000.0,
                'max_position_size': 0.20,
            }
        }
        
        self.symbol = "BTC/USDT"
        self.timeframe = "1h"
        
        # Initialize Components
        self._init_components()
        self._setup_signal_handlers()

    def _init_components(self):
        """Initialize all subsystems."""
        # 1. Exchange (Abstracted via Connector)
        self.exchange = ExchangeConnector()

        # 2. Analysis
        self.ts = TimeSeries(self.symbol)
        self.indicators = IndicatorManager()
        self.indicators.add_indicator("SMA_20", SMA(period=20))
        self.indicators.add_indicator("RSI_14", RSI(period=14))
        self.indicators.add_indicator("ATR_14", ATR(period=14))
        
        self.patterns = PatternManager()
        self.patterns.add_detector("Doji", Doji())
        
        self.regime_engine = RegimeEngine()
        self.strategy = StrategyRuleSet(self.config)
        self.risk_engine = RiskEngine(self.config['risk'])
        
        # 3. Enterprise Features
        self.scb = get_scb()
        self.position_sizer = get_position_sizer(self.config['trading']['initial_capital'])
        self.tce = get_tce()
        self.idempotency = get_idempotency_manager()
        self.rate_limiter = get_rate_limit_manager()
        self.audit = get_audit_logger()
        
        # 4. V3 Features
        self.notifier = NotificationManager()
        self.notifier.start()
        
        self.shs = SelfHealingSystem(self)
        self.guards = SafetyGuards(self.config.get('safety', {}))
        
        # State
        self.current_position = None
        self.daily_pnl = 0.0

    def _setup_signal_handlers(self):
        """Handle SIGINT/SIGTERM for graceful shutdown."""
        signal.signal(signal.SIGINT, self.stop)
        signal.signal(signal.SIGTERM, self.stop)

    def startup_check(self) -> bool:
        """
        Perform pre-flight checks.
        """
        logger.info("Performing Startup Checks...")
        
        # 1. Check Internet
        if not self.shs.check_internet():
            logger.critical("Startup Failed: No Internet Connection.")
            return False
            
        # 2. Check Exchange
        if not self.exchange or not self.exchange.client:
            logger.critical("Startup Failed: Exchange Client not initialized.")
            return False
            
        # 3. Initialize Engines
        try:
            from engine.fusion import FusionEngine
            from core.regime import RegimeEngine
            from engine.decision_engine import DecisionEngine
            
            self.fusion_engine = FusionEngine(RegimeEngine())
            self.decision_engine = DecisionEngine(self.config)
        except Exception as e:
            logger.critical(f"Startup Failed: Engine Init Error: {e}")
            return False
            
        # 4. NQA Final Assertion (A20)
        from core.nqa_assertion import FinalAssertion
        if not FinalAssertion.run_checks(self):
            logger.critical("Startup Failed: NQA Final Assertion Failed.")
            return False
            
        # 5. System Health Check (A2 Refinement)
        health_status = self.shs.validate_module_health()
        if health_status == "CRITICAL":
            logger.critical("Startup Failed: System Health CRITICAL.")
            return False
        elif health_status == "DEGRADED":
            logger.warning("Startup Proceeding in DEGRADED mode.")
            
        logger.info("Startup Checks Passed. Systems Green.")
        logger.info("Startup Checks Passed. Systems Green.")
        return True

    def stop(self, signum=None, frame=None):
        """Graceful shutdown."""
        logger.info("Stopping AutoPilot...")
        self.running = False
        self.state = AutoPilotState.SHUTDOWN
        if self.notifier:
            self.notifier.send(NotificationType.INFO, "System Stopped", "AutoPilot shutting down.")
            self.notifier.stop()
        sys.exit(0)

    def run_loop(self):
        """Main autonomous loop."""
        if not self.startup_check():
            return

        self.running = True
        logger.info("AutoPilot ENGAGED.")
        
        while self.running:
            try:
                self._heartbeat()
                
                # 0. Health Check (A2)
                if time.time() - self.last_heartbeat > self.config.get('HEARTBEAT_INTERVAL', 60):
                    self.last_heartbeat = time.time()
                    # Periodic Health Check
                    if self.shs.validate_module_health() == "CRITICAL":
                        logger.critical("CRITICAL HEALTH FAILURE. Initiating Shutdown.")
                        self.stop()
                        break

                # 1. Check Market Status
                status = self.market_clock.get_status()
                if status != MarketStatus.OPEN:
                    if self.state != AutoPilotState.PAUSED:
                        logger.info(f"Market {status.value}. Pausing...")
                        self.state = AutoPilotState.PAUSED
                    time.sleep(60)
                    continue
                
                # 2. Check Circuit Breaker
                if not self.scb.is_trading_allowed():
                    logger.warning("CIRCUIT BREAKER ACTIVE - Trading halted")
                    self.state = AutoPilotState.PAUSED
                    time.sleep(60)
                    continue
                
                # 3. Active State
                self.state = AutoPilotState.SCANNING
                    
                # Mock data fetch for now if exchange fails or no keys
                try:
                    data = self.exchange.fetch_ohlcv(self.symbol, self.timeframe, limit=100)
                except Exception as e:
                    logger.error(f"Fetch failed: {e}")
                    self.shs.attempt_recovery()
                    continue

                if not data:
                    time.sleep(60)
                    continue
                
                # 5. Analyze
                self.state = AutoPilotState.ANALYZING
                self.ts.add_data(self.timeframe, data)
                df = self.ts.get_dataframe(self.timeframe)
                
                # Safety Guard: Volatility
                if not self.guards.check_volatility(data):
                    logger.warning("Volatility too high. Skipping.")
                    time.sleep(60)
                    continue
                
                indicator_results = self.indicators.calculate_all(df)
                detected_patterns = self.patterns.detect_all(df)
                regime_info = self.regime_engine.detect_regime(df)
                
                last_candle = df.iloc[-1]
                last_indicators = indicator_results.iloc[-1].to_dict()
                signal_data = self.strategy.analyze_candle(last_candle, last_indicators, detected_patterns, regime_info)
                
                logger.info(f"Price: {last_candle['close']:.2f} | Signal: {signal_data['signal']} ({signal_data['confidence']:.2f})")
                
                # 6. Execute
                if signal_data['confidence'] >= self.config['strategy']['min_confidence']:
                    self._execute_signal(signal_data, last_candle, last_indicators)
                
                # 7. Garbage Collection periodically
                if time.time() % 3600 < 10: # Once an hour
                    garbage_collect()
                    
                self.errors_consecutive = 0 # Reset error count
                
                # Sleep to prevent CPU spike
                time.sleep(60) 
                
            except Exception as e:
                self.errors_consecutive += 1
                logger.error(f"Loop error ({self.errors_consecutive}): {e}")
                self.notifier.send(NotificationType.ERROR, "Loop Error", str(e))
                
                if self.errors_consecutive > 10:
                    logger.critical("Too many errors. Emergency Stop.")
                    self.stop()
                time.sleep(10)

    def _execute_signal(self, signal_data, candle, indicators):
        """Execute trade logic."""
        signal_type = signal_data['signal']
        price = candle['close']
        
        # Entry Logic
        if signal_type in ['buy', 'sell'] and self.current_position is None:
            self.state = AutoPilotState.TRADING
            
            # Size
            size = self.position_sizer.calculate_size(
                fusion_score=signal_data['confidence'] * 100,
                volatility=indicators.get('ATR_14', 0) / price,
                max_risk_pct=self.config['risk']['risk_per_trade']
            )
            
            # Cost Check
            if not self.tce.is_trade_profitable(price, price * 1.01, signal_type):
                logger.info("Trade rejected by Cost Engine.")
                return

            # Idempotency
            order_id = self.idempotency.generate_order_id()
            if not self.idempotency.register_order(order_id):
                return
                
            # Execute (Simulated)
            logger.info(f"EXECUTING {signal_type.upper()} | Size: {size:.2f} | ID: {order_id}")
            self.notifier.send(NotificationType.TRADE, f"Trade Executed: {signal_type}", f"Price: {price}")
            
            self.audit.log_trade_executed(order_id, self.symbol, signal_type, size/price, price)
            
            self.current_position = {
                'side': signal_type,
                'entry_price': price,
                'size': size,
                'order_id': order_id
            }
            
        # Exit Logic
        elif signal_type in ['buy', 'sell'] and self.current_position and signal_type != self.current_position['side']:
            self.state = AutoPilotState.TRADING
            
            pnl = (price - self.current_position['entry_price']) * (self.current_position['size'] / self.current_position['entry_price'])
            if self.current_position['side'] == 'sell':
                pnl = -pnl
            
            self.daily_pnl += pnl
            logger.info(f"CLOSING POSITION | P&L: {pnl:.2f}")
            self.notifier.send(NotificationType.TRADE, "Position Closed", f"P&L: ${pnl:.2f}")
            
            if pnl < 0:
                self.guards.record_loss()
                # NQA A19: Three Wrong Signals Flag
                if not self.guards.check_three_wrong_signals(self.guards.consecutive_losses):
                    self.state = AutoPilotState.SHUTDOWN
                    self.notifier.send(NotificationType.ERROR, "HARD STOP", "3 Consecutive Losses. Shutting down for Retrain.")
                    self.stop()
            else:
                self.guards.record_win()
                
            self.current_position = None
            
            # Daily Loss Limit (NQA A19: 0.8%)
            if not self.guards.check_hard_stop(self.config['trading']['initial_capital'] + self.daily_pnl, 
                                             self.config['trading']['initial_capital'], 
                                             self.daily_pnl):
                self.state = AutoPilotState.SHUTDOWN
                self.notifier.send(NotificationType.ERROR, "HARD STOP", "Daily Loss Limit Hit. Shutting down.")
                self.stop()

    def _heartbeat(self):
        """Update heartbeat file for external monitoring."""
        now = time.time()
        if now - self.last_heartbeat > 60:
            with open("autopilot.heartbeat", "w") as f:
                f.write(str(int(now)))
            self.last_heartbeat = now

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    pilot = AutoPilot()
    pilot.run_loop()
