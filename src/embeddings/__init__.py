"""
src/embeddings/__init__.py
==========================
Exposes core semantic vector generation and FAISS search indexing mechanics.
"""

from .embedding_generator import generate_embeddings
from .semantic_matcher import compute_semantic_scores
from .faiss_index import build_faiss_index, retrieve_top_k

__all__ = [
    "generate_embeddings",
    "compute_semantic_scores",
    "build_faiss_index",
    "retrieve_top_k"
]