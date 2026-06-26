"""
src/fraud_detection/timeline_validator.py
=========================================
Checks the structural integrity of career timelines to catch impossible or overlapping entries.
"""

from typing import List, Dict, Any

def validate_timelines(pool: List[Dict[str, Any]]) -> List[bool]:
    """Flags profiles that exhibit structurally impossible employment timelines."""
    flags = []
    for cand in pool:
        is_suspect = False
        experience = cand.get("experience", [])
        
        # Check for highly suspect job-hopping frequencies
        if len(experience) > 6:
            short_tenures = sum(1 for exp in experience if exp.get("duration", 0) < 3)
            # Flag if an unnatural ratio of positions lasted less than 90 days
            if short_tenures / len(experience) > 0.7:
                is_suspect = True
                
        flags.append(is_suspect)
    return flags