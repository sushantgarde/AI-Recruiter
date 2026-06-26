"""
src/preprocessing/location_normalizer.py
=======================================
Normalizes candidate location entries into clean, lower-case standardized values.
"""

from typing import List, Dict, Any

def normalize_locations(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Normalizes spatial location text fields uniformly to avoid geographic matching missed connections."""
    for cand in candidates:
        if "location" in cand:
            cand["location"] = cand["location"].strip().lower()
    return candidates