"""
src/scoring/market_score.py
===========================
Scores external market validation based on profile views and hiring demand indicators.
"""

from typing import List, Dict, Any

def compute_market_score(signal_features: List[Dict[str, Any]]) -> List[float]:
    """Calculates a validation score based on aggregate platform recruiter actions."""
    scores = []
    for feat in signal_features:
        saved = feat.get("saved_count", 0)
        views = feat.get("views_count", 0)
        appearances = feat.get("search_appearances", 0)
        
        # Combine historical pipeline popularity signals
        market_val = (saved * 5.0) + (views * 0.2) + (appearances * 0.05)
        scores.append(float(market_val))
    return scores