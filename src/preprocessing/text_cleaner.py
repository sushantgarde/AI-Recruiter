"""
src/preprocessing/text_cleaner.py
=================================
Cleans raw text data by removing extra whitespace and special characters.
"""

import re
from typing import List, Dict, Any

def clean_text(text: str) -> str:
    """Removes trailing noise, control bytes, and formatting tags from strings."""
    if not text:
        return ""
    text = re.sub(r'<[^>]*>', ' ', text)  # Strip potential inline HTML tags
    text = re.sub(r'[^a-zA-Z0-9\s\+\#\-\.]', '', text)  # Keep programming punctuation like C++ and C#
    return re.sub(r'\s+', ' ', text).strip()

def clean_candidates(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Cleans all profile layers across the operational candidate array."""
    for cand in candidates:
        cand["headline"] = clean_text(cand.get("headline", ""))
        cand["summary"] = clean_text(cand.get("summary", ""))
    return candidates