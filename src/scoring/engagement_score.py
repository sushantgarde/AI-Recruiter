"""
src/scoring/engagement_score.py
===============================
Scores activity parameters, ensuring fast-moving, responsive hires are prioritized.
"""

from typing import List, Dict, Any

def compute_engagement_score(activity_features: List[Dict[str, Any]]) -> List[float]:
    """Calculates the overall activity score, penalizing long periods of inactivity."""
    scores = []
    for feat in activity_features:
        git = feat.get("github_score", 0.0)
        apps = feat.get("apps_submitted", 0)
        recency = feat.get("activity_recency_days", 30)
        
        # High recency (days elapsed) degrades the engagement score matrix
        recency_penalty = 1.0 / (recency + 1.0)
        score = ((git * 10.0) + (apps * 0.5)) * recency_penalty
        scores.append(float(score))
    return scores