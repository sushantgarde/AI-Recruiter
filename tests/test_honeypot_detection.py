import pytest
from src.fraud_detection.honeypot_detector import detect_honeypots

def test_detect_honeypots_flagging():
    # Candidate lists 120 months of skill experience on a 24-month career timeline
    mock_pool = [{
        "id": "cand_fraud",
        "experience": [{"duration": 24}],
        "skills": [{"name": "Python", "duration": 120}]
    }]
    flags = detect_honeypots(mock_pool)
    assert flags[0] is True