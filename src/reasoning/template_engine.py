"""
src/reasoning/template_engine.py
================================
Renders recruiter-facing reasoning text using structured data attributes.
"""

from typing import Dict, Any

def render_reasoning(reasoning_blob: Dict[str, Any], candidate: Dict[str, Any], score_obj: Dict[str, Any], rank: int) -> str:
    """
    Combines validation signals into a human-readable performance summary log.
    """
    summary = reasoning_blob.get("summary", "")
    
    # Extract embedded attributes from standard score objects
    final_score = score_obj.get("final_score", 0.0)
    fraud_flags = score_obj.get("fraud_flags", {})
    is_compromised = any(fraud_flags.values()) if isinstance(fraud_flags, dict) else False
    
    # Synthesize explainable tracking lines
    output_line = f"Rank #{rank} | {candidate.get('name', 'Unknown')} ({candidate.get('current_title', 'Unspecified')}) "
    output_line += f"scored a final semantic fit rating of {final_score:.4f}. {summary}"
    
    if is_compromised:
        output_line += " ATTENTION: Profile features conflicting background timeline indicators."
        
    return output_line