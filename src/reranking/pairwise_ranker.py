"""
src/reranking/pairwise_ranker.py
================================
Runs local tournament matches evaluating candidates in pairs against job criteria.
"""

from typing import List, Dict, Any

def pairwise_rank(top_pool: List[Dict[str, Any]], top_scores: List[float], jd_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Performs an all-pairs pairwise comparison tournament across candidates in the top pool.
    """
    match_results = []
    n = len(top_pool)
    must_haves = set(jd_profile.get("requirements", {}).get("must_have", []))
    
    for i in range(n):
        for j in range(i + 1, n):
            cand_a = top_pool[i]
            cand_b = top_pool[j]
            
            skills_a = set(s.get("name", "").lower() for s in cand_a.get("skills", []))
            skills_b = set(s.get("name", "").lower() for s in cand_b.get("skills", []))
            
            overlap_a = len(skills_a.intersection(must_haves))
            overlap_b = len(skills_b.intersection(must_haves))
            
            # Match decision logic based on hard skill coverage and baseline scores
            if overlap_a != overlap_b:
                winner = cand_a["id"] if overlap_a > overlap_b else cand_b["id"]
            else:
                winner = cand_a["id"] if top_scores[i] >= top_scores[j] else cand_b["id"]
                
            match_results.append({
                "cand_a": cand_a["id"],
                "cand_b": cand_b["id"],
                "winner": winner
            })
            
    return match_results