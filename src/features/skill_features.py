"""
src/features/skill_features.py
==============================
Computes granular metrics across the candidate skill space.
"""

from typing import List, Dict, Any

def extract_skill_features(pool: List[Dict[str, Any]], jd_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Calculates exact alignment variables between candidate skills and JD requirements.
    """
    required_skills = set(jd_profile.get("required_skills", []))
    feature_list = []
    
    for cand in pool:
        cand_skills = cand.get("skills", [])
        matched_count = 0
        total_endorsements = 0
        total_duration_months = 0
        
        for sk_dict in cand_skills:
            name = sk_dict.get("name", "").lower()
            if name in required_skills:
                matched_count += 1
                total_endorsements += sk_dict.get("endorsements", 0)
                total_duration_months += sk_dict.get("duration", 0)
                
        feature_list.append({
            "match_ratio": matched_count / len(required_skills) if required_skills else 0.0,
            "total_endorsements": total_endorsements,
            "skills_experience_months": total_duration_months
        })
        
    return feature_list