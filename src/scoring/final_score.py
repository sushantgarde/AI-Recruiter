"""
src/scoring/final_score.py
==========================
Compiles the final, structured score output dictionary.
"""

from typing import List, Dict, Any

def apply_final_score(pool: List[Dict[str, Any]], score_map: Dict[int, Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Combines final re-ranked values with their historical multi-factor breakdown objects[cite: 2].
    """
    final_scored_list = []
    
    for i, candidate in enumerate(pool):
        cand_score_data = score_map.get(i, {})
        
        # Build the structured, standardized output model[cite: 2]
        score_object = {
            "final_score": float(cand_score_data.get("composite", 0.0)), #[cite: 2]
            "semantic": float(cand_score_data.get("semantic", 0.0)), #[cite: 2]
            "skill": float(cand_score_data.get("skill", 0.0)), #[cite: 2]
            "career": float(cand_score_data.get("career", 0.0)), #[cite: 2]
            "recruitability": float(cand_score_data.get("recruitability", 0.0)), #[cite: 2]
            "market": float(cand_score_data.get("market", 0.0)), #[cite: 2]
            "engagement": float(cand_score_data.get("engagement", 0.0)), #[cite: 2]
            "salary": float(cand_score_data.get("salary", 0.0)), #[cite: 2]
            "location": float(cand_score_data.get("location", 0.0)), #[cite: 2]
            "fraud_flags": cand_score_data.get("fraud_flags", {}) #[cite: 2]
        }
        final_scored_list.append(score_object)
        
    return final_scored_list