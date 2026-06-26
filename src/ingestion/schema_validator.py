"""
src/ingestion/schema_validator.py
=================================
Advanced resilient schema interpreter that dynamically maps capitalizations 
and deeply nested data nodes into canonical pipeline tracking blocks.
"""

from typing import List, Dict, Any, Tuple
from src.utils.logger import get_logger

logger = get_logger("ingestion")

def validate_candidates(raw_candidates: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], int]:
    """
    Normalizes structurally unique or case-variant JSON keys into explicit pipeline structures.
    """
    valid_pool = []
    
    for idx, raw_cand in enumerate(raw_candidates):
        # Create a clean operational dictionary for this candidate record
        cand = dict(raw_cand)
        
        # 1. Normalize structural variations of IDs
        if "id" not in cand:
            for alt_id in ["candidate_id", "cand_id", "id_candidate", "Id", "ID", "Key"]:
                if alt_id in cand:
                    cand["id"] = str(cand[alt_id])
                    break
            if "id" not in cand:
                cand["id"] = f"cand_{idx:06d}"

        # 2. Extract and match name/headline strings safely
        cand["name"] = cand.get("name", cand.get("Name", "Unknown"))
        cand["headline"] = cand.get("headline", cand.get("Headline", ""))
        cand["summary"] = cand.get("summary", cand.get("Summary", ""))
        cand["current_title"] = cand.get("current_title", cand.get("Current_Title", cand.get("title", "")))
        cand["location"] = cand.get("location", cand.get("Location", ""))

        # 3. Handle nested or uppercase variant Array Structures
        skills_raw = cand.get("skills", cand.get("Skills", cand.get("skills_layer", [])))
        cand["skills"] = skills_raw if isinstance(skills_raw, list) else []

        exp_raw = cand.get("experience", cand.get("Experience", cand.get("work_history", [])))
        cand["experience"] = exp_raw if isinstance(exp_raw, list) else []

        edu_raw = cand.get("education", cand.get("Education", []))
        cand["education"] = edu_raw if isinstance(edu_raw, list) else []

        # 4. Handle RedRob behavioral signal blocks
        signals_raw = cand.get("redrob_signals", cand.get("signals", cand.get("Signals", {})))
        cand["redrob_signals"] = signals_raw if isinstance(signals_raw, dict) else {}

        valid_pool.append(cand)
            
    logger.info(f"🛡️ Structural mapping complete. Safely bound data layers for {len(valid_pool)} profiles.")
    return valid_pool, 0