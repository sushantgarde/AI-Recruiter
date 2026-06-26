"""
src/fraud_detection/honeypot_detector.py
========================================
Flags physically impossible timelines or skill padding (honeypot triggers).
"""

from typing import List, Dict, Any

def detect_honeypots(pool: List[Dict[str, Any]]) -> List[bool]:
    """
    Flags impossible profiles (e.g., claiming 8 years of Python experience with only 2 total years of experience)[cite: 1].
    """
    flags = []
    for cand in pool:
        experience_history = cand.get("experience", [])
        total_exp_months = sum(job.get("duration", 0) for job in experience_history)
        
        skills_history = cand.get("skills", [])
        is_fraudulent = False
        
        for sk in skills_history:
            # Rule Family 1: Skill tenure greater than lifetime professional tenure[cite: 1]
            if sk.get("duration", 0) > total_exp_months and total_exp_months > 0:
                is_fraudulent = True
                break
                
            # Rule Family 2: Hyper-inflated expert indices[cite: 1]
            if sk.get("duration", 0) > 240: # Flag any single technology claiming over 20 continuous years
                is_fraudulent = True
                break
                
        flags.append(is_fraudulent)
    return flags