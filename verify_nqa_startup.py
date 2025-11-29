"""
Verify NQA Startup & Assertions
Simulates AutoPilot startup to confirm A1-A20 compliance.
"""
import sys
import os
import logging
from unittest.mock import MagicMock

# Setup Logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger("NQA_Verify")

# Mock Environment
os.environ['BINANCE_API_KEY'] = 'mock_key'
os.environ['BINANCE_API_SECRET'] = 'mock_secret'
os.environ['EMAIL_USER'] = 'mock_user'
os.environ['EMAIL_PASS'] = 'mock_pass'

try:
    # Import Core
    from core.autopilot import AutoPilot
    from core.nqa_assertion import FinalAssertion
    from safety.guards import SafetyGuards
    
    logger.info("--- Starting NQA Verification Simulation ---")
    
    # 1. Instantiate AutoPilot
    pilot = AutoPilot()
    
    # 2. Mock Dependencies for Startup
    pilot.shs.check_internet = MagicMock(return_value=True)
    pilot.shs.check_exchange_api = MagicMock(return_value=True)
    pilot._init_exchange = MagicMock(return_value=True)
    
    # 3. Run Startup Check (Includes FinalAssertion)
    logger.info("Running AutoPilot.startup_check()...")
    startup_result = pilot.startup_check()
    
    if startup_result:
        logger.info("✅ AutoPilot Startup: PASSED")
    else:
        logger.error("❌ AutoPilot Startup: FAILED")
        sys.exit(1)
        
    # 4. Verify Specific NQA Refinements
    logger.info("Verifying NQA Refinements...")
    
    # A18: Lag Threshold
    if pilot.guards.check_lag(400):
        logger.info("✅ A18: Lag < 500ms allowed")
    else:
        logger.error("❌ A18: Lag < 500ms blocked")
        
    if not pilot.guards.check_lag(600):
        logger.info("✅ A18: Lag > 500ms blocked")
    else:
        logger.error("❌ A18: Lag > 500ms allowed")
        
    # A19: Hard Stop (0.8%)
    initial = 10000
    loss_07 = -70 # 0.7%
    loss_09 = -90 # 0.9%
    
    if pilot.guards.check_hard_stop(initial + loss_07, initial, loss_07):
        logger.info("✅ A19: Loss 0.7% allowed")
    else:
        logger.error("❌ A19: Loss 0.7% blocked")
        
    if not pilot.guards.check_hard_stop(initial + loss_09, initial, loss_09):
        logger.info("✅ A19: Loss 0.9% blocked")
    else:
        logger.error("❌ A19: Loss 0.9% allowed")
        
    # A19: Three Wrong Signals
    if not pilot.guards.check_three_wrong_signals(3):
        logger.info("✅ A19: 3 Consecutive Losses blocked")
    else:
        logger.error("❌ A19: 3 Consecutive Losses allowed")

    logger.info("--- NQA Verification Complete ---")

except Exception as e:
    logger.critical(f"Verification Crashed: {e}")
    sys.exit(1)
