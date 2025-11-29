"""
TDSS 3.0 Production Configuration
Secure defaults for autonomous operation.
Loads sensitive data from environment variables.
"""

import os
from dotenv import load_dotenv

# Load .env file
load_dotenv()

class ProductionConfig:
    # --- System ---
    ENV = "production"
    DEBUG = False
    LOG_LEVEL = "INFO"
    HEARTBEAT_INTERVAL = 60
    
    # --- Exchange ---
    EXCHANGE_ID = os.getenv("EXCHANGE_ID", "binance") # Default to binance
    API_KEY = os.getenv("EXCHANGE_API_KEY") or os.getenv("BINANCE_API_KEY")
    API_SECRET = os.getenv("EXCHANGE_API_SECRET") or os.getenv("BINANCE_API_SECRET")
    API_PASSPHRASE = os.getenv("EXCHANGE_API_PASSPHRASE") # Required for KuCoin
    SANDBOX_MODE = os.getenv("SANDBOX_MODE", "False").lower() == "true"
    
    # --- Trading ---
    SYMBOL = "BTC/USDT"
    TIMEFRAME = "1h"
    INITIAL_CAPITAL = float(os.getenv("INITIAL_CAPITAL", "10000.0"))
    MAX_POSITION_SIZE_PCT = 0.20  # 20% of capital
    
    # --- Risk Management ---
    RISK = {
        'max_drawdown': 0.10,       # Stop system if equity drops 10%
        'risk_per_trade': 0.02,     # 2% risk per trade
        'max_daily_loss': 0.03,     # Stop trading if daily loss > 3%
        'max_consecutive_losses': 5 # Pause after 5 losses
    }
    
    # --- Safety Guards ---
    SAFETY = {
        'max_volatility': 0.05,     # Don't trade if candle range > 5%
        'max_spread': 0.005,        # Don't trade if spread > 0.5%
        'min_volume': 100000,       # Min 24h volume in USDT
        'slippage_tolerance': 0.002 # 0.2% max slippage
    }
    
    # --- Strategy ---
    STRATEGY = {
        'name': 'FusionV2',
        'min_confidence': 0.75,     # High confidence only
        'rsi_oversold': 30,
        'rsi_overbought': 70,
        'atr_period': 14
    }
    
    # --- Notifications ---
    NOTIFICATIONS = {
        'email_enabled': True,
        'email_to': os.getenv("EMAIL_TO"),
        'daily_digest_time': "00:00", # UTC
        'error_throttle': 300         # Seconds between error alerts
    }
    
    # --- Auto-Update ---
    AUTO_UPDATE = {
        'enabled': True,
        'branch': 'main',
        'check_interval': 86400       # 24 hours
    }

# Validation
if not ProductionConfig.API_KEY and not ProductionConfig.SANDBOX_MODE:
    print("WARNING: Production API Keys missing!")
