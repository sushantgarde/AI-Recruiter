"""
src/features/activity_features.py
=================================
Processes platform engagement velocity and source-control contribution signals.
"""

from typing import List, Dict, Any

def extract_activity_features(pool: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculates recent candidate platform actions and codebase contributions."""
    features_list = []
    
    for cand in pool:
        signals = cand.get("redrob_signals", {})
        
        features_list.append({
            "cand_id": cand.get("id"),
            "github_score": float(signals.get("github_activity_score", 0.0)),
            "apps_submitted": int(signals.get("applications_submitted", 0)),
            "activity_recency_days": int(signals.get("activity_recency", 30))
        })
    return features_list