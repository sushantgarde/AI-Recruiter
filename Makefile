# ==============================================================================
# Makefile — AI Recruiter Pipeline
# ==============================================================================

SHELL        := /bin/bash
PYTHON       := python3
PIP          := pip3

DATA_DIR     := data
OUTPUT_DIR   := $(DATA_DIR)/output
CANDIDATES   := $(DATA_DIR)/raw/candidates.jsonl
JD_FILE      := $(DATA_DIR)/raw/job_description.txt
SUBMISSION   := $(OUTPUT_DIR)/submission.json
SRC_DIR      := src
TEST_DIR     := tests
NOTEBOOK_DIR := notebooks

.DEFAULT_GOAL := help

# ==============================================================================
# HELP
# ==============================================================================

.PHONY: help
help:
	@echo ""
	@echo "  AI Recruiter — Multi-Stage Candidate Ranking Pipeline"
	@echo "  ======================================================"
	@echo ""
	@echo "  SETUP"
	@echo "    make install          Install all Python dependencies"
	@echo "    make install-dev      Install deps + black, flake8, pytest-cov"
	@echo "    make setup            Full setup: install + create directories"
	@echo "    make dirs             Create all required project directories"
	@echo ""
	@echo "  PIPELINE"
	@echo "    make run              Run full 10-stage pipeline (main.py)"
	@echo "    make run-debug        Run pipeline with verbose DEBUG logging"
	@echo "    make run-fast         Run pipeline skipping ELO reranking"
	@echo "    make run-no-fraud     Run pipeline skipping fraud detection"
	@echo "    make submit           Generate competition submission (fast mode)"
	@echo "    make rank             Run standalone rank.py engine"
	@echo ""
	@echo "  QUALITY"
	@echo "    make test             Run full pytest test suite"
	@echo "    make test-cov         Run tests with HTML coverage report"
	@echo "    make test-scoring     Run scoring tests only"
	@echo "    make test-fraud       Run fraud detection tests only"
	@echo "    make test-ranking     Run ranking tests only"
	@echo "    make lint             Run flake8 linter on src/"
	@echo "    make format           Auto-format with black + isort"
	@echo "    make validate         Validate submission.json schema"
	@echo "    make check-weights    Assert scoring weights sum to 1.0"
	@echo "    make check-data       Verify input data files exist"
	@echo ""
	@echo "  TOOLS"
	@echo "    make frontend         Launch web UI on http://localhost:5000"
	@echo "    make notebook         Launch Jupyter notebooks"
	@echo "    make notebook-lab     Launch JupyterLab"
	@echo ""
	@echo "  INFO"
	@echo "    make show-config      Print active scoring weights"
	@echo "    make count-candidates Count candidates in JSONL file"
	@echo "    make preview          Preview top 5 submission results"
	@echo ""
	@echo "  MAINTENANCE"
	@echo "    make clean            Remove outputs, logs, cache"
	@echo "    make clean-all        Deep clean including artifacts"
	@echo "    make reset            Full reset + recreate directories"
	@echo "    make ci               Full CI: install→check→test→submit→validate"
	@echo ""

# ==============================================================================
# SETUP
# ==============================================================================

.PHONY: install
install:
	@echo ">> Installing dependencies..."
	$(PIP) install --upgrade pip
	$(PIP) install -r requirements.txt
	@echo "OK: Dependencies installed"

.PHONY: install-dev
install-dev: install
	@echo ">> Installing dev tools..."
	$(PIP) install black flake8 isort mypy pytest-cov
	@echo "OK: Dev tools installed"

.PHONY: setup
setup: install dirs
	@echo "OK: Project setup complete"

.PHONY: dirs
dirs:
	@echo ">> Creating project directories..."
	@mkdir -p $(DATA_DIR)/raw \
	           $(DATA_DIR)/processed \
	           $(DATA_DIR)/embeddings \
	           $(OUTPUT_DIR) \
	           logs \
	           cache \
	           artifacts \
	           models/embedding_model \
	           models/ranker \
	           models/pairwise_ranker \
	           notebooks \
	           scripts \
	           configs \
	           frontend
	@echo "OK: Directories ready"

# ==============================================================================
# PIPELINE EXECUTION
# ==============================================================================

.PHONY: check-data
check-data:
	@test -f "$(CANDIDATES)" || (echo "ERROR: Missing $(CANDIDATES)" && exit 1)
	@test -f "$(JD_FILE)"    || (echo "ERROR: Missing $(JD_FILE)"    && exit 1)
	@echo "OK: Input data files verified"

.PHONY: run
run: check-data dirs
	@echo ""
	@echo ">> Launching full 10-stage AI Recruiter pipeline..."
	@echo "   Candidates : $(CANDIDATES)"
	@echo "   JD file    : $(JD_FILE)"
	@echo "   Output     : $(SUBMISSION)"
	@echo ""
	$(PYTHON) main.py \
		--candidates $(CANDIDATES) \
		--jd $(JD_FILE) \
		--output $(SUBMISSION)
	@echo "OK: Pipeline complete -> $(SUBMISSION)"

.PHONY: run-debug
run-debug: check-data dirs
	@echo ">> Launching pipeline in DEBUG mode..."
	$(PYTHON) main.py \
		--candidates $(CANDIDATES) \
		--jd $(JD_FILE) \
		--output $(SUBMISSION) \
		--debug
	@echo "OK: Debug run complete"

.PHONY: run-fast
run-fast: check-data dirs
	@echo ">> Launching pipeline (no rerank)..."
	$(PYTHON) main.py \
		--candidates $(CANDIDATES) \
		--jd $(JD_FILE) \
		--output $(SUBMISSION) \
		--no-rerank
	@echo "OK: Fast run complete"

.PHONY: run-no-fraud
run-no-fraud: check-data dirs
	@echo ">> Launching pipeline (no fraud detection)..."
	$(PYTHON) main.py \
		--candidates $(CANDIDATES) \
		--jd $(JD_FILE) \
		--output $(SUBMISSION) \
		--no-fraud
	@echo "OK: Run complete"

.PHONY: submit
submit: check-data dirs
	@echo ""
	@echo ">> Generating competition submission..."
	$(PYTHON) generate_submission.py
	@echo "OK: Submission -> $(SUBMISSION)"

.PHONY: rank
rank:
	@echo ">> Running standalone ranker..."
	$(PYTHON) rank.py \
		--pool $(CANDIDATES) \
		--jd $(JD_FILE) \
		--output $(SUBMISSION) \
		--no-rerank \
		--debug
	@echo "OK: Ranking complete"

# ==============================================================================
# VALIDATION
# ==============================================================================

.PHONY: validate
validate:
	@echo ">> Validating submission.json..."
	@test -f "$(SUBMISSION)" || (echo "ERROR: No submission at $(SUBMISSION). Run 'make submit' first." && exit 1)
	$(PYTHON) -c "\
import json, sys; \
results = json.load(open('$(SUBMISSION)')); \
required = {'rank','candidate_id','final_score','reasoning'}; \
errors = [f'Record {i}: missing {required - set(r.keys())}' for i,r in enumerate(results) if required - set(r.keys())]; \
[print(e) for e in errors]; \
sys.exit(1) if errors else print(f'OK: Validation passed — {len(results)} records') \
"

.PHONY: check-weights
check-weights:
	@echo ">> Validating scoring weights..."
	$(PYTHON) -c "\
import yaml; \
cfg = yaml.safe_load(open('configs/scoring_weights.yaml')); \
w = cfg['composite']; \
total = round(sum(w.values()), 6); \
[print(f'  {k}: {v}') for k,v in w.items()]; \
print(f'  Total: {total}'); \
assert abs(total - 1.0) < 1e-4, f'Weights sum to {total}!'; \
print('OK: Weight sum assertion passed') \
"

# ==============================================================================
# TESTING
# ==============================================================================

.PHONY: test
test:
	@echo ">> Running test suite..."
	$(PYTHON) -m pytest $(TEST_DIR)/ -v --tb=short
	@echo "OK: Tests complete"

.PHONY: test-cov
test-cov:
	@echo ">> Running tests with coverage..."
	$(PYTHON) -m pytest $(TEST_DIR)/ -v --tb=short \
		--cov=$(SRC_DIR) \
		--cov-report=term-missing \
		--cov-report=html:artifacts/coverage_html
	@echo "OK: Coverage report -> artifacts/coverage_html/index.html"

.PHONY: test-fast
test-fast:
	$(PYTHON) -m pytest $(TEST_DIR)/ -v --tb=short -m "not slow"

.PHONY: test-scoring
test-scoring:
	$(PYTHON) -m pytest $(TEST_DIR)/test_scoring.py -v --tb=short

.PHONY: test-fraud
test-fraud:
	$(PYTHON) -m pytest $(TEST_DIR)/test_honeypot_detection.py -v --tb=short

.PHONY: test-ranking
test-ranking:
	$(PYTHON) -m pytest $(TEST_DIR)/test_ranking.py -v --tb=short

# ==============================================================================
# CODE QUALITY
# ==============================================================================

.PHONY: lint
lint:
	@echo ">> Running linter..."
	$(PYTHON) -m flake8 $(SRC_DIR)/ \
		--max-line-length=110 \
		--ignore=E501,W503,E203 \
		--exclude=__pycache__,.git
	@echo "OK: Lint passed"

.PHONY: format
format:
	@echo ">> Formatting code..."
	$(PYTHON) -m black $(SRC_DIR)/ --line-length 110
	$(PYTHON) -m isort $(SRC_DIR)/ --profile black
	@echo "OK: Formatting complete"

.PHONY: format-check
format-check:
	$(PYTHON) -m black $(SRC_DIR)/ --check --line-length 110
	$(PYTHON) -m isort $(SRC_DIR)/ --check-only --profile black

# ==============================================================================
# TOOLS
# ==============================================================================

.PHONY: frontend
frontend:
	@echo ">> Starting AI Recruiter web UI..."
	@echo "   Open http://localhost:5000 in your browser"
	@echo "   Press Ctrl+C to stop"
	@echo ""
	$(PYTHON) app.py

.PHONY: serve
serve: frontend

.PHONY: notebook
notebook:
	@echo ">> Launching Jupyter..."
	$(PYTHON) -m jupyter notebook $(NOTEBOOK_DIR)/

.PHONY: notebook-lab
notebook-lab:
	$(PYTHON) -m jupyter lab $(NOTEBOOK_DIR)/

# ==============================================================================
# INFO UTILITIES
# ==============================================================================

.PHONY: count-candidates
count-candidates:
	@echo ">> Candidate count:"
	@wc -l < $(CANDIDATES) | xargs echo "   Total records:"

.PHONY: preview
preview:
	@echo ">> Top 5 ranked candidates:"
	@test -f "$(SUBMISSION)" || (echo "ERROR: Run 'make submit' first." && exit 1)
	$(PYTHON) -c "\
import json; \
results = json.load(open('$(SUBMISSION)')); \
[print(f'  \#{r[\"rank\"]:<3} {r.get(\"name\",\"N/A\"):<30} score={r[\"final_score\"]:.4f}') for r in results[:5]] \
"

.PHONY: show-config
show-config:
	@echo ">> Active scoring weights:"
	$(PYTHON) -c "\
import yaml; \
cfg = yaml.safe_load(open('configs/scoring_weights.yaml')); \
[print(f'  {k:<15} {v:.2f}  ' + chr(9608)*int(v*40)) for k,v in cfg['composite'].items()] \
"

# ==============================================================================
# CLEAN
# ==============================================================================

.PHONY: clean
clean:
	@echo ">> Cleaning generated files..."
	@rm -f $(SUBMISSION)
	@rm -f logs/*.log
	@rm -rf cache/*
	@rm -rf $(DATA_DIR)/processed/*
	@rm -rf $(DATA_DIR)/embeddings/*
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null; true
	@find . -name "*.pyc" -delete 2>/dev/null; true
	@echo "OK: Clean complete"

.PHONY: clean-all
clean-all: clean
	@echo ">> Deep cleaning artifacts..."
	@rm -rf artifacts/*
	@rm -rf models/embedding_model/*
	@rm -f cache/faiss_index.bin
	@echo "OK: Deep clean complete"

.PHONY: reset
reset: clean-all dirs
	@echo "OK: Project reset complete"

# ==============================================================================
# CI
# ==============================================================================

.PHONY: ci
ci: install check-data check-weights test submit validate
	@echo ""
	@echo "  CI PASSED — all checks complete"
	@echo ""

.PHONY: all
all: setup test submit validate
	@echo "OK: All done"

MAKEFILE_EOF
echo "Makefile written successfully"
