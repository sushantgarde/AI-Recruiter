"""
src/scoring/semantic_score.py
=============================
Computes the baseline vector match score array.
"""

from typing import List

def compute_semantic_score(semantic_scores: List[float]) -> List[float]:
    """
    Transforms raw vector cosine outputs safely into normalized scoring lists.
    """
    # Clip extreme ranges to stay bounded within standard scales
    return [max(0.0, min(1.0, float(score))) for score in semantic_scores]