"""
main.py — AI Recruiter Pipeline Orchestrator
=============================================
Entry point for the full multi-stage recruiting engine.
"""

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from src.utils.logger import get_logger
from src.utils.file_manager import ensure_dirs, save_output
from src.utils.metrics import PipelineTimer

# ── Import Shared Engine Layers ──────────────────────────────────────────────
from rank import rank_candidates, RankConfig

# ── Ingestion ────────────────────────────────────────────────────────────────
from src.ingestion.load_candidates import load_candidates
from src.ingestion.load_jd import load_jd
from src.ingestion.schema_validator import validate_candidates

# ── Preprocessing ────────────────────────────────────────────────────────────
from src.preprocessing.text_cleaner import clean_candidates
from src.preprocessing.skill_normalizer import normalize_skills
from src.preprocessing.title_normalizer import normalize_titles
from src.preprocessing.location_normalizer import normalize_locations
from src.preprocessing.company_normalizer import normalize_companies

# ── JD Understanding ─────────────────────────────────────────────────────────
from src.jd_understanding.jd_parser import parse_jd
from src.jd_understanding.skill_extractor import extract_required_skills
from src.jd_understanding.seniority_detector import detect_seniority
from src.jd_understanding.industry_detector import detect_industry
from src.jd_understanding.requirements_classifier import classify_requirements

# ── Embeddings ───────────────────────────────────────────────────────────────
from src.embeddings.embedding_generator import generate_embeddings
from src.embeddings.faiss_index import build_faiss_index, retrieve_top_k
from src.embeddings.semantic_matcher import compute_semantic_scores

# ── Feature Extraction ───────────────────────────────────────────────────────
from src.features.skill_features import extract_skill_features
from src.features.experience_features import extract_experience_features
from src.features.education_features import extract_education_features
from src.features.activity_features import extract_activity_features
from src.features.recruiter_signal_features import extract_recruiter_signals
from src.features.salary_features import extract_salary_features
from src.features.location_features import extract_location_features
from src.features.graph_features import extract_graph_features

# ── Validators ───────────────────────────────────────────────────────────────
from src.validators.submission_validator import validate_submission


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="AI Recruiter — multi-stage candidate ranking pipeline"
    )
    parser.add_argument("--candidates",   type=str, default=config.CANDIDATES_PATH)
    parser.add_argument("--jd",           type=str, default=config.JD_PATH)
    parser.add_argument("--output",       type=str, default=config.OUTPUT_PATH)
    parser.add_argument("--top-k",        type=int, default=config.TOP_K)
    parser.add_argument("--retrieval-k",  type=int, default=config.RETRIEVAL_TOP_K)
    parser.add_argument("--rerank-k",     type=int, default=config.RERANK_TOP_K)
    parser.add_argument("--no-rerank",    action="store_true", default=False)
    parser.add_argument("--no-fraud",     action="store_true", default=False)
    parser.add_argument("--debug",        action="store_true", default=False)
    return parser.parse_args()


def stage_ingest(args, logger):
    logger.info("── Stage 1/10 │ Ingestion ──────────────────────────────────")
    raw_candidates = load_candidates(args.candidates)
    logger.info(f"  Loaded {len(raw_candidates)} raw candidates from {args.candidates}")

    jd_raw = load_jd(args.jd)
    valid_candidates, invalid_count = validate_candidates(raw_candidates)
    if invalid_count:
        logger.warning(f"  Dropped {invalid_count} candidates that failed validation")
    return valid_candidates, jd_raw


def stage_preprocess(candidates, logger):
    logger.info("── Stage 2/10 │ Preprocessing ──────────────────────────────")
    candidates = clean_candidates(candidates)
    candidates = normalize_skills(candidates)
    candidates = normalize_titles(candidates)
    candidates = normalize_locations(candidates)
    candidates = normalize_companies(candidates)
    return candidates


def stage_jd_understanding(jd_raw, logger):
    logger.info("── Stage 3/10 │ JD Understanding ───────────────────────────")
    jd_parsed       = parse_jd(jd_raw)
    required_skills = extract_required_skills(jd_parsed)
    seniority       = detect_seniority(jd_parsed)
    industry        = detect_industry(jd_parsed)
    requirements    = classify_requirements(jd_parsed)

    return {
        "raw": jd_raw,
        "parsed": jd_parsed,
        "required_skills": required_skills,
        "seniority": seniority,
        "industry": industry,
        "requirements": requirements,
    }


def stage_semantic_retrieval(candidates, jd_profile, retrieval_k, logger):
    logger.info("── Stage 4/10 │ Semantic Embedding & Retrieval ──────────────")
    candidate_embeddings = generate_embeddings(candidates)
    jd_embedding = generate_embeddings([jd_profile])[0]
    index = build_faiss_index(candidate_embeddings)

    actual_k = min(retrieval_k, len(candidates))
    top_indices, distances = retrieve_top_k(index, jd_embedding, k=actual_k)

    pool = [candidates[i] for i in top_indices]
    pool_embeddings = [candidate_embeddings[i] for i in top_indices]
    semantic_scores = compute_semantic_scores(pool_embeddings, jd_embedding)
    return pool, semantic_scores


def stage_feature_extraction(pool, jd_profile, logger):
    logger.info("── Stage 5/10 │ Feature Extraction ─────────────────────────")
    features = {
        "skill":            extract_skill_features(pool, jd_profile),
        "experience":       extract_experience_features(pool, jd_profile),
        "education":        extract_education_features(pool),
        "activity":         extract_activity_features(pool),
        "recruiter_signal": extract_recruiter_signals(pool),
        "salary":           extract_salary_features(pool, jd_profile),
        "location":         extract_location_features(pool, jd_profile),
        "graph":            extract_graph_features(pool)
    }
    return features


def main() -> None:
    args   = parse_args()
    logger = get_logger("ai_recruiter", debug=args.debug)
    timer  = PipelineTimer()

    logger.info("=" * 65)
    logger.info("  AI RECRUITER — Multi-Stage Candidate Ranking Pipeline")
    logger.info("=" * 65)

    ensure_dirs([
        config.PROCESSED_DIR, config.EMBEDDINGS_DIR, config.OUTPUT_DIR,
        config.CACHE_DIR, config.LOGS_DIR, config.ARTIFACTS_DIR,
    ])

    pipeline_start = time.time()

    try:
        with timer.track("ingestion"):
            candidates, jd_raw = stage_ingest(args, logger)

        with timer.track("preprocessing"):
            candidates = stage_preprocess(candidates, logger)

        with timer.track("jd_understanding"):
            jd_profile = stage_jd_understanding(jd_raw, logger)

        with timer.track("semantic_retrieval"):
            pool, semantic_scores = stage_semantic_retrieval(
                candidates, jd_profile, args.retrieval_k, logger
            )

        with timer.track("feature_extraction"):
            features = stage_feature_extraction(pool, jd_profile, logger)

        # ── Stages 6 to 9 Handled Elegantly via rank.py Core Engines ────────
        logger.info("── Stages 6-9/10 │ Delegating Ranking Stack Execution ──────")
        rank_cfg = RankConfig(
            top_k=args.top_k,
            rerank_k=args.rerank_k,
            skip_rerank=args.no_rerank,
            skip_fraud=args.no_fraud,
            debug=args.debug
        )
        
        results = rank_candidates(
            pool=pool,
            features=features,
            semantic_scores=semantic_scores,
            jd_profile=jd_profile,
            cfg=rank_cfg,
            logger=logger
        )

        # ── Stage 10 — Output & Validation ──────────────────────────────────
        logger.info("── Stage 10/10 │ Output & Validation ───────────────────────")
        validate_submission(results)
        save_output(results, args.output)
        logger.info(f"  Final submission saved successfully → {args.output}")

    except KeyboardInterrupt:
        logger.warning("Pipeline interrupted by user.")
        sys.exit(1)
    except Exception as exc:
        logger.exception(f"Pipeline failed: {exc}")
        sys.exit(1)

    total_elapsed = time.time() - pipeline_start
    logger.info("=" * 65)
    logger.info(f"  PIPELINE COMPLETE │ Total Wall Time: {total_elapsed:.2f}s")
    logger.info("=" * 65)


if __name__ == "__main__":
    main()