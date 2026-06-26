"""
src/scoring/skill_score.py
==========================
Evaluates the candidate's skill depth score.
"""

from typing import List, Dict, Any

def compute_skill_score(skill_features: List[Dict[str, Any]]) -> List[float]:
    """
    Combines coverage ratios, endorsements, and duration into a unified skill score.
    """
    scores = []
    for feat in skill_features:
        ratio = feat.get("match_ratio", 0.0)
        # Logarithmic scaling to avoid distortion from high endorsement outliers
        endorse_bonus = min(1.0, feat.get("total_endorsements", 0) / 50.0)
        duration_bonus = min(1.0, feat.get("skills_experience_months", 0) / 60.0)
        
        composite_skill = (ratio * 0.5) + (endorse_bonus * 0.25) + (duration_bonus * 0.25)
        scores.append(composite_skill)
    return scores