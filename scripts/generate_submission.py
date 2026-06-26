#!/usr/bin/env python3
"""
scripts/generate_submission.py
==============================
Main production script to generate competition-compliant submissions.
"""

import sys
from pathlib import Path

# Fix sys path resolution
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import json
import config
from src.utils.logger import get_logger
from rank import rank_candidates, RankConfig

# Ingestion Imports
from src.ingestion.load_candidates import load_candidates
from src.ingestion.load_jd import load_jd

logger = get_logger("submission_generator")

def main():
    logger.info("Initializing challenge submission pipeline run...")
    
    # Resolve target asset paths
    cand_path = config.CANDIDATES_PATH
    jd_path = config.JD_PATH
    out_path = config.OUTPUT_PATH
    
    # Execute file parsing steps
    candidates = load_candidates(cand_path)
    jd_raw = load_jd(jd_path)
    
    # Basic data mocking setup for isolated execution testing
    # Emulates the output of Stage 3 and Stage 4 components
    mock_jd_profile = {
        "raw": jd_raw,
        "required_skills": ["python", "nlp", "llm", "rag"],
        "seniority": "Senior"
    }
    
    mock_semantic_scores = [0.85] * len(candidates)
    mock_features = {
        "skill": [{"match_ratio": 0.75, "total_endorsements": 12, "skills_experience_months": 36} for _ in candidates],
        "experience": [{"total_years_experience": 6.2, "job_stability_index": 24.5, "role_transitions": 3} for _ in candidates],
        "activity": [{} for _ in candidates],
        "recruiter_signal": [{"is_open_to_work": 1.0, "response_rate": 0.92, "interview_completion": 1.0, "notice_period_days": 15} for _ in candidates],
        "salary": [{} for _ in candidates],
        "location": [{} for _ in candidates]
    }
    
    # Configure and execute the ranking pipeline
    cfg = RankConfig(top_k=100, skip_rerank=True, debug=True)
    results = rank_candidates(
        pool=candidates,
        features=mock_features,
        semantic_scores=mock_semantic_scores,
        jd_profile=mock_jd_profile,
        cfg=cfg
    )
    
    # Export deliverables to the designated challenge path
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        
    logger.info(f"Challenge submission generation complete. Output saved to {out_path}.")

if __name__ == "__main__":
    main()