# 🤖 AI Recruiter — Intelligent Candidate Discovery Pipeline

> **India Runs Hackathon | Data & AI Challenge**
> Team: **Team Vortex** | Leader: **Sushant Dattatray Garde**

---

## 📌 Problem Statement

**Intelligent Candidate Discovery** — Develop a robust proof of concept that doesn't just filter but intelligently ranks candidates. The system acts as the ultimate AI recruiter capable of deep job understanding, contextual relevance, and signal integration to deliver a lightning-fast, highly accurate, expertly ranked shortlist.

---

## 🚀 Solution Overview

A **10-stage end-to-end AI pipeline** that ingests raw candidate profiles, semantically understands the job description, extracts 8 feature dimensions per candidate, scores and ranks them using a weighted composite model with ELO reranking, applies fraud detection, and generates human-readable reasoning per result.

---

## 🏗️ Architecture

```
candidates.jsonl + job_description.txt
        │
        ▼
┌─────────────────────────────────────────────────────────┐
│  Stage 1  │  Ingestion          │ JSONL streaming + schema validation     │
│  Stage 2  │  Preprocessing      │ Text cleaning, skill/title/location norm│
│  Stage 3  │  JD Understanding   │ Parse JD, extract skills, seniority     │
│  Stage 4  │  Semantic Retrieval │ Embeddings + FAISS top-5000 retrieval   │
│  Stage 5  │  Feature Extraction │ 8 feature dimensions per candidate      │
│  Stage 6  │  Composite Scoring  │ Weighted sum, min-max normalisation     │
│  Stage 7  │  Fraud Detection    │ 4 rule families + score penalties       │
│  Stage 8  │  ELO Reranking      │ Pairwise tournament on top-500          │
│  Stage 9  │  Final Selection    │ Top-100 selection                       │
│  Stage 10 │  Output & Reasoning │ JSON + XLSX + human-readable reasoning  │
└─────────────────────────────────────────────────────────┘
        │
        ▼
data/output/submission.json + ranked_candidates.xlsx
```

---

## 📊 Scoring Dimensions

| Dimension | Weight | Description |
|---|---|---|
| Semantic | 25% | Cosine similarity via sentence-transformer embeddings |
| Skill | 20% | JD skill coverage ratio + endorsements |
| Career | 15% | Total years experience + job stability index |
| Recruitability | 15% | Open-to-work flag + response rate + notice period |
| Market | 10% | Profile views, search appearances, recruiter saves |
| Engagement | 5% | Platform activity, GitHub score, recency |
| Salary | 5% | Budget compliance |
| Location | 5% | Geographic match or relocation willingness |

---

## 🔍 Fraud Detection

Four rule families run in Stage 7:
- **Honeypot Detector** — identifies fake/bot profiles
- **Timeline Validator** — catches overlapping or impossible date ranges
- **Skill Consistency Checker** — flags claimed vs. demonstrated skill mismatches
- **Experience Integrity Checker** — detects inflated tenure

Flagged candidates receive score penalties, not outright removal — preserving transparency.

---

## ⚡ Performance

| Dataset Size | Runtime |
|---|---|
| 100 candidates | < 10 seconds |
| 5,000 candidates | 30–90 seconds |
| 100,000 candidates | 5–15 minutes |

- ✅ No GPU required (CPU-only)
- ✅ Min RAM: 8GB
- ✅ Fully deterministic (seed=42)

---

## 🛠️ Tech Stack

| Technology | Purpose |
|---|---|
| `sentence-transformers` (all-MiniLM-L6-v2) | Semantic embeddings |
| `faiss-cpu` | Sub-second ANN retrieval at 100K+ scale |
| `PyTorch` + `HuggingFace Transformers` | Embedding model backend |
| `pandas` + `openpyxl` | Data processing and XLSX output |
| `NetworkX` | Graph-based candidate features |
| `Flask` | REST API and web UI |
| `loguru` | Structured pipeline logging |
| `PyYAML` | Config management |
| `pytest` | Full test suite (5 modules) |

---

## 📁 Project Structure

```
ai-recruiter/
├── main.py                  # Full 10-stage pipeline entry point
├── rank.py                  # Standalone ranking engine
├── app.py                   # Flask REST API + web UI
├── config.py                # Global config and paths
├── requirements.txt
├── Makefile
├── data/
│   ├── raw/                 # Input: candidates.jsonl + job_description.txt
│   ├── processed/           # Preprocessed candidate data
│   ├── embeddings/          # Serialized embedding vectors
│   └── output/              # submission.json + ranked_candidates.xlsx
├── src/
│   ├── ingestion/           # JSONL loading + schema validation
│   ├── preprocessing/       # Text cleaning + normalisers
│   ├── jd_understanding/    # JD parser, skill extractor, seniority/industry
│   ├── embeddings/          # Embedding generator, FAISS index, semantic matcher
│   ├── features/            # 8 feature extractors
│   ├── scoring/             # 8 scoring dimensions + composite ranker
│   ├── fraud_detection/     # 4 fraud rule families
│   ├── reranking/           # Pairwise ELO reranker
│   ├── reasoning/           # Evidence extractor + reasoning builder
│   └── validators/          # Submission + candidate validators
├── notebooks/
│   ├── candidate_analysis.ipynb
│   ├── feature_engineering.ipynb
│   └── ranking_experiments.ipynb
├── scripts/
│   ├── generate_submission.py
│   ├── generate_embeddings.py
│   ├── preprocess_data.py
│   └── build_index.py
├── configs/
│   ├── scoring_weights.yaml
│   ├── ranking_config.yaml
│   ├── skill_mappings.yaml
│   └── fraud_rules.yaml
├── tests/                   # pytest test suite
└── frontend/                # Web UI (index.html)
```

---

## 🚀 How to Run

### 1. Place Input Data
```
data/raw/candidates.jsonl
data/raw/job_description.txt
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Create Directories
```bash
make dirs
```

### 4. Run the Pipeline
```bash
# Full 10-stage pipeline
python main.py

# Fast mode (skip ELO reranking)
python main.py --no-rerank

# Debug mode
python main.py --debug

# Generate competition submission
python scripts/generate_submission.py
```

### 5. Generate XLSX Output
```bash
python generate_xlsx.py
```

Output: `data/output/ranked_candidates.xlsx`

### 6. Launch Web UI
```bash
python app.py
# Open http://localhost:5000
```

---

## 🧪 Testing

```bash
make test           # Full test suite
make test-scoring   # Scoring tests only
make test-fraud     # Fraud detection tests only
make test-ranking   # Ranking tests only
```

---

## 📤 Output Schema

Each ranked candidate in `submission.json` contains:

```json
{
  "rank": 1,
  "candidate_id": "cand_0000004",
  "name": "Sneha Kulkarni",
  "final_score": 0.923456,
  "score_breakdown": {
    "semantic": 0.95,
    "skill": 0.88,
    "career": 0.91,
    "recruitability": 0.97,
    "fraud_flags": {
      "honeypot": false,
      "timeline": false,
      "skill": false,
      "experience": false
    }
  },
  "reasoning": "Highly qualified match showing strong skill alignment..."
}
```

---

## 👥 Team

**Team Vortex**
- **Sushant Dattatray Garde** — Lead Engineer & Pipeline Architecture
- **Vedaant Vinod Sankpal**   — Backend Developer

---

## 📄 License

Built for the Redrob × Hack2Skill India Runs Hackathon 2026.
