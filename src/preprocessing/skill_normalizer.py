"""
src/preprocessing/skill_normalizer.py
====================================
Normalizes candidate skill strings to ensure strict consistency against standard 
naming conventions (e.g., transforming 'Py' or 'Python3' into 'python').
"""

from typing import List, Dict, Any
from src.utils.logger import get_logger

logger = get_logger("preprocessing")

# Synonyms map for common technical skills to merge variations
SKILL_SYNONYMS = {
    "py": "python",
    "python3": "python",
    "fast-api": "fastapi",
    "llms": "llm",
    "vector-db": "vector db",
    "vectordb": "vector db",
    "k8s": "kubernetes"
}

def normalize_skills(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Standardizes variations in skill text strings across the candidate pool."""
    logger.debug("Normalizing skill token arrays...")
    for cand in candidates:
        for skill in cand.get("skills", []):
            name_raw = skill.get("name", "").strip().lower()
            # Remap variations to our canonical vocabulary terms
            if name_raw in SKILL_SYNONYMS:
                skill["name"] = SKILL_SYNONYMS[name_raw]
            else:
                skill["name"] = name_raw
    return candidates