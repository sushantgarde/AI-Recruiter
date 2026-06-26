from __future__ import annotations
 
import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any
 
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
 
import config
from src.utils.logger import get_logger
from src.utils.metrics import PipelineTimer
from src.utils.file_manager import save_output
 
# ── Scoring ──────────────────────────────────────────────────────────────────
from src.scoring.semantic_score import compute_semantic_score
from src.scoring.skill_score import compute_skill_score
from src.scoring.career_score import compute_career_score
from src.scoring.recruitability_score import compute_recruitability_score
from src.scoring.market_score import compute_market_score
from src.scoring.engagement_score import compute_engagement_score
from src.scoring.salary_score import compute_salary_score
from src.scoring.location_score import compute_location_score
from src.scoring.composite_ranker import compute_composite_score
from src.scoring.final_score import apply_final_score
 
# ── Fraud Detection ──────────────────────────────────────────────────────────
from src.fraud_detection.honeypot_detector import detect_honeypots
from src.fraud_detection.timeline_validator import validate_timelines
from src.fraud_detection.skill_consistency_checker import check_skill_consistency
from src.fraud_detection.experience_checker import check_experience_integrity
from src.fraud_detection.fraud_penalty import apply_fraud_penalties
 
# ── Reranking ────────────────────────────────────────────────────────────────
from src.reranking.pairwise_ranker import pairwise_rank
from src.reranking.elo_ranker import elo_rank
from src.reranking.topk_refinement import refine_top_k
 
# ── Reasoning ────────────────────────────────────────────────────────────────
from src.reasoning.reasoning_builder import build_reasoning
from src.reasoning.evidence_extractor import extract_evidence
from src.reasoning.template_engine import render_reasoning
 
# ── Validators ───────────────────────────────────────────────────────────────
from src.validators.submission_validator import validate_submission
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Config dataclass
# ─────────────────────────────────────────────────────────────────────────────
 
class RankConfig:
    """All tunable knobs for the ranking sub-pipeline."""
 
    def __init__(
        self,
        top_k: int               = config.TOP_K,
        rerank_k: int            = config.RERANK_TOP_K,
        skip_rerank: bool        = False,
        skip_fraud: bool         = False,
        skip_reasoning: bool     = False,
        normalise_scores: bool   = True,
        weights: dict | None     = None,
        debug: bool              = False,
    ):
        self.top_k             = top_k
        self.rerank_k          = rerank_k
        self.skip_rerank       = skip_rerank
        self.skip_fraud        = skip_fraud
        self.skip_reasoning    = skip_reasoning
        self.normalise_scores  = normalise_scores
        self.debug             = debug
 
        # Score dimension weights — must sum to 1.0
        self.weights = weights or {
            "semantic":       0.25,
            "skill":          0.20,
            "career":         0.15,
            "recruitability": 0.15,
            "market":         0.10,
            "engagement":     0.05,
            "salary":         0.05,
            "location":       0.05,
        }
        self._validate_weights()
 
    def _validate_weights(self) -> None:
        total = round(sum(self.weights.values()), 6)
        if abs(total - 1.0) > 1e-4:
            raise ValueError(
                f"Score weights must sum to 1.0 — got {total}. "
                f"Weights: {self.weights}"
            )
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R1 — Composite Scoring
# ─────────────────────────────────────────────────────────────────────────────
 
def _compute_all_scores(
    pool: list[dict],
    features: dict[str, Any],
    semantic_scores: list[float],
    cfg: RankConfig,
    logger,
) -> dict[str, list[float]]:
    """Run every scoring dimension and return a dict of lists."""
    logger.debug("  R1 │ Computing all score dimensions …")
 
    raw_scores: dict[str, list[float]] = {
        "semantic":       compute_semantic_score(semantic_scores),
        "skill":          compute_skill_score(features.get("skill", [])),
        "career":         compute_career_score(features.get("experience", [])),
        "recruitability": compute_recruitability_score(
                              features.get("recruiter_signal", [])),
        "market":         compute_market_score(features.get("recruiter_signal", [])),
        "engagement":     compute_engagement_score(features.get("activity", [])),
        "salary":         compute_salary_score(features.get("salary", [])),
        "location":       compute_location_score(features.get("location", [])),
    }
 
    if cfg.normalise_scores:
        raw_scores = _minmax_normalise(raw_scores)
        logger.debug("  R1 │ Min-max normalisation applied to all dimensions")
 
    return raw_scores
 
 
def _minmax_normalise(
    score_dict: dict[str, list[float]],
) -> dict[str, list[float]]:
    """Min-max normalise each scoring dimension to [0, 1]."""
    normalised = {}
    for key, values in score_dict.items():
        lo  = min(values) if values else 0.0
        hi  = max(values) if values else 1.0
        rng = hi - lo if hi != lo else 1.0
        normalised[key] = [(v - lo) / rng for v in values]
    return normalised
 
 
def _build_composite(
    raw_scores: dict[str, list[float]],
    weights: dict[str, float],
    n: int,
) -> list[float]:
    """Weighted sum → composite score per candidate."""
    composite = [0.0] * n
    for dim, weight in weights.items():
        dim_scores = raw_scores.get(dim, [0.0] * n)
        for i, s in enumerate(dim_scores):
            composite[i] += weight * s
    return composite
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R2 — Fraud Penalty
# ─────────────────────────────────────────────────────────────────────────────
 
def _apply_fraud(
    pool: list[dict],
    features: dict[str, Any],
    composite: list[float],
    cfg: RankConfig,
    logger,
) -> tuple[list[float], dict[str, list[bool]]]:
    """Detect fraud signals across four rule families and apply penalties."""
    if cfg.skip_fraud:
        logger.debug("  R2 │ Fraud detection skipped")
        # Return fallback dictionary with empty boolean arrays for validation consistency
        empty_flags = {k: [False] * len(pool) for k in ["honeypot", "timeline", "skill", "experience"]}
        return composite, empty_flags
 
    logger.debug("  R2 │ Running fraud & honeypot detectors …")
 
    fraud_flags = {
        "honeypot":   detect_honeypots(pool),
        "timeline":   validate_timelines(pool),
        "skill":      check_skill_consistency(pool, features.get("skill", [])),
        "experience": check_experience_integrity(
                          pool, features.get("experience", [])),
    }
 
    flagged = [
        i for i in range(len(pool))
        if any(flags[i] for flags in fraud_flags.values())
    ]
    logger.debug(f"  R2 │ {len(flagged)}/{len(pool)} candidates flagged")
 
    penalised = apply_fraud_penalties(composite, fraud_flags)
    return penalised, fraud_flags
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R3 — Sort & Select Rerank Pool
# ─────────────────────────────────────────────────────────────────────────────
 
def _select_rerank_pool(
    pool: list[dict],
    scores: list[float],
    rerank_k: int,
) -> tuple[list[dict], list[float], list[int], list[int]]:
    """Sort by score descending and chunk target subsets."""
    sorted_idx   = sorted(range(len(pool)), key=lambda i: scores[i], reverse=True)
    k            = min(rerank_k, len(pool))
    top_indices  = sorted_idx[:k]
    rest_indices = sorted_idx[k:]
    top_pool     = [pool[i] for i in top_indices]
    top_scores   = [scores[i] for i in top_indices]
    return top_pool, top_scores, top_indices, rest_indices
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R4 — Pairwise ELO Re-ranking
# ─────────────────────────────────────────────────────────────────────────────
 
def _run_reranking(
    pool: list[dict],
    scores: list[float],
    jd_profile: dict,
    cfg: RankConfig,
    logger,
) -> list[float]:
    """Pairwise ELO re-ranking on top-rerank_k candidates."""
    if cfg.skip_rerank:
        logger.debug("  R4 │ Pairwise re-ranking skipped")
        return scores
 
    top_pool, top_scores, top_idx, rest_idx = _select_rerank_pool(
        pool, scores, cfg.rerank_k
    )
 
    logger.debug(f"  R4 │ Pairwise comparisons on top-{len(top_pool)} candidates …")
 
    pairwise_results = pairwise_rank(top_pool, top_scores, jd_profile)
    elo_scores       = elo_rank(pairwise_results)
    refined_scores   = refine_top_k(top_pool, elo_scores, jd_profile)
 
    merged = [0.0] * len(pool)
    for rank_i, orig_i in enumerate(top_idx):
        merged[orig_i] = refined_scores[rank_i]
    for orig_i in rest_idx:
        merged[orig_i] = scores[orig_i]
 
    logger.debug("  R4 │ ELO re-ranking merged back into full pool")
    return merged
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R5 — Final Score & Top-K Selection
# ─────────────────────────────────────────────────────────────────────────────
 
def _select_top_k(
    pool: list[dict],
    raw_scores: dict[str, list[float]],
    final_scores_list: list[float],
    fraud_flags: dict[str, list[bool]],
    top_k: int,
) -> list[tuple[dict, dict]]:
    """Build standardized multi-factor map and apply final score schemas."""
    score_map = {
        i: {
            "composite":      final_scores_list[i],
            "semantic":       raw_scores.get("semantic",       [0.0] * len(pool))[i],
            "skill":          raw_scores.get("skill",          [0.0] * len(pool))[i],
            "career":         raw_scores.get("career",         [0.0] * len(pool))[i],
            "recruitability": raw_scores.get("recruitability", [0.0] * len(pool))[i],
            "market":         raw_scores.get("market",         [0.0] * len(pool))[i],
            "engagement":     raw_scores.get("engagement",     [0.0] * len(pool))[i],
            "salary":         raw_scores.get("salary",         [0.0] * len(pool))[i],
            "location":       raw_scores.get("location",       [0.0] * len(pool))[i],
            "fraud_flags": {
                key: flags[i]
                for key, flags in fraud_flags.items()
            },
        }
        for i in range(len(pool))
    }
 
    final_scored = apply_final_score(pool, score_map)
 
    sorted_pairs = sorted(
        zip(pool, final_scored),
        key=lambda x: x[1]["final_score"],
        reverse=True,
    )
    return sorted_pairs[:top_k]
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Sub-stage R6 — Reasoning Attachment
# ─────────────────────────────────────────────────────────────────────────────
 
def _attach_reasoning(
    top_k_pairs: list[tuple[dict, dict]],
    jd_profile: dict,
    cfg: RankConfig,
    logger,
) -> list[dict[str, Any]]:
    """Attach text reason logs highlighting key data insights."""
    results = []
    for rank, (candidate, score_obj) in enumerate(top_k_pairs, start=1):
 
        reasoning_text = ""
        if not cfg.skip_reasoning:
            evidence       = extract_evidence(candidate, score_obj, jd_profile)
            reasoning_blob = build_reasoning(candidate, evidence, jd_profile)
            reasoning_text = render_reasoning(reasoning_blob, candidate, score_obj, rank)
 
        results.append({
            "rank":            rank,
            "candidate_id":    candidate.get("id"),
            "name":            candidate.get("name", "Unknown"),
            "headline":        candidate.get("headline", ""),
            "current_title":   candidate.get("current_title", ""),
            "location":        candidate.get("location", ""),
            "final_score":     round(score_obj["final_score"], 6),
            "score_breakdown": {
                k: round(v, 6) if isinstance(v, float) else v
                for k, v in score_obj.items()
                if k != "final_score"
            },
            "fraud_flags":     score_obj.get("fraud_flags", {}),
            "reasoning":       reasoning_text,
        })
 
    logger.debug(f"  R6 │ Reasoning attached for {len(results)} candidates")
    return results
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Public API
# ─────────────────────────────────────────────────────────────────────────────
 
def rank_candidates(
    pool: list[dict],
    features: dict[str, Any],
    semantic_scores: list[float],
    jd_profile: dict,
    cfg: RankConfig | None = None,
    logger=None,
) -> list[dict[str, Any]]:
    """Core ranking engine architecture exported safely across the workspace."""
    cfg    = cfg    or RankConfig()
    logger = logger or get_logger("ranker", debug=cfg.debug)
    timer  = PipelineTimer()
 
    if not pool:
        logger.warning("rank_candidates: empty pool received — returning []")
        return []
 
    n = len(pool)
    logger.info(f"  Ranking pool of {n} candidates → top-{cfg.top_k}")
 
    # R1 — Composite Scoring
    with timer.track("R1_composite"):
        raw_scores = _compute_all_scores(pool, features, semantic_scores, cfg, logger)
        composite  = _build_composite(raw_scores, cfg.weights, n)
 
    # R2 — Fraud Penalty
    with timer.track("R2_fraud"):
        penalised, fraud_flags = _apply_fraud(
            pool, features, composite, cfg, logger
        )
 
    # R4 — Pairwise ELO Re-ranking
    with timer.track("R4_rerank"):
        final_scores_list = _run_reranking(
            pool, penalised, jd_profile, cfg, logger
        )
 
    # R5 — Final Top-K Selection
    with timer.track("R5_topk"):
        top_k_pairs = _select_top_k(
            pool, raw_scores, final_scores_list, fraud_flags, cfg.top_k
        )
 
    # R6 — Reasoning
    with timer.track("R6_reasoning"):
        results = _attach_reasoning(top_k_pairs, jd_profile, cfg, logger)
 
    timer.log_summary(logger)
    return results
 
 
# ─────────────────────────────────────────────────────────────────────────────
# Individual Score Processing Utility
# ─────────────────────────────────────────────────────────────────────────────
 
def score_candidate(
    candidate: dict,
    features: dict[str, Any],
    semantic_score: float,
    jd_profile: dict,
    cfg: RankConfig | None = None,
) -> dict[str, float]:
    """Score a single candidate layout for granular engineering tests."""
    cfg = cfg or RankConfig()
 
    raw = {
        "semantic":       compute_semantic_score([semantic_score])[0],
        "skill":          compute_skill_score([features.get("skill", {})])[0],
        "career":         compute_career_score([features.get("experience", {})])[0],
        "recruitability": compute_recruitability_score(
                              [features.get("recruiter_signal", {})])[0],
        "market":         compute_market_score(
                              [features.get("recruiter_signal", {})])[0],
        "engagement":     compute_engagement_score([features.get("activity", {})])[0],
        "salary":         compute_salary_score([features.get("salary", {})])[0],
        "location":       compute_location_score([features.get("location", {})])[0],
    }
 
    composite = sum(cfg.weights[k] * v for k, v in raw.items())
 
    return {
        **raw,
        "composite": round(composite, 6),
    }
 
 
# ─────────────────────────────────────────────────────────────────────────────
# CLI Execution Entrypoint
# ─────────────────────────────────────────────────────────────────────────────
 
def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(
        description="rank.py — standalone ranking engine for AI Recruiter"
    )
    p.add_argument("--pool",       required=True, help="Path to pool JSONL")
    p.add_argument("--features",   default=None,  help="Path to features JSON")
    p.add_argument("--semantic",   default=None,  help="Path to semantic scores JSON")
    p.add_argument("--jd",         default=config.JD_PATH, help="Path to JD file")
    p.add_argument("--output",     default=config.OUTPUT_PATH, help="Output destination")
    p.add_argument("--top-k",      type=int, default=config.TOP_K)
    p.add_argument("--rerank-k",   type=int, default=config.RERANK_TOP_K)
    p.add_argument("--no-rerank",  action="store_true")
    p.add_argument("--no-fraud",   action="store_true")
    p.add_argument("--no-reasoning", action="store_true")
    p.add_argument("--debug",      action="store_true")
    return p.parse_args()
 
 
def _load_jsonl(path: str) -> list[dict]:
    records = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records
 
 
def _load_json(path: str) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)
 
 
def _load_jd_profile(jd_path: str) -> dict:
    p = Path(jd_path)
    if p.suffix == ".json":
        return _load_json(jd_path)
    text = p.read_text(encoding="utf-8")
    return {"raw": text, "parsed": {}, "requirements": {}}
 
 
def main() -> None:
    args   = _parse_args()
    logger = get_logger("rank_cli", debug=args.debug)
 
    logger.info("=" * 60)
    logger.info("  rank.py — Standalone Ranking Engine")
    logger.info("=" * 60)
 
    start = time.time()
 
    pool = _load_jsonl(args.pool)
    features = _load_json(args.features) if args.features else {}
    semantic_scores = _load_json(args.semantic) if args.semantic else [0.5] * len(pool)
    jd_profile = _load_jd_profile(args.jd)
 
    cfg = RankConfig(
        top_k          = args.top_k,
        rerank_k       = args.rerank_k,
        skip_rerank    = args.no_rerank,
        skip_fraud     = args.no_fraud,
        skip_reasoning = args.no_reasoning,
        debug          = args.debug,
    )
 
    results = rank_candidates(
        pool=pool, features=features, semantic_scores=semantic_scores, jd_profile=jd_profile, cfg=cfg, logger=logger
    )
 
    validate_submission(results)
    save_output(results, args.output)
 
    elapsed = time.time() - start
    logger.info(f"  Done. {len(results)} candidates ranked in {elapsed:.2f}s")
 
 
if __name__ == "__main__":
    main()