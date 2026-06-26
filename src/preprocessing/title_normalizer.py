"""
src/preprocessing/title_normalizer.py
====================================
Cleans and standardizes raw structural candidate corporate job titles.
"""

from typing import List, Dict, Any

def normalize_titles(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Normalizes titles to clean standard terms for clear matching matrix maps."""
    for cand in candidates:
        if "current_title" in cand:
            title = cand["current_title"].strip().lower()
            # Clean common internal corporate title clutter
            title = title.replace("sr.", "senior").replace("jr.", "junior")
            cand["current_title"] = title
            
        for exp in cand.get("experience", []):
            if "title" in exp:
                exp["title"] = exp["title"].strip().lower().replace("sr.", "senior").replace("jr.", "junior")
    return candidates