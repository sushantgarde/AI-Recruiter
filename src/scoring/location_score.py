"""
src/scoring/location_score.py
=============================
Scores geo-spatial proximity and relocation parameters.
"""

from typing import List, Dict, Any

def compute_location_score(location_features: List[Dict[str, Any]]) -> List[float]:
    """Calculates location suitability scores based on proximity or relocation flexibility."""
    scores = []
    for feat in location_features:
        loc_match = feat.get("location_match", 0.0)
        reloc_willing = feat.get("relocation_willing", 0.0)
        
        # Perfect match scores maximum; partial allowance granted for relocation flexibility
        score = loc_match + (0.5 * reloc_willing if loc_match == 0.0 else 0.0)
        scores.append(float(score))
    return scores