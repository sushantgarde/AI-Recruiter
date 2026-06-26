"""
src/features/salary_features.py
===============================
Extracts budget compatibility parameters and calculates compensation delta fields.
"""

from typing import List, Dict, Any

def extract_salary_features(pool: List[Dict[str, Any]], jd_profile: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Calculates salary expectations against target job budget bounds."""
    # Assume a standard baseline default fallback budget matrix if not explicitly parsed
    jd_max_budget = float(jd_profile.get("parsed", {}).get("max_salary", 4000000)) 
    features_list = []
    
    for cand in pool:
        signals = cand.get("redrob_signals", {})
        expected_salary = float(signals.get("salary_expectations", 0.0))
        
        # Lower delta indicates a candidate is within budget limits
        delta = expected_salary - jd_max_budget
        features_list.append({
            "cand_id": cand.get("id"),
            "expected_salary": expected_salary,
            "is_within_budget": 1.0 if expected_salary <= jd_max_budget else 0.0,
            "budget_overflow_delta": max(0.0, delta)
        })
    return features_list    