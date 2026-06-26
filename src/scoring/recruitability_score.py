"""
src/scoring/recruitability_score.py
==================================
Quantifies candidate reachability and conversion likelihood.
"""

from typing import List, Dict, Any

def compute_recruitability_score(signal_features: List[Dict[str, Any]]) -> List[float]:
    """
    Combines response metrics and notice tracking into an actionable sourcing probability index.
    """
    scores = []
    for feat in signal_features:
        otw = feat.get("is_open_to_work", 0.0)
        resp = feat.get("response_rate", 0.0)
        completion = feat.get("interview_completion", 0.0)
        
        # Shorter notice periods are preferred for faster hiring timelines
        notice = feat.get("notice_period_days", 90)
        notice_factor = 1.0 - min(1.0, notice / 180.0)
        
        rec_score = (otw * 0.3) + (resp * 0.3) + (completion * 0.2) + (notice_factor * 0.2)
        scores.append(rec_score)
    return scores