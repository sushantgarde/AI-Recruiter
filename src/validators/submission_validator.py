"""
src/validators/submission_validator.py
======================================
Validates final output schemas against challenge submission formats.
"""

from typing import List, Dict, Any

def validate_submission(results: List[Dict[str, Any]]) -> None:
    """
    Asserts that the output array contains required submission keys: rank, candidate_id, final_score.
    """
    if not results:
        raise ValueError("Pipeline generated an empty results submission payload.")
        
    required_keys = {"rank", "candidate_id", "final_score", "reasoning"}
    for idx, record in enumerate(results):
        missing = required_keys - set(record.keys())
        if missing:
            raise KeyError(f"Submission record index {idx} is missing required evaluation targets: {missing}")