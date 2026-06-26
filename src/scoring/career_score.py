"""
src/scoring/career_score.py
===========================
Calculates career alignment scores based on professional stability and tenure.
"""

from typing import List, Dict, Any

def compute_career_score(experience_features: List[Dict[str, Any]]) -> List[float]:
    """
    Evaluates career longevity curves against standard industry trends.
    """
    scores = []
    for feat in experience_features:
        years = feat.get("total_years_experience", 0.0)
        # Dynamic benchmark targeting 5 years of experience as optimal mid-senior stability
        exp_factor = min(1.0, years / 5.0)
        stability = min(1.0, feat.get("job_stability_index", 0.0) / 24.0)
        
        scores.append((exp_factor * 0.6) + (stability * 0.4))
    return scores