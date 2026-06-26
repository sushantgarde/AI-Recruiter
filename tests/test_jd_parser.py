import pytest
from src.jd_understanding.jd_parser import parse_jd

def test_parse_jd_text_segmentation():
    raw_jd = "Role: AI Engineer. Requirements: Python, FastAPI."
    parsed = parse_jd(raw_jd)
    assert parsed["title"] == "AI Engineer"