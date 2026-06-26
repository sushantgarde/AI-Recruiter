import pytest
from src.scoring.semantic_score import compute_semantic_score

def test_compute_semantic_score_clamping():
    raw_similarities = [0.85, -0.12, 0.45]
    scores = compute_semantic_score(raw_similarities)
    assert scores[1] == 0.0  # Asserts negative similarity elements are safely clamped