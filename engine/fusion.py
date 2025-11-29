from typing import Dict, Any, List, Optional
import pandas as pd
import logging
from core.regime import RegimeEngine

logger = logging.getLogger("Antigravity.Fusion")

class FusionEngine:
    """
    Aggregates signals from various sources to produce a final trading decision.
    """
    def __init__(self, regime_engine: RegimeEngine):
        self.regime_engine = regime_engine

    def signal_consensus(self, data: pd.DataFrame, indicators: Dict[str, Any], 
                        patterns: List[Dict[str, Any]], regime: Dict[str, Any]) -> Dict[str, Any]:
        """
        NQA A1: Nano-Level Signal Confirmation.
        Requires 4-way consensus: Price, Volume, Volatility, Time-Series.
        
        Returns:
            Dict with 'consensus' (bool) and 'details' (dict)
        """
        # 1. Price Action Confirmation
        # Check if price trend aligns with indicators
        price_score = 0
        ema = indicators.get('ema')
        current_price = data['close'].iloc[-1]
        if ema:
            if current_price > ema: price_score = 1 # Bullish
            elif current_price < ema: price_score = -1 # Bearish
            
        # 2. Volume Profile Confirmation
        # Check if volume supports the move
        vol_score = 0
        vol_sma = indicators.get('volume_sma')
        current_vol = data['volume'].iloc[-1]
        if vol_sma and current_vol > vol_sma:
            is_green = data['close'].iloc[-1] > data['open'].iloc[-1]
            vol_score = 1 if is_green else -1
        else:
            # Low volume is a failure for consensus in NQA
            vol_score = 0 

        # 3. Volatility Mode Confirmation
        # Ensure we are not in a dead market
        volatility_score = 0
        vol_mode = regime.get('volatility', 'normal')
        if vol_mode == 'low_volatility':
            volatility_score = 0 # Fail
        else:
            volatility_score = 1 # Pass (direction agnostic, just means "active")

        # 4. Time-Series Match (Pattern/Indicator Alignment)
        # Check if patterns align with price score
        ts_score = 0
        pat_bullish = any(p.get('type') == 'bullish' for p in patterns)
        pat_bearish = any(p.get('type') == 'bearish' for p in patterns)
        
        if price_score == 1 and pat_bullish: ts_score = 1
        elif price_score == -1 and pat_bearish: ts_score = 1
        elif not patterns: ts_score = 0 # No pattern = No confirmation? Or neutral? 
        # NQA demands strict confirmation. Let's say neutral is 0.
        
        # Consensus Logic
        # We need a direction. Let's assume we are checking for the direction indicated by Price.
        target_direction = price_score
        
        consensus = False
        reason = "OK"
        
        if target_direction == 0:
            consensus = False
            reason = "No Price Trend"
        elif target_direction == 1: # Bullish Case
            if vol_score == 1 and volatility_score == 1 and ts_score == 1:
                consensus = True
            else:
                consensus = False
                reason = f"Fail: Vol={vol_score}, Volat={volatility_score}, TS={ts_score}"
        elif target_direction == -1: # Bearish Case
            if vol_score == -1 and volatility_score == 1 and ts_score == 1:
                consensus = True
            else:
                consensus = False
                reason = f"Fail: Vol={vol_score}, Volat={volatility_score}, TS={ts_score}"
                
        return {
            'consensus': consensus,
            'direction': 'buy' if target_direction == 1 else 'sell' if target_direction == -1 else 'neutral',
            'details': {
                'price_action': price_score,
                'volume_profile': vol_score,
                'volatility_mode': volatility_score,
                'time_series': ts_score,
                'reason': reason
            }
        }

    def is_no_trade_zone(self, regime: Dict[str, Any]) -> bool:
        """
        Check if trading should be halted based on market regime.
        
        Args:
            regime: Regime analysis dictionary
            
        Returns:
            True if in a no-trade zone, False otherwise
        """
        # No trade if confidence is too low
        if regime.get('confidence', 0) < 0.3:
            return True
            
        # No trade if volatility is extremely low (dead market)
        if regime.get('volatility') == 'low_volatility' and regime.get('is_ranging'):
            return True
            
        return False

    def calculate_fusion_score(self, data: pd.DataFrame, indicators: Dict[str, Any], 
                             patterns: List[Dict[str, Any]]) -> float:
        """
        NQA A6: 8-Model Fusion.
        Aggregates outputs from 8 specialized models/components.
        """
        # 1. Detect Regime (Context)
        regime = self.regime_engine.detect_regime(data)
        
        # Check for no-trade zone
        if self.is_no_trade_zone(regime):
            return 50.0

        # NQA A1: Signal Confirmation (4-way consensus)
        consensus_result = self.signal_consensus(data, indicators, patterns, regime)
        if not consensus_result['consensus']:
            return 50.0

        # --- NQA A6: 8 Specialized Models Collection ---
        # In a full ML system, these would be model.predict() calls.
        # Here we use heuristic proxies to simulate the architecture.
        
        # Model 1: Price Action Model
        m_price = self._model_price_action(data, indicators)
        
        # Model 2: Volume Profile Model
        m_volume = self._model_volume_profile(data, indicators)
        
        # Model 3: Volatility Model
        m_volatility = self._model_volatility(data, indicators, regime)
        
        # Model 4: Trend Model
        m_trend = self._model_trend(data, indicators, regime)
        
        # Model 5: Liquidity Model (Simulated)
        m_liquidity = 0.0 # Neutral default
        
        # Model 6: Breaker Model (Pattern based)
        m_breaker = self._model_breaker(patterns)
        
        # Model 7: Order Book Model (Simulated)
        m_orderbook = 0.0
        
        # Model 9: Cyclic Market Fusion (Time/Seasonality)
        m_cyclic = self._model_cyclic(data)
        
        # Model 10: Clean-Exit Fusion (Exit Probability)
        m_exit = self._model_clean_exit(data, indicators)
        
        # Model 11: AI Prediction (External Signal)
        m_ai = 0.0 # Placeholder for external AI
        
        # Model 12: Real Market Reaction (Immediate Response)
        m_reaction = self._model_market_reaction(data)
        
        # Weights (Dynamic based on regime could be applied here)
        weights = {
            'price': 0.15,
            'volume': 0.10,
            'volatility': 0.08,
            'trend': 0.15,
            'liquidity': 0.05,
            'breaker': 0.10,
            'orderbook': 0.07,
            'sentiment': 0.05,
            'cyclic': 0.05,
            'exit': 0.10,
            'ai': 0.05,
            'reaction': 0.05
        }
        
        # Weighted Average
        fusion_score_raw = (
            m_price * weights['price'] +
            m_volume * weights['volume'] +
            m_volatility * weights['volatility'] +
            m_trend * weights['trend'] +
            m_liquidity * weights['liquidity'] +
            m_breaker * weights['breaker'] +
            m_orderbook * weights['orderbook'] +
            m_sentiment * weights['sentiment'] +
            m_cyclic * weights['cyclic'] +
            m_exit * weights['exit'] +
            m_ai * weights['ai'] +
            m_reaction * weights['reaction']
        )
        
        # Normalize (-1 to 1) -> (0 to 100)
        fusion_score = (fusion_score_raw + 1) * 50
        return round(max(0.0, min(100.0, fusion_score)), 2)

    # --- Helper Methods for Models (Proxies) ---
    
    def _model_price_action(self, data, indicators):
        # Proxy: EMA crossover + Close vs Open
        score = 0
        if indicators.get('ema') and data['close'].iloc[-1] > indicators['ema']: score += 0.5
        if data['close'].iloc[-1] > data['open'].iloc[-1]: score += 0.5
        if indicators.get('ema') and data['close'].iloc[-1] < indicators['ema']: score -= 0.5
        if data['close'].iloc[-1] < data['open'].iloc[-1]: score -= 0.5
        return max(-1, min(1, score))

    def _model_volume_profile(self, data, indicators):
        # Proxy: Volume > SMA
        if indicators.get('volume_sma') and data['volume'].iloc[-1] > indicators['volume_sma']:
            return 1.0 if data['close'].iloc[-1] > data['open'].iloc[-1] else -1.0
        return 0.0

    def _model_volatility(self, data, indicators, regime):
        # Proxy: BB Width or ATR
        if regime.get('volatility') == 'high_volatility': return 0.5 # Opportunity
        if regime.get('volatility') == 'low_volatility': return -0.5 # Risk of chop
        return 0.0

    def _model_trend(self, data, indicators, regime):
        # Proxy: Regime
        if regime.get('primary_regime') == 'uptrend': return 1.0
        if regime.get('primary_regime') == 'downtrend': return -1.0
        return 0.0

    def _model_breaker(self, patterns):
        # Proxy: Reversal patterns
        score = 0
        for p in patterns:
            if p.get('type') == 'bullish': score += 0.5
            if p.get('type') == 'bearish': score -= 0.5
        return max(-1, min(1, score))

    def _model_cyclic(self, data):
        # Proxy: Time of day (e.g. higher score during session opens)
        # Simplified: Neutral
        return 0.0

    def _model_clean_exit(self, data, indicators):
        # Proxy: Distance from Bollinger Bands (Mean Reversion potential)
        # If price is near upper band, exit probability is high (sell signal strength)
        # If price is near lower band, buy signal strength
        return 0.0

    def _model_market_reaction(self, data):
        # Proxy: Momentum of last 3 candles
        return 0.0

    def resolve_conflicts(self, ind_score_total: float, pat_score_total: float, regime: Dict[str, Any]) -> float:
        """
        Resolve conflicts between indicator and pattern scores.
        
        Args:
            ind_score_total: Weighted sum of indicator scores (-1 to 1)
            pat_score_total: Weighted sum of pattern scores (-1 to 1)
            regime: Regime analysis dictionary
            
        Returns:
            Adjusted combined raw score (-1 to 1)
        """
        # If signs match, no conflict (or both neutral)
        if (ind_score_total > 0 and pat_score_total > 0) or \
           (ind_score_total < 0 and pat_score_total < 0) or \
           (ind_score_total == 0 or pat_score_total == 0):
            # Simple weighted average (70% Ind, 30% Pat)
            return (ind_score_total * 0.7) + (pat_score_total * 0.3)
            
        # Conflict detected (Opposite signs)
        primary_regime = regime.get('primary_regime', 'neutral')
        
        # Default resolution: Penalty for conflict
        conflict_penalty = 0.8 # Reduce magnitude by 20%
        
        if primary_regime == 'uptrend':
            # In uptrend, favor bullish signal
            if ind_score_total > 0: # Indicators bullish (trend following)
                # Pattern bearish (likely pullback/reversal attempt)
                # Favor indicators but reduce confidence
                combined = (ind_score_total * 0.8) + (pat_score_total * 0.2)
            else: # Indicators bearish (divergence?) vs Pattern bullish (continuation)
                # If pattern is bullish in uptrend, it's likely a dip buy
                # Give pattern more weight than usual
                combined = (ind_score_total * 0.4) + (pat_score_total * 0.6)
                
        elif primary_regime == 'downtrend':
            # In downtrend, favor bearish signal
            if ind_score_total < 0: # Indicators bearish
                combined = (ind_score_total * 0.8) + (pat_score_total * 0.2)
            else: # Indicators bullish vs Pattern bearish
                combined = (ind_score_total * 0.4) + (pat_score_total * 0.6)
                
        elif primary_regime == 'ranging':
            # In range, favor patterns (reversals) over trend indicators
            # Give patterns higher weight
            combined = (ind_score_total * 0.3) + (pat_score_total * 0.7)
            
        else:
            # Neutral/Unknown - high uncertainty
            combined = (ind_score_total * 0.5) + (pat_score_total * 0.5)
            conflict_penalty = 0.5 # Heavy penalty
            
        return combined * conflict_penalty

    def calculate_multi_timeframe_score(self, current_tf_score: float, higher_tf_scores: Dict[str, float]) -> float:
        """
        Calculate the final score aggregating multiple timeframes.
        
        Args:
            current_tf_score: Fusion score for the current trading timeframe (0-100)
            higher_tf_scores: Dictionary of scores from higher timeframes (e.g., {'1h': 65, '4h': 70})
            
        Returns:
            Aggregated multi-timeframe score (0-100)
        """
        if not higher_tf_scores:
            return current_tf_score
            
        # Weighting: 50% Current TF, 50% Higher TFs (Average)
        avg_higher_tf_score = sum(higher_tf_scores.values()) / len(higher_tf_scores)
        
        # Check for major divergence
        # If Current is Buy (>60) and Higher is Strong Sell (<40), or vice versa
        if (current_tf_score > 60 and avg_higher_tf_score < 40) or \
           (current_tf_score < 40 and avg_higher_tf_score > 60):
            # Major conflict: Veto the trade or severely penalize
            # Return neutral-ish score leaning towards higher TF
            return (current_tf_score * 0.2) + (avg_higher_tf_score * 0.8)
            
        # Normal weighted average
        final_score = (current_tf_score * 0.5) + (avg_higher_tf_score * 0.5)
        
        return round(final_score, 2)

    def get_fusion_summary(self, data: pd.DataFrame, indicators: Dict[str, Any], 
                         patterns: List[Dict[str, Any]], higher_tf_scores: Dict[str, float]) -> Dict[str, Any]:
        """
        Generate a detailed summary of the fusion process.
        
        Args:
            data: OHLCV DataFrame
            indicators: Dictionary of calculated indicators
            patterns: List of detected patterns
            higher_tf_scores: Dictionary of scores from higher timeframes
            
        Returns:
            Dictionary containing detailed fusion analysis
        """
        # 1. Detect Regime
        regime = self.regime_engine.detect_regime(data)
        
        # 2. Check No-Trade Zone
        no_trade = self.is_no_trade_zone(regime)
        
        # 3. Get Weights
        ind_weights = self.get_indicator_weights(regime)
        pat_weights = self.get_pattern_weights(regime)
        
        # 4. Calculate Scores (Re-implementing logic to capture details)
        # Note: Ideally, calculate_fusion_score should be refactored to return this detail,
        # but for now we'll duplicate the calculation steps to keep the API clean.
        
        # Indicator Scores
        ind_scores = {}
        rsi = indicators.get('rsi')
        if rsi is not None:
            if rsi > 70: ind_scores['rsi'] = -1.0
            elif rsi < 30: ind_scores['rsi'] = 1.0
            else: ind_scores['rsi'] = 0.0
        else: ind_scores['rsi'] = 0.0
            
        macd = indicators.get('macd')
        if macd is not None:
            hist = macd.get('histogram', 0)
            if hist > 0: ind_scores['macd'] = 1.0
            elif hist < 0: ind_scores['macd'] = -1.0
            else: ind_scores['macd'] = 0.0
        else: ind_scores['macd'] = 0.0
            
        ema = indicators.get('ema')
        current_price = data['close'].iloc[-1] if not data.empty else 0
        if ema is not None:
            if current_price > ema: ind_scores['ema'] = 1.0
            elif current_price < ema: ind_scores['ema'] = -1.0
            else: ind_scores['ema'] = 0.0
        else: ind_scores['ema'] = 0.0
            
        bb = indicators.get('bollinger')
        if bb is not None:
            upper = bb.get('upper')
            lower = bb.get('lower')
            if upper and current_price > upper:
                ind_scores['bollinger'] = 1.0 if regime['primary_regime'] in ['uptrend', 'downtrend'] else -1.0
            elif lower and current_price < lower:
                ind_scores['bollinger'] = -1.0 if regime['primary_regime'] in ['uptrend', 'downtrend'] else 1.0
            else: ind_scores['bollinger'] = 0.0
        else: ind_scores['bollinger'] = 0.0
            
        vol_sma = indicators.get('volume_sma')
        current_vol = data['volume'].iloc[-1] if not data.empty else 0
        if vol_sma and current_vol > vol_sma:
            is_green = data['close'].iloc[-1] > data['open'].iloc[-1]
            ind_scores['volume'] = 1.0 if is_green else -1.0
        else: ind_scores['volume'] = 0.0

        # Pattern Scores
        pat_score_total = 0.0
        detected_patterns_summary = []
        for pat in patterns:
            p_name = pat.get('name', '').lower()
            p_type = pat.get('type', 'neutral')
            
            weight_key = p_name
            if 'engulfing' in p_name: weight_key = 'engulfing'
            elif 'tweezer' in p_name: weight_key = 'tweezer'
            elif 'pinbar' in p_name or 'shooting_star' in p_name: weight_key = 'pinbar'
            
            weight = pat_weights.get(weight_key, 0.1)
            
            score = 0.0
            if p_type == 'bullish': score = 1.0
            elif p_type == 'bearish': score = -1.0
            
            pat_score_total += score * weight
            detected_patterns_summary.append({
                'name': p_name,
                'type': p_type,
                'weight': weight,
                'score': score
            })

        # Aggregation
        ind_score_total = sum(ind_scores.get(k, 0) * ind_weights.get(k, 0) for k in ind_weights)
        ind_weight_sum = sum(ind_weights.values())
        if ind_weight_sum > 0:
            ind_score_total /= ind_weight_sum
            
        # Conflict Resolution
        raw_score_before_conflict = (ind_score_total * 0.7) + (pat_score_total * 0.3)
        raw_score_after_conflict = self.resolve_conflicts(ind_score_total, pat_score_total, regime)
        conflict_penalty_applied = abs(raw_score_after_conflict) < abs(raw_score_before_conflict)
        
        # Normalization
        current_tf_score = max(0.0, min(100.0, (raw_score_after_conflict + 1) * 50))
        if no_trade:
            current_tf_score = 50.0
            
        # Multi-timeframe
        final_score = self.calculate_multi_timeframe_score(current_tf_score, higher_tf_scores)
        
        return {
            'timestamp': data.index[-1].isoformat() if not data.empty else None,
            'final_score': final_score,
            'regime': regime,
            'signals': {
                'indicators': ind_scores,
                'patterns': detected_patterns_summary
            },
            'weights': {
                'indicators': ind_weights,
                'patterns': pat_weights
            },
            'analysis': {
                'no_trade_zone': no_trade,
                'indicator_total_raw': ind_score_total,
                'pattern_total_raw': pat_score_total,
                'conflict_penalty_applied': conflict_penalty_applied,
                'current_tf_score': current_tf_score
            },
            'multi_timeframe': {
                'higher_tf_scores': higher_tf_scores
            }
        }

    def get_indicator_weights(self, regime: Dict[str, Any]) -> Dict[str, float]:
        """
        Get dynamic indicator weights based on market regime.
        
        Args:
            regime: Regime analysis dictionary
            
        Returns:
            Dictionary of indicator weights
        """
        primary_regime = regime.get('primary_regime', 'neutral')
        volatility = regime.get('volatility', 'normal')
        
        # Default weights (neutral)
        weights = {
            'ema': 0.2,
            'macd': 0.2,
            'rsi': 0.2,
            'bollinger': 0.2,
            'volume': 0.2
        }
        
        if primary_regime == 'uptrend' or primary_regime == 'downtrend':
            # Trend following: Favor EMA, MACD
            weights = {
                'ema': 0.35,
                'macd': 0.30,
                'rsi': 0.10,  # Oscillators less reliable in strong trends
                'bollinger': 0.10,
                'volume': 0.15
            }
        elif primary_regime == 'ranging':
            # Mean reversion: Favor RSI, Bollinger
            weights = {
                'ema': 0.10,  # Trend indicators lag/whipsaw in ranges
                'macd': 0.10,
                'rsi': 0.35,
                'bollinger': 0.35,
                'volume': 0.10
            }
            
        # Adjust for volatility
        if volatility == 'high_volatility':
            # Reduce confidence in lagging indicators, favor price action (handled elsewhere)
            # Slightly increase volume importance
            weights['volume'] += 0.05
            # Normalize
            total = sum(weights.values())
            weights = {k: v / total for k, v in weights.items()}
            
        return weights

    def get_pattern_weights(self, regime: Dict[str, Any]) -> Dict[str, float]:
        """
        Get dynamic pattern weights based on market regime.
        
        Args:
            regime: Regime analysis dictionary
            
        Returns:
            Dictionary of pattern weights
        """
        primary_regime = regime.get('primary_regime', 'neutral')
        volatility = regime.get('volatility', 'normal')
        
        # Default weights (neutral)
        weights = {
            'doji': 0.1,
            'hammer': 0.2,
            'pinbar': 0.2,
            'engulfing': 0.2,
            'tweezer': 0.15,
            'bos': 0.15,
            'orderblock': 0.2,
            'fvg': 0.15,
            'liquidity_sweep': 0.15
        }
        
        if primary_regime == 'uptrend' or primary_regime == 'downtrend':
            # Trend following: Favor continuation patterns
            weights = {
                'doji': 0.05,
                'hammer': 0.15, # Can be continuation pullback
                'pinbar': 0.15,
                'engulfing': 0.20, # Strong signal if aligned
                'tweezer': 0.10,
                'bos': 0.30, # Strongest trend confirmation
                'orderblock': 0.25, # Entry zones
                'fvg': 0.20,
                'liquidity_sweep': 0.10
            }
        elif primary_regime == 'ranging':
            # Mean reversion: Favor reversal patterns
            weights = {
                'doji': 0.15, # Indecision at range edges
                'hammer': 0.25,
                'pinbar': 0.25,
                'engulfing': 0.25,
                'tweezer': 0.20,
                'bos': 0.05, # Often false breaks
                'orderblock': 0.15,
                'fvg': 0.10,
                'liquidity_sweep': 0.20 # Range edge sweeps
            }
            
        # Adjust for volatility
        if volatility == 'high_volatility':
            # Reduce confidence in weak patterns
            weights['doji'] *= 0.5
            weights['tweezer'] *= 0.5
            # Normalize
            total = sum(weights.values())
            weights = {k: v / total for k, v in weights.items()}
            
        return weights
