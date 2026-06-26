"""
src/reasoning/reasoning_builder.py
==================================
Builds structured explanations to justify candidate rankings.
"""

from typing import Dict, Any

def build_reasoning(candidate: Dict[str, Any], evidence: Dict[str, Any], jd_profile: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compiles matching indicators and warning signs into an explanatory log payload[cite: 2].
    """
    score_breakdown = evidence.get("score_breakdown", {})
    fraud_flags = evidence.get("fraud_flags", {})
    
    summary_verdict = "Highly qualified match showing strong skill alignment and high reachability."
    
    if any(fraud_flags.values()):
        summary_verdict = "WARNING: Profile evaluation indicates potential data inconsistency or invalid timeline details."
    elif score_breakdown.get("recruitability", 0.0) < 0.3:
        summary_verdict = "Strong skills matching, but show low availability or long notice period delays."
        
    return {
        "verdict": summary_verdict,
        "key_strengths": [
            f"Technical skill match ratio of {score_breakdown.get('skill', 0.0)*100:.1f}%",
            f"Sourcing response probability index at {score_breakdown.get('recruitability', 0.0)*100:.1f}%"
        ],
        "risk_assessment": "Clear profile records" if not any(fraud_flags.values()) else "Timeline discrepancies detected"
    }