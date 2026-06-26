"""
src/fraud_detection/skill_consistency_checker.py
================================================
Catches resume padding by identifying structural anomalies in technical skill durations.
"""

from typing import List, Dict, Any

def check_skill_consistency(pool: List[Dict[str, Any]], skill_features: List[Dict[str, Any]]) -> List[bool]:
    """Identifies artificial skill padding by checking for anomalies in experience durations."""
    flags = []
    for cand in pool:
        is_padded = False
        skills = cand.get("skills", [])
        
        # Flag if a profile lists an unrealistic volume of highly specific skills
        # with identical experience metrics (a common indicator of bot-generated profiles)
        if len(skills) > 15:
            durations = [s.get("duration", 0) for s in skills if s.get("duration", 0) > 0]
            if durations:
                most_common_freq = max(durations.count(x) for x in set(durations))
                if most_common_freq / len(skills) > 0.85:  # Over 85% of skills share an identical duration metric
                    is_padded = True
                    
        flags.append(is_padded)
    return flags