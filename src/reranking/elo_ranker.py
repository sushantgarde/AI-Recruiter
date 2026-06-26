"""
src/reranking/elo_ranker.py
===========================
Calculates ELO ratings based on match results from the pairwise tournament.
"""

from typing import List, Dict, Any

def elo_rank(pairwise_results: List[Dict[str, Any]], base_rating: float = 1200.0, k_factor: float = 32.0) -> Dict[str, float]:
    """
    Processes match outcomes sequentially to calculate historical ELO ratings.
    """
    ratings: Dict[str, float] = {}
    
    # Initialize baseline rating levels
    for match in pairwise_results:
        for key in ["cand_a", "cand_b"]:
            if match[key] not in ratings:
                ratings[match[key]] = base_rating
                
    # Update ELO ratings based on match results
    for match in pairwise_results:
        id_a, id_b = match["cand_a"], match["cand_b"]
        r_a, r_b = ratings[id_a], ratings[id_b]
        
        # Calculate expected scores using standard logistic distributions
        e_a = 1.0 / (1.0 + 10.0 ** ((r_b - r_a) / 400.0))
        e_b = 1.0 / (1.0 + 10.0 ** ((r_a - r_b) / 400.0))
        
        s_a = 1.0 if match["winner"] == id_a else 0.0
        s_b = 1.0 - s_a
        
        # Apply ratings adjustments
        ratings[id_a] += k_factor * (s_a - e_a)
        ratings[id_b] += k_factor * (s_b - e_b)
        
    return ratings