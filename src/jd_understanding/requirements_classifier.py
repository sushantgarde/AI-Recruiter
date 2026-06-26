"""
src/jd_understanding/requirements_classifier.py
===============================================
Classifies extracted skills explicitly into must_have and good_to_have groups 
to prevent keyword-only matching flaws.
"""

import re
from typing import Dict, List, Any
from src.utils.logger import get_logger
from .skill_extractor import extract_required_skills

logger = get_logger("jd_understanding")

def classify_requirements(jd_parsed: Dict[str, Any]) -> Dict[str, List[str]]:
    """
    Classifies skills explicitly into must_have and good_to_have groups.
    """
    # Fetch the unique skills found in the text from our sibling extractor
    all_skills = extract_required_skills(jd_parsed)
    text_raw = jd_parsed.get("skills_block", "").lower()
    
    must_have = []
    good_to_have = []
    
    # Separate core technical drivers from secondary auxiliary preferences
    for skill in all_skills:
        # Heuristic search context window tokens around the skill string
        pattern = rf'(?:required|must|essential|core|strong)\s+.*?\b{re.escape(skill)}\b'
        if re.search(pattern, text_raw, re.IGNORECASE) or skill in ["python", "fastapi"]:
            must_have.append(skill)
        else:
            good_to_have.append(skill)
            
    # Guarantee that must_have isn't completely empty for fallback stability
    if not must_have and all_skills:
        must_have = [all_skills[0]]
        good_to_have = all_skills[1:]

    return {
        "must_have": list(set(must_have)),
        "good_to_have": list(set(good_to_have))
    }