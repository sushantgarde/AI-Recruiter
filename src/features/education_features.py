"""
src/features/education_features.py
==================================
Extracts institutional pedigree ranks and field of study vectors from education histories.
"""

from typing import List, Dict, Any

TIER_1_UNIVERSITIES = ["iit", "nit", "bits", "stanford", "mit", "cmu", "berkeley", "oxford"]

def extract_education_features(pool: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Calculates education tier alignment scores across candidate entries."""
    features_list = []
    
    for cand in pool:
        education = cand.get("education", [])
        has_tier_1 = 0.0
        tech_degree = 0.0
        
        for edu in education:
            inst = edu.get("institution", "").lower()
            field = edu.get("field", "").lower()
            
            if any(t in inst for t in TIER_1_UNIVERSITIES):
                has_tier_1 = 1.0
            if any(tech in field for tech in ["computer", "data", "software", "engineering", "science"]):
                tech_degree = 1.0
                
        features_list.append({
            "cand_id": cand.get("id"),
            "is_tier_1_pedigree": has_tier_1,
            "has_technical_stem_degree": tech_degree
        })
        
    return features_list