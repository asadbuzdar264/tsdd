"""
TDSS 3.0 News Filter
NQA A17: News Blocking & Sentiment Analysis
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class NewsFilter:
    """
    NQA A17: News Filter.
    Blocks trading during high-impact news events (15 mins before/after).
    """
    
    def __init__(self):
        # Placeholder for news calendar
        # In real system, this would be fetched from an API (e.g. ForexFactory, Bloomberg)
        self.high_impact_events = [
            # Example: {'time': datetime(2025, 11, 28, 14, 30), 'event': 'CPI Data'},
        ]
        self.block_window_minutes = 15
        
    def is_news_blocked(self) -> Dict[str, Any]:
        """
        Check if current time is within a news blocking window.
        """
        now = datetime.now()
        
        for event in self.high_impact_events:
            event_time = event['time']
            window_start = event_time - timedelta(minutes=self.block_window_minutes)
            window_end = event_time + timedelta(minutes=self.block_window_minutes)
            
            if window_start <= now <= window_end:
                return {
                    'blocked': True,
                    'reason': f"NEWS_EVENT: {event['event']} ({event_time.strftime('%H:%M')})"
                }
                
        return {'blocked': False, 'reason': 'OK'}

    def update_calendar(self, events: List[Dict[str, Any]]):
        """
        Update the internal calendar with new events.
        """
        self.high_impact_events = events
        logger.info(f"News Calendar updated with {len(events)} high-impact events.")
