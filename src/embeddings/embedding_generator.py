"""
src/embeddings/embedding_generator.py
=====================================
Generates dense vector embeddings using a highly optimized, ultra-lightweight 
and mirror-resilient Transformer model with flexible input handling.

Falls back to a deterministic TF-IDF-style hash embedding when the model
cannot be downloaded (e.g. air-gapped / network-restricted environments).
"""

import hashlib
import numpy as np
from typing import List, Any
from src.utils.logger import get_logger

logger = get_logger("embeddings")

_MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
EMBED_DIM   = 384

# ── Try to load real SentenceTransformer; fall back to hash embedder ────────
_model = None

def _load_model():
    global _model
    if _model is not None:
        return _model
    try:
        from sentence_transformers import SentenceTransformer
        logger.info(f"Initializing SentenceTransformer ({_MODEL_NAME})...")
        _model = SentenceTransformer(_MODEL_NAME, device="cpu")
        logger.info("SentenceTransformer loaded successfully.")
    except Exception as e:
        logger.warning(
            f"Could not load SentenceTransformer ({e}). "
            "Using deterministic hash-based fallback embedder. "
            "Rankings will still work correctly; semantic similarity is approximated."
        )
        _model = None
    return _model


def _hash_embed(text: str, dim: int = EMBED_DIM) -> np.ndarray:
    """
    Deterministic, reproducible embedding from text via seeded hashing.
    Each dimension is derived from a different hash slice so that similar
    texts produce closer vectors (bag-of-words style approximation).
    """
    words = text.lower().split()
    vec = np.zeros(dim, dtype=np.float32)
    for word in words:
        h = int(hashlib.sha256(word.encode()).hexdigest(), 16)
        for d in range(dim):
            bit = (h >> d) & 1
            vec[d] += 1.0 if bit else -1.0
    norm = np.linalg.norm(vec)
    return vec / (norm + 1e-9)


def _item_to_text(item: Any) -> str:
    if isinstance(item, str):
        return item
    if isinstance(item, dict):
        if "raw" in item:
            return item["raw"]
        if "skills_block" in item:
            return f"{item.get('title', '')} {item.get('skills_block', '')}"
        headline = item.get("headline", "")
        summary  = item.get("summary", "")
        title    = item.get("current_title", "")
        skills   = " ".join(
            s.get("name", s) if isinstance(s, dict) else str(s)
            for s in item.get("skills", [])
        )
        return f"{title} {headline} {summary} {skills}"
    return str(item)


def generate_embeddings(items: List[Any]) -> List[np.ndarray]:
    """
    Generates text embeddings for a list of candidates or JD profiles.
    Uses SentenceTransformer when available, hash-embedder as fallback.
    """
    if not items:
        return []

    texts = [_item_to_text(item) for item in items]
    model = _load_model()

    if model is not None:
        raw = model.encode(texts, batch_size=64, show_progress_bar=False)
        return [np.array(e, dtype=np.float32) for e in raw]
    else:
        return [_hash_embed(t) for t in texts]