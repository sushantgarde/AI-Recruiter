"""
src/embeddings/semantic_matcher.py
==================================
Computes exact vector projections and alignment scores.
"""

import numpy as np
from typing import List

def compute_semantic_scores(pool_embeddings: List[np.ndarray], jd_embedding: np.ndarray) -> List[float]:
    """
    Computes exact Cosine Similarity matrices between candidate vectors and a target JD.
    """
    if not pool_embeddings:
        return []
        
    # Normalize query embedding
    jd_norm = np.linalg.norm(jd_embedding)
    if jd_norm == 0:
        return [0.0] * len(pool_embeddings)
        
    scores = []
    for cand_emb in pool_embeddings:
        cand_norm = np.linalg.norm(cand_emb)
        if cand_norm == 0:
            scores.append(0.0)
            continue
        # Dot product of normalized vectors
        similarity = float(np.dot(cand_emb, jd_embedding) / (cand_norm * jd_norm))
        scores.append(similarity)
        
    return scores