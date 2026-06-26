"""
src/features/location_features.py
=================================
Evaluates geographical constraints and structural remote/relocation options.
"""

from typing import List, Dict, Any

def extract_location_features(pool: List[Dict[str, Any]], jd_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Evaluates geographic compatibility alongside relocation willingness fields."""
    target_loc = jd_profile.get("parsed", {}).get("location", "pune").lower()
    features_list = []
    
    for cand in pool:
        cand_loc = cand.get("location", "").lower()
        signals = cand.get("redrob_signals", {})
        will_relocate = 1.0 if signals.get("relocation_willingness", False) else 0.0
        
        is_exact_match = 1.0 if cand_loc == target_loc else 0.0
        features_list.append({
            "cand_id": cand.get("id"),
            "location_match": is_exact_match,
            "relocation_willing": will_relocate
        })
    return features_list