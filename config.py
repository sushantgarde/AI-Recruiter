"""
config.py
=============================================================================
Global configuration parameters and directory paths for the AI Recruiter engine.
"""

from pathlib import Path

# ── Base System Directory Resolution ────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
EMBEDDINGS_DIR = DATA_DIR / "embeddings"
OUTPUT_DIR = DATA_DIR / "output"

CACHE_DIR = BASE_DIR / "cache"
LOGS_DIR = BASE_DIR / "logs"
ARTIFACTS_DIR = BASE_DIR / "artifacts"

# ── Global Execution File Paths ─────────────────────────────────────────────
CANDIDATES_PATH = str(RAW_DIR / "candidates.jsonl")
JD_PATH = str(RAW_DIR / "job_description.txt")
OUTPUT_PATH = str(OUTPUT_DIR / "submission.json")

# ── Pipeline Tuning Hyperparameters ─────────────────────────────────────────
TOP_K = 100            # Total ranked profiles returned in final output.json
RETRIEVAL_TOP_K = 5000 # Size of candidate pool retrieved via FAISS vector search
RERANK_TOP_K = 500     # Pool size sent into the pairwise ELO comparison tournament