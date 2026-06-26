import pytest
from src.features.education_features import extract_education_features

def test_extract_education_features():
    mock_pool = [{"id": "cand_1", "education": [{"institution": "IIT Bombay", "field": "Computer Science"}]}]
    features = extract_education_features(mock_pool)
    assert len(features) == 1
    assert features[0]["is_tier_1_pedigree"] == 1.0
    assert features[0]["has_technical_stem_degree"] == 1.0