"""
app.py — AI Recruiter Flask REST API
=============================================
Wraps the full multi-stage ranking pipeline behind a clean REST interface.
Supports candidate CRUD, JD management, pipeline execution, and result retrieval.

Usage:
    python app.py                        # default: host=0.0.0.0, port=5000
    python app.py --port 8080 --debug
    flask --app app run --reload

Endpoints:
    GET    /api/health                   — liveness probe
    GET    /api/candidates               — list all candidates (with pagination & search)
    POST   /api/candidates               — add a single candidate
    POST   /api/candidates/bulk          — bulk upload (JSON array or JSONL text)
    DELETE /api/candidates/<id>          — remove a candidate by id
    GET    /api/jd                       — get current job description
    PUT    /api/jd                       — update job description
    POST   /api/rank                     — trigger the full ranking pipeline
    GET    /api/results                  — get the latest ranking results
    GET    /api/results/<candidate_id>   — get result for a single candidate
    GET    /api/stats                    — pipeline statistics & candidate summary
    DELETE /api/results                  — clear the last results cache
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock, Thread
from typing import Any

# ── Flask ─────────────────────────────────────────────────────────────────────
try:
    from flask import Flask, jsonify, request, abort
    from flask.wrappers import Response
except ImportError as exc:  # pragma: no cover
    sys.exit(
        f"Flask not installed. Run: pip install flask\nOriginal error: {exc}"
    )

# ── Project Root on sys.path ──────────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import config
from src.utils.logger import get_logger
from src.utils.file_manager import ensure_dirs, save_output

# ── Pipeline imports (lazy-safe: imported once at startup) ───────────────────
from rank import rank_candidates, RankConfig
from src.ingestion.load_candidates import load_candidates
from src.ingestion.load_jd import load_jd
from src.ingestion.schema_validator import validate_candidates
from src.preprocessing.text_cleaner import clean_candidates
from src.preprocessing.skill_normalizer import normalize_skills
from src.preprocessing.title_normalizer import normalize_titles
from src.preprocessing.location_normalizer import normalize_locations
from src.preprocessing.company_normalizer import normalize_companies
from src.jd_understanding.jd_parser import parse_jd
from src.jd_understanding.skill_extractor import extract_required_skills
from src.jd_understanding.seniority_detector import detect_seniority
from src.jd_understanding.industry_detector import detect_industry
from src.jd_understanding.requirements_classifier import classify_requirements
from src.embeddings.embedding_generator import generate_embeddings
from src.embeddings.faiss_index import build_faiss_index, retrieve_top_k
from src.embeddings.semantic_matcher import compute_semantic_scores
from src.features.skill_features import extract_skill_features
from src.features.experience_features import extract_experience_features
from src.features.education_features import extract_education_features
from src.features.activity_features import extract_activity_features
from src.features.recruiter_signal_features import extract_recruiter_signals
from src.features.salary_features import extract_salary_features
from src.features.location_features import extract_location_features
from src.features.graph_features import extract_graph_features
from src.validators.submission_validator import validate_submission


# =============================================================================
# App factory & global state
# =============================================================================

logger = get_logger("api_server")

app = Flask(__name__)
app.config["JSON_SORT_KEYS"] = False

# ── Thread-safe mutable state ─────────────────────────────────────────────────
_lock = Lock()

# In-memory candidate store: { candidate_id: candidate_dict }
_candidates: dict[str, dict] = {}

# Current job description (raw text)
_jd_text: str = ""

# Latest ranking results list
_results: list[dict] = []

# Pipeline run metadata
_pipeline_meta: dict = {
    "last_run_at": None,
    "duration_seconds": None,
    "status": "idle",          # idle | running | done | error
    "error": None,
    "total_ranked": 0,
    "total_input": 0,
}

# Startup: hydrate from disk if files exist
def _hydrate_from_disk() -> None:
    """Load candidates and JD from disk into memory on startup."""
    global _jd_text
    ensure_dirs([
        config.PROCESSED_DIR, config.EMBEDDINGS_DIR,
        config.OUTPUT_DIR, config.CACHE_DIR,
        config.LOGS_DIR, config.ARTIFACTS_DIR,
    ])

    # Load candidates
    candidates_path = Path(config.CANDIDATES_PATH)
    if candidates_path.exists():
        raw = load_candidates(str(candidates_path))
        valid, dropped = validate_candidates(raw)
        with _lock:
            for c in valid:
                cid = c.get("id") or _new_id()
                c.setdefault("id", cid)
                _candidates[cid] = c
        logger.info(f"Hydrated {len(valid)} candidates from disk ({dropped} dropped)")

    # Load JD
    jd_path = Path(config.JD_PATH)
    if jd_path.exists():
        _jd_text = load_jd(str(jd_path))
        logger.info(f"Loaded JD from {jd_path} ({len(_jd_text)} chars)")

    # Load last results if they exist
    results_path = Path(config.OUTPUT_PATH)
    if results_path.exists():
        try:
            with open(results_path, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            with _lock:
                _results.extend(loaded)
            logger.info(f"Loaded {len(loaded)} cached results from {results_path}")
        except Exception as e:
            logger.warning(f"Could not load cached results: {e}")


def _new_id() -> str:
    """Generate a unique candidate ID."""
    return f"cand_{uuid.uuid4().hex[:8]}"


# =============================================================================
# Helper utilities
# =============================================================================

def _ok(data: Any = None, message: str = "ok", status: int = 200) -> Response:
    """Standard success envelope."""
    body = {"status": "success", "message": message}
    if data is not None:
        body["data"] = data
    return jsonify(body), status


def _err(message: str, status: int = 400) -> Response:
    """Standard error envelope."""
    return jsonify({"status": "error", "message": message}), status


def _candidate_summary(c: dict) -> dict:
    """Slim candidate view for list endpoints."""
    return {
        "id":            c.get("id"),
        "name":          c.get("name", "Unknown"),
        "headline":      c.get("headline", ""),
        "current_title": c.get("current_title", ""),
        "location":      c.get("location", ""),
        "skills":        c.get("skills", [])[:8],   # preview only
        "years_exp":     c.get("total_experience_years", 0),
        "open_to_work":  c.get("open_to_work", False),
    }


def _build_candidate(payload: dict) -> dict:
    """
    Normalise a raw payload dict into a valid candidate record.
    Assigns an id if missing, stamps created_at.
    """
    cid = payload.get("id") or _new_id()
    candidate = {
        # Identity
        "id":                    cid,
        "name":                  payload.get("name", ""),
        "headline":              payload.get("headline", ""),
        "current_title":         payload.get("current_title", ""),
        "location":              payload.get("location", ""),
        "country":               payload.get("country", ""),
        "email":                 payload.get("email", ""),

        # Skills & experience
        "skills":                payload.get("skills", []),
        "total_experience_years":payload.get("total_experience_years", 0),
        "positions":             payload.get("positions", []),
        "education":             payload.get("education", []),

        # Recruitability signals
        "open_to_work":          payload.get("open_to_work", False),
        "notice_period_days":    payload.get("notice_period_days", 30),
        "response_rate":         payload.get("response_rate", 0.5),
        "expected_salary_usd":   payload.get("expected_salary_usd", None),

        # Activity / market signals
        "profile_views_90d":     payload.get("profile_views_90d", 0),
        "search_appearances_90d":payload.get("search_appearances_90d", 0),
        "recruiter_saves":       payload.get("recruiter_saves", 0),
        "posts_last_90d":        payload.get("posts_last_90d", 0),
        "github_score":          payload.get("github_score", 0.0),
        "last_active_days_ago":  payload.get("last_active_days_ago", 30),

        # Metadata
        "connections":           payload.get("connections", 0),
        "endorsement_count":     payload.get("endorsement_count", 0),
        "certifications":        payload.get("certifications", []),
        "languages":             payload.get("languages", []),

        # Internal
        "_created_at": datetime.now(timezone.utc).isoformat(),
        "_source":     "api",
    }
    return candidate


# =============================================================================
# Pipeline execution (runs in background thread)
# =============================================================================

def _run_pipeline(
    candidates_snapshot: list[dict],
    jd_text: str,
    cfg: RankConfig,
) -> None:
    """
    Full 10-stage pipeline. Mutates global _results and _pipeline_meta.
    Designed to run in a background thread so /api/rank returns immediately.
    """
    global _results, _pipeline_meta

    start = time.time()

    with _lock:
        _pipeline_meta.update({"status": "running", "error": None})

    try:
        # ── Stage 2 — Preprocessing ──────────────────────────────────────────
        candidates = clean_candidates(candidates_snapshot)
        candidates = normalize_skills(candidates)
        candidates = normalize_titles(candidates)
        candidates = normalize_locations(candidates)
        candidates = normalize_companies(candidates)

        # ── Stage 3 — JD Understanding ───────────────────────────────────────
        jd_parsed       = parse_jd(jd_text)
        required_skills = extract_required_skills(jd_parsed)
        seniority       = detect_seniority(jd_parsed)
        industry        = detect_industry(jd_parsed)
        requirements    = classify_requirements(jd_parsed)

        jd_profile = {
            "raw":             jd_text,
            "parsed":          jd_parsed,
            "required_skills": required_skills,
            "seniority":       seniority,
            "industry":        industry,
            "requirements":    requirements,
        }

        # ── Stage 4 — Semantic Embedding & Retrieval ─────────────────────────
        candidate_embeddings = generate_embeddings(candidates)
        jd_embedding         = generate_embeddings([jd_profile])[0]
        index                = build_faiss_index(candidate_embeddings)

        actual_k    = min(cfg.rerank_k, len(candidates))
        top_indices, _ = retrieve_top_k(index, jd_embedding, k=actual_k)

        pool             = [candidates[i] for i in top_indices]
        pool_embeddings  = [candidate_embeddings[i] for i in top_indices]
        semantic_scores  = compute_semantic_scores(pool_embeddings, jd_embedding)

        # ── Stage 5 — Feature Extraction ─────────────────────────────────────
        features = {
            "skill":            extract_skill_features(pool, jd_profile),
            "experience":       extract_experience_features(pool, jd_profile),
            "education":        extract_education_features(pool),
            "activity":         extract_activity_features(pool),
            "recruiter_signal": extract_recruiter_signals(pool),
            "salary":           extract_salary_features(pool, jd_profile),
            "location":         extract_location_features(pool, jd_profile),
            "graph":            extract_graph_features(pool),
        }

        # ── Stages 6-9 — Ranking Stack ───────────────────────────────────────
        ranked = rank_candidates(
            pool=pool,
            features=features,
            semantic_scores=semantic_scores,
            jd_profile=jd_profile,
            cfg=cfg,
            logger=logger,
        )

        # ── Stage 10 — Validate & Persist ────────────────────────────────────
        validate_submission(ranked)
        save_output(ranked, config.OUTPUT_PATH)

        elapsed = round(time.time() - start, 2)

        with _lock:
            _results.clear()
            _results.extend(ranked)
            _pipeline_meta.update({
                "last_run_at":      datetime.now(timezone.utc).isoformat(),
                "duration_seconds": elapsed,
                "status":           "done",
                "error":            None,
                "total_ranked":     len(ranked),
                "total_input":      len(candidates_snapshot),
            })

        logger.info(f"Pipeline complete — {len(ranked)} candidates ranked in {elapsed}s")

    except Exception as exc:
        elapsed = round(time.time() - start, 2)
        logger.exception(f"Pipeline error: {exc}")
        with _lock:
            _pipeline_meta.update({
                "last_run_at":      datetime.now(timezone.utc).isoformat(),
                "duration_seconds": elapsed,
                "status":           "error",
                "error":            str(exc),
            })


# =============================================================================
# Routes — Health
# =============================================================================

@app.get("/api/health")
def health():
    """
    GET /api/health
    Liveness probe — always returns 200 if the server is up.
    """
    return _ok({
        "server":    "AI Recruiter API",
        "version":   "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "candidates_loaded": len(_candidates),
        "jd_loaded":         bool(_jd_text),
        "pipeline_status":   _pipeline_meta["status"],
    }, "healthy")


# =============================================================================
# Routes — Candidates
# =============================================================================

@app.get("/api/candidates")
def list_candidates():
    """
    GET /api/candidates
    Returns the full candidate list with optional filtering & pagination.

    Query params:
        q          — fuzzy name / skill / title search string
        location   — filter by location substring
        open_to_work — "true"/"false" filter
        min_exp    — minimum total_experience_years
        max_exp    — maximum total_experience_years
        skill      — filter candidates who have this skill (case-insensitive)
        page       — 1-based page number (default 1)
        page_size  — records per page (default 50, max 500)
    """
    with _lock:
        candidates = list(_candidates.values())

    q            = (request.args.get("q", "") or "").lower().strip()
    location     = (request.args.get("location", "") or "").lower()
    open_filter  = request.args.get("open_to_work", "").lower()
    min_exp      = request.args.get("min_exp", type=float)
    max_exp      = request.args.get("max_exp", type=float)
    skill_filter = (request.args.get("skill", "") or "").lower()
    page         = max(1, request.args.get("page", 1, type=int))
    page_size    = min(500, max(1, request.args.get("page_size", 50, type=int)))

    # ── Apply filters ─────────────────────────────────────────────────────────
    filtered = []
    for c in candidates:
        # Full-text search across name, headline, title, skills
        if q:
            haystack = " ".join([
                c.get("name", ""),
                c.get("headline", ""),
                c.get("current_title", ""),
                " ".join(c.get("skills", [])),
            ]).lower()
            if q not in haystack:
                continue

        if location and location not in (c.get("location", "") or "").lower():
            continue

        if open_filter == "true" and not c.get("open_to_work"):
            continue
        if open_filter == "false" and c.get("open_to_work"):
            continue

        exp = float(c.get("total_experience_years", 0) or 0)
        if min_exp is not None and exp < min_exp:
            continue
        if max_exp is not None and exp > max_exp:
            continue

        if skill_filter:
            skills_lower = [s.lower() for s in c.get("skills", [])]
            if not any(skill_filter in s for s in skills_lower):
                continue

        filtered.append(c)

    total = len(filtered)
    start = (page - 1) * page_size
    page_data = filtered[start: start + page_size]

    return _ok({
        "total":      total,
        "page":       page,
        "page_size":  page_size,
        "pages":      max(1, -(-total // page_size)),   # ceiling division
        "candidates": [_candidate_summary(c) for c in page_data],
    })


@app.get("/api/candidates/<candidate_id>")
def get_candidate(candidate_id: str):
    """
    GET /api/candidates/<id>
    Returns the full candidate record for a given id.
    """
    with _lock:
        candidate = _candidates.get(candidate_id)

    if not candidate:
        return _err(f"Candidate '{candidate_id}' not found.", 404)
    return _ok(candidate)


@app.post("/api/candidates")
def add_candidate():
    """
    POST /api/candidates
    Add a single candidate.

    Body (JSON):
        {
            "name": "Priya Sharma",
            "headline": "Senior ML Engineer",
            "current_title": "ML Engineer",
            "location": "Bengaluru, India",
            "skills": ["Python", "TensorFlow", "MLOps"],
            "total_experience_years": 6,
            "open_to_work": true,
            "expected_salary_usd": 120000,
            ... (any fields from _build_candidate)
        }
    """
    payload = request.get_json(silent=True)
    if not payload or not isinstance(payload, dict):
        return _err("Request body must be a JSON object.")

    if not payload.get("name", "").strip():
        return _err("Field 'name' is required and must not be empty.")

    candidate = _build_candidate(payload)
    cid = candidate["id"]

    with _lock:
        if cid in _candidates:
            return _err(f"Candidate id '{cid}' already exists. Use PUT to update.", 409)
        _candidates[cid] = candidate

    _persist_candidates()
    logger.info(f"Added candidate {cid} — {candidate['name']}")
    return _ok({"id": cid, "candidate": _candidate_summary(candidate)},
               "Candidate added successfully.", 201)


@app.put("/api/candidates/<candidate_id>")
def update_candidate(candidate_id: str):
    """
    PUT /api/candidates/<id>
    Full replacement update for a candidate.
    """
    with _lock:
        existing = _candidates.get(candidate_id)

    if not existing:
        return _err(f"Candidate '{candidate_id}' not found.", 404)

    payload = request.get_json(silent=True)
    if not payload or not isinstance(payload, dict):
        return _err("Request body must be a JSON object.")

    # Preserve id and created_at
    payload["id"] = candidate_id
    candidate = _build_candidate(payload)
    candidate["_created_at"] = existing.get("_created_at", candidate["_created_at"])
    candidate["_updated_at"] = datetime.now(timezone.utc).isoformat()

    with _lock:
        _candidates[candidate_id] = candidate

    _persist_candidates()
    return _ok({"id": candidate_id, "candidate": _candidate_summary(candidate)},
               "Candidate updated successfully.")


@app.post("/api/candidates/bulk")
def bulk_add_candidates():
    """
    POST /api/candidates/bulk
    Upload multiple candidates at once.

    Accepts:
        Content-Type: application/json  → JSON array of candidate objects
        Content-Type: text/plain        → JSONL (one JSON object per line)

    Returns counts of added, skipped (duplicate id), and failed records.
    """
    content_type = request.content_type or ""

    records: list[dict] = []

    if "application/json" in content_type:
        payload = request.get_json(silent=True)
        if not isinstance(payload, list):
            return _err("For application/json, body must be a JSON array.")
        records = payload

    elif "text/plain" in content_type or "application/x-ndjson" in content_type:
        raw_text = request.get_data(as_text=True)
        for line_no, line in enumerate(raw_text.splitlines(), 1):
            line = line.strip()
            if not line:
                continue
            try:
                records.append(json.loads(line))
            except json.JSONDecodeError as e:
                logger.warning(f"Bulk upload: skipping malformed line {line_no}: {e}")

    else:
        return _err(
            "Unsupported Content-Type. Use application/json (array) "
            "or text/plain (JSONL)."
        )

    added, skipped, failed = 0, 0, []

    with _lock:
        for i, rec in enumerate(records):
            if not isinstance(rec, dict):
                failed.append({"index": i, "reason": "not a JSON object"})
                continue
            if not rec.get("name", "").strip():
                failed.append({"index": i, "reason": "missing 'name'"})
                continue
            try:
                candidate = _build_candidate(rec)
                cid = candidate["id"]
                if cid in _candidates:
                    skipped += 1
                    continue
                _candidates[cid] = candidate
                added += 1
            except Exception as e:
                failed.append({"index": i, "reason": str(e)})

    _persist_candidates()
    logger.info(f"Bulk upload: +{added} added, {skipped} skipped, {len(failed)} failed")

    return _ok({
        "added":   added,
        "skipped": skipped,
        "failed":  len(failed),
        "failures": failed[:20],     # cap to 20 in response
        "total_candidates": len(_candidates),
    }, f"Bulk upload complete: {added} added.")


@app.delete("/api/candidates/<candidate_id>")
def delete_candidate(candidate_id: str):
    """
    DELETE /api/candidates/<id>
    Remove a candidate from the store.
    """
    with _lock:
        if candidate_id not in _candidates:
            return _err(f"Candidate '{candidate_id}' not found.", 404)
        removed = _candidates.pop(candidate_id)

    _persist_candidates()
    logger.info(f"Deleted candidate {candidate_id} — {removed.get('name')}")
    return _ok({"id": candidate_id}, "Candidate deleted.")


# =============================================================================
# Routes — Job Description
# =============================================================================

@app.get("/api/jd")
def get_jd():
    """
    GET /api/jd
    Returns the current job description text and its parsed summary.
    """
    with _lock:
        jd = _jd_text

    if not jd:
        return _ok({"text": "", "parsed": {}, "word_count": 0}, "No JD loaded.")

    try:
        parsed = parse_jd(jd)
        skills = extract_required_skills(parsed)
        seniority = detect_seniority(parsed)
        industry = detect_industry(parsed)
    except Exception:
        parsed, skills, seniority, industry = {}, [], "unknown", "unknown"

    return _ok({
        "text":       jd,
        "word_count": len(jd.split()),
        "char_count": len(jd),
        "parsed": {
            "required_skills": skills,
            "seniority":       seniority,
            "industry":        industry,
        },
    })


@app.put("/api/jd")
def update_jd():
    """
    PUT /api/jd
    Replace the current job description.

    Body (JSON):  {"text": "We are looking for a Senior ML Engineer..."}
    Body (plain): raw JD text (Content-Type: text/plain)
    """
    global _jd_text
    content_type = request.content_type or ""

    if "application/json" in content_type:
        payload = request.get_json(silent=True) or {}
        jd_text = payload.get("text", "").strip()
    else:
        jd_text = (request.get_data(as_text=True) or "").strip()

    if not jd_text:
        return _err("Job description text must not be empty.")

    with _lock:
        _jd_text = jd_text

    # Persist to disk
    try:
        jd_path = Path(config.JD_PATH)
        jd_path.parent.mkdir(parents=True, exist_ok=True)
        jd_path.write_text(jd_text, encoding="utf-8")
    except Exception as e:
        logger.warning(f"Could not persist JD to disk: {e}")

    logger.info(f"JD updated ({len(jd_text)} chars)")
    return _ok({"word_count": len(jd_text.split()), "char_count": len(jd_text)},
               "Job description updated.")


# =============================================================================
# Routes — Pipeline / Ranking
# =============================================================================

@app.post("/api/rank")
def trigger_ranking():
    """
    POST /api/rank
    Trigger the full ranking pipeline asynchronously.

    Body (JSON, all optional):
        {
            "top_k":        100,
            "rerank_k":     500,
            "skip_rerank":  false,
            "skip_fraud":   false,
            "async":        true       ← if false, blocks until pipeline finishes
        }

    When async=true (default): returns immediately with status 202.
    When async=false:          blocks and returns the ranked results on completion.
    """
    with _lock:
        if _pipeline_meta["status"] == "running":
            return _err("Pipeline is already running. Poll /api/stats for status.", 409)

    with _lock:
        if not _candidates:
            return _err("No candidates in store. Add candidates first.")
        if not _jd_text:
            return _err("No job description set. PUT /api/jd first.")

    body = request.get_json(silent=True) or {}

    cfg = RankConfig(
        top_k        = body.get("top_k",       config.TOP_K),
        rerank_k     = body.get("rerank_k",     config.RERANK_TOP_K),
        skip_rerank  = body.get("skip_rerank",  False),
        skip_fraud   = body.get("skip_fraud",   False),
        debug        = body.get("debug",        False),
    )

    # Snapshot the current state so the background thread is race-condition safe
    with _lock:
        candidates_snapshot = list(_candidates.values())
        jd_snapshot = _jd_text

    run_async = body.get("async", True)

    if run_async:
        thread = Thread(
            target=_run_pipeline,
            args=(candidates_snapshot, jd_snapshot, cfg),
            daemon=True,
        )
        thread.start()
        return _ok({
            "status":    "running",
            "message":   "Pipeline started. Poll GET /api/stats for progress.",
            "input_count": len(candidates_snapshot),
        }, "Pipeline triggered.", 202)

    else:
        # Blocking mode — run synchronously
        _run_pipeline(candidates_snapshot, jd_snapshot, cfg)
        with _lock:
            meta = dict(_pipeline_meta)
            results = list(_results)

        if meta["status"] == "error":
            return _err(f"Pipeline failed: {meta['error']}", 500)

        return _ok({
            "pipeline":  meta,
            "results":   results,
        }, f"Pipeline complete — {len(results)} candidates ranked.")


# =============================================================================
# Routes — Results
# =============================================================================

@app.get("/api/results")
def get_results():
    """
    GET /api/results
    Returns the latest ranking results.

    Query params:
        top_n     — limit results to top N (default: all)
        min_score — filter by minimum final_score
    """
    with _lock:
        results = list(_results)
        meta    = dict(_pipeline_meta)

    if not results:
        return _ok({
            "pipeline": meta,
            "total":    0,
            "results":  [],
        }, "No results yet. Run POST /api/rank first.")

    top_n     = request.args.get("top_n",     type=int)
    min_score = request.args.get("min_score", type=float)

    filtered = results
    if min_score is not None:
        filtered = [r for r in results if r.get("final_score", 0) >= min_score]
    if top_n:
        filtered = filtered[:top_n]

    return _ok({
        "pipeline": meta,
        "total":    len(filtered),
        "results":  filtered,
    })


@app.get("/api/results/<candidate_id>")
def get_result_for_candidate(candidate_id: str):
    """
    GET /api/results/<candidate_id>
    Returns the ranking result for a specific candidate.
    """
    with _lock:
        results = list(_results)

    match = next(
        (r for r in results if r.get("candidate_id") == candidate_id),
        None,
    )
    if not match:
        return _err(
            f"No result found for candidate '{candidate_id}'. "
            "Either they were not ranked or the pipeline hasn't run yet.",
            404,
        )
    return _ok(match)


@app.delete("/api/results")
def clear_results():
    """
    DELETE /api/results
    Clears the in-memory results cache and resets pipeline metadata.
    """
    global _results, _pipeline_meta
    with _lock:
        _results.clear()
        _pipeline_meta = {
            "last_run_at":      None,
            "duration_seconds": None,
            "status":           "idle",
            "error":            None,
            "total_ranked":     0,
            "total_input":      0,
        }
    logger.info("Results cache cleared.")
    return _ok(None, "Results cleared.")


# =============================================================================
# Routes — Stats
# =============================================================================

@app.get("/api/stats")
def get_stats():
    """
    GET /api/stats
    Returns pipeline run metadata and a summary of the candidate pool.
    """
    with _lock:
        candidates = list(_candidates.values())
        meta       = dict(_pipeline_meta)
        n_results  = len(_results)

    # Compute candidate-pool statistics
    total = len(candidates)
    open_to_work = sum(1 for c in candidates if c.get("open_to_work"))
    locations: dict[str, int] = {}
    skills_freq: dict[str, int] = {}

    for c in candidates:
        loc = (c.get("location") or "Unknown").split(",")[0].strip()
        locations[loc] = locations.get(loc, 0) + 1
        for sk in c.get("skills", []):
            skills_freq[sk] = skills_freq.get(sk, 0) + 1

    top_locations = sorted(locations.items(), key=lambda x: x[1], reverse=True)[:10]
    top_skills    = sorted(skills_freq.items(), key=lambda x: x[1], reverse=True)[:15]

    exp_values = [
        float(c.get("total_experience_years", 0) or 0)
        for c in candidates
    ]
    avg_exp = round(sum(exp_values) / max(len(exp_values), 1), 1)
    max_exp = max(exp_values) if exp_values else 0

    return _ok({
        "pipeline":   meta,
        "candidates": {
            "total":             total,
            "open_to_work":      open_to_work,
            "open_to_work_pct":  round(100 * open_to_work / max(total, 1), 1),
            "avg_experience_yrs": avg_exp,
            "max_experience_yrs": max_exp,
            "top_locations":     [{"location": l, "count": c} for l, c in top_locations],
            "top_skills":        [{"skill": s, "count": c} for s, c in top_skills],
        },
        "results": {
            "total_ranked": n_results,
        },
        "jd": {
            "loaded":     bool(_jd_text),
            "word_count": len(_jd_text.split()) if _jd_text else 0,
        },
    })


# =============================================================================
# Persistence helpers
# =============================================================================

def _persist_candidates() -> None:
    """Write current in-memory candidates back to the JSONL file on disk."""
    try:
        candidates_path = Path(config.CANDIDATES_PATH)
        candidates_path.parent.mkdir(parents=True, exist_ok=True)
        with _lock:
            snapshot = list(_candidates.values())
        with open(candidates_path, "w", encoding="utf-8") as f:
            for c in snapshot:
                f.write(json.dumps(c, ensure_ascii=False) + "\n")
    except Exception as e:
        logger.warning(f"Could not persist candidates to disk: {e}")


# =============================================================================
# Error handlers
# =============================================================================

@app.errorhandler(404)
def not_found(e):
    return _err(f"Endpoint not found: {request.path}", 404)


@app.errorhandler(405)
def method_not_allowed(e):
    return _err(f"Method {request.method} not allowed on {request.path}", 405)


@app.errorhandler(500)
def internal_error(e):
    logger.exception(f"Unhandled server error: {e}")
    return _err("Internal server error. Check logs for details.", 500)


# =============================================================================
# CLI entrypoint
# =============================================================================

def _parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="AI Recruiter — Flask REST API")
    p.add_argument("--host",  default="0.0.0.0",  help="Bind host (default: 0.0.0.0)")
    p.add_argument("--port",  type=int, default=5000, help="Port (default: 5000)")
    p.add_argument("--debug", action="store_true", default=False,
                   help="Enable Flask debug mode (auto-reload, verbose errors)")
    p.add_argument("--no-hydrate", action="store_true", default=False,
                   help="Skip loading candidates/JD/results from disk on startup")
    return p.parse_args()


if __name__ == "__main__":
    args = _parse_args()

    if not args.no_hydrate:
        logger.info("Hydrating state from disk …")
        _hydrate_from_disk()

    logger.info(f"Starting AI Recruiter API on http://{args.host}:{args.port}")
    logger.info("Endpoints: GET /api/health  |  GET /api/candidates  |  POST /api/rank")

    app.run(
        host=args.host,
        port=args.port,
        debug=args.debug,
        use_reloader=args.debug,
    )