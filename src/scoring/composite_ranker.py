"""
src/scoring/composite_ranker.py
===============================
Merges all evaluation dimensions into a unified, primary ranking index.
"""

from typing import Dict, List

def compute_composite_score(scores_dict: Dict[str, List[float]]) -> List[float]:
    """
    Applies precise architectural weights to compute composite candidate scores.
    """
    if not scores_dict:
        return []

    # Match criteria specified by the architecture strategy exactly
    weights = {
        "semantic":       0.25,
        "skill":          0.20,
        "career":         0.15,
        "recruitability": 0.15,
        "market":         0.10,
        "engagement":     0.05,
        "salary":         0.05,
        "location":       0.05  
    }
    
    # Safely extract the candidate pool length
    num_candidates = len(next(iter(scores_dict.values())))
    composite_scores = [0.0] * num_candidates
    
    for key, weight in weights.items():
        # Retrieve computed matrix dimension or fallback to a neutral baseline array
        dimension_array = scores_dict.get(key)
        if not dimension_array:
            dimension_array = [0.5] * num_candidates
            
        for i in range(num_candidates):
            composite_scores[i] += dimension_array[i] * weight
            
    return composite_scores