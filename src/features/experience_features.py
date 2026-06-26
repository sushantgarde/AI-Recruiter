"""
src/features/experience_features.py
===================================
Extracts linear progression history and career metadata features.
"""

from typing import List, Dict, Any

def extract_experience_features(pool: List[Dict[str, Any]], jd_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Calculates total operational experience and industry longevity.
    """
    feature_list = []
    
    for cand in pool:
        history = cand.get("experience", [])
        total_months = 0
        transitions_count = len(history)
        
        for job in history:
            total_months += job.get("duration", 0)
            
        feature_list.append({
            "total_years_experience": total_months / 12.0,
            "job_stability_index": total_months / transitions_count if transitions_count > 0 else 0.0,
            "role_transitions": transitions_count
        })
        
    return feature_list