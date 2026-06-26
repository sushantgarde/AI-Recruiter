"""
src/features/recruiter_signal_features.py
=========================================
Extracts behavioral engagement and reachability markers.
"""

from typing import List, Dict, Any

def extract_recruiter_signals(pool: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Extracts direct behavioral features from metadata logs.
    """
    feature_list = []
    
    for cand in pool:
        signals = cand.get("redrob_signals", {})
        
        feature_list.append({
            "is_open_to_work": 1.0 if signals.get("open_to_work", False) else 0.0,
            "response_rate": float(signals.get("recruiter_response_rate", 0.0)),
            "interview_completion": float(signals.get("interview_completion_rate", 0.0)),
            "saved_by_recruiters": int(signals.get("saved_by_recruiters", 0)),
            "profile_views": int(signals.get("profile_views", 0)),
            "notice_period_days": int(signals.get("notice_period", 90))
        })
        
    return feature_list