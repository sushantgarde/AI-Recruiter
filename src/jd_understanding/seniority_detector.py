"""
src/jd_understanding/seniority_detector.py
==========================================
Detects required role experience thresholds from text parameters.
"""

from typing import Dict, Any

def detect_seniority(jd_parsed: Dict[str, Any]) -> str:
    """Classifies target job requirements into senior, mid, or junior frameworks."""
    text_content = (jd_parsed.get("skills_block", "") + " " + jd_parsed.get("title", "")).lower()
    
    if any(kw in text_content for kw in ["lead", "principal", "architect", "manager"]):
        return "lead"
    if any(kw in text_content for kw in ["senior", "sr", "experienced", "5+ years"]):
        return "senior"
    if any(kw in text_content for kw in ["junior", "jr", "entry", "intern"]):
        return "junior"
        
    return "mid"