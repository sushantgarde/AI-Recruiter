from typing import Dict, Any

def validate_candidate_schema(candidate: Dict[str, Any]) -> bool:
    """Evaluates individual candidate structural safety parameters."""
    return "id" in candidate and isinstance(candidate.get("skills"), list)