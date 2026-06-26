"""
src/reasoning/evidence_extractor.py
===================================
Extracts explicit proof metrics from candidates for generating recruiter-facing logic.
"""

from typing import Dict, Any

def extract_evidence(candidate: Dict[str, Any], score_obj: Dict[str, Any], jd_profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Gathers key validation highlights across the candidate profile.
    """
    skills = [s.get("name", "").lower() for s in candidate.get("skills", [])]
    must_haves = jd_profile.get("requirements", {}).get("must_have", [])
    
    matched_must_haves = [m for m in must_haves if m in skills]
    fraud_map = score_obj.get("fraud_flags", {})
    
    return {
        "candidate_name": candidate.get("name", "Unknown"),
        "final_score": score_obj.get("final_score", 0.0),
        "matched_must_haves": matched_must_haves,
        "total_must_haves_count": len(must_haves),
        "is_flagged": any(fraud_map.values()) if isinstance(fraud_map, dict) else False,
        "current_title": candidate.get("current_title", "Professional")
    }