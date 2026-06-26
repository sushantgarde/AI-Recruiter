"""
src/fraud_detection/fraud_penalty.py
====================================
Applies down-scaling factors to suspicious profile records.
"""

from typing import List, Dict

def apply_fraud_penalties(composite_scores: List[float], fraud_flags: Dict[str, List[bool]]) -> List[float]:
    """
    Applies standard score reductions to any flagged fraudulent profiles[cite: 1, 2].
    """
    penalized_scores = list(composite_scores)
    num_profiles = len(composite_scores)
    
    for i in range(num_profiles):
        # Check if the profile was flagged by any fraud detector rule[cite: 1, 2]
        has_fraud = any(flags_list[i] for flags_list in fraud_flags.values() if flags_list)
        if has_fraud:
            # Apply a 50% score penalty to drop the candidate out of the top shortlist[cite: 1]
            penalized_scores[i] *= 0.50
            
    return penalized_scores