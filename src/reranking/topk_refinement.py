"""
src/reranking/topk_refinement.py
================================
Normalizes tournament outputs back into standard [0, 1] range modifiers.
"""

from typing import List, Dict, Any

def refine_top_k(top_pool: List[Dict[str, Any]], elo_scores: Dict[str, float], jd_profile: Dict[str, Any]) -> List[float]:
    """
    Maps ELO scores back to standardized range boundaries to match baseline score formats.
    """
    if not elo_scores:
        return [0.0] * len(top_pool)
        
    raw_elos = [elo_scores.get(cand["id"], 1200.0) for cand in top_pool]
    
    min_elo = min(raw_elos)
    max_elo = max(raw_elos)
    elo_range = max_elo - min_elo if max_elo != min_elo else 1.0
    
    # Min-max normalize ELO ratings to [0, 1]
    refined_scores = [(v - min_elo) / elo_range for v in raw_elos]
    return refined_scores