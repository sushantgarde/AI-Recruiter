"""
src/scoring/salary_score.py
===========================
Scores candidate budget compliance and financial feasibility.
"""

from typing import List, Dict, Any

def compute_salary_score(salary_features: List[Dict[str, Any]]) -> List[float]:
    """Scores compensation match vectors, heavily penalizing budget overflow."""
    scores = []
    for feat in salary_features:
        within_budget = feat.get("is_within_budget", 1.0)
        overflow = feat.get("budget_overflow_delta", 0.0)
        
        if within_budget == 1.0:
            score = 1.0
        else:
            # Degrade score as the budget overflow delta grows
            score = max(0.0, 1.0 - (overflow / 1000000.0))
        scores.append(float(score))
    return scores