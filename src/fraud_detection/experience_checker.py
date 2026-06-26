"""
src/fraud_detection/experience_checker.py
==========================================
Identifies seniority titles that do not align with historical professional tenure.
"""

from typing import List, Dict, Any

def check_experience_integrity(pool: List[Dict[str, Any]], exp_features: List[Dict[str, Any]]) -> List[bool]:
    """Catches drastic mismatches between claimed seniority titles and actual cumulative tenure."""
    flags = []
    for cand in pool:
        is_suspect = False
        current_title = cand.get("current_title", "")
        experience = cand.get("experience", [])
        total_months = sum(exp.get("duration", 0) for exp in experience)
        
        # Flag if candidate claims a principal/lead role with minimal experience
        if any(kw in current_title for kw in ["lead", "principal", "director", "architect"]):
            if total_months < 24:  # Less than 2 years of experience is a major anomaly
                is_suspect = True
                
        flags.append(is_suspect)
    return flags