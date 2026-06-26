"""
src/embeddings/faiss_index.py
============================
Builds an in-memory flat FAISS index for high-speed L2 distance computation
and pool generation.
"""

import faiss
import numpy as np
from typing import List, Tuple
from src.utils.logger import get_logger

logger = get_logger("embeddings")

def build_faiss_index(candidate_embeddings: List[np.ndarray]) -> faiss.IndexFlatL2:
    """
    Constructs a standard IndexFlatL2 index over candidate dense vectors.
    """
    if not candidate_embeddings:
        logger.error("Cannot build FAISS index with empty embedding array.")
        raise ValueError("Empty candidate embeddings array.")

    dimension = candidate_embeddings[0].shape[0]
    # Instantiating a flat index utilizing exact Euclidean distance
    index = faiss.IndexFlatL2(dimension)
    
    # Restructure array block to be contiguously aligned in memory
    embedding_matrix = np.vstack(candidate_embeddings).astype(np.float32)
    index.add(embedding_matrix)
    
    logger.debug(f"FAISS index successfully built. Total vectors indexed: {index.ntotal}")
    return index

def retrieve_top_k(index: faiss.IndexFlatL2, jd_embedding: np.ndarray, k: int) -> Tuple[List[int], List[float]]:
    """
    Queries the index to find the k-nearest candidate matches for the job description.
    """
    # Reshape search anchor query vector to conform with 2D batch search layouts
    query_vector = jd_embedding.reshape(1, -1).astype(np.float32)
    
    # Search returns matrix vectors representing internal vector indices and distances
    distances, indices = index.search(query_vector, k)
    
    # Flatten outputs cleanly into normal python lists
    return indices[0].tolist(), distances[0].tolist()