"""
src/jd_understanding/industry_detector.py
=========================================
Identifies the core target domain classification from job text keywords.
"""

from typing import Dict, Any

INDUSTRY_KEYWORDS = {
    "ai/ml": ["ai", "ml", "machine learning", "llm", "nlp", "deep learning"],
    "saas": ["saas", "software as a service", "b2b", "enterprise", "cloud"],
    "fintech": ["fintech", "finance", "banking", "payment", "trading"]
}

def detect_industry(jd_parsed: Dict[str, Any]) -> str:
    """Heuristically extracts industry domains from targeted textual segments."""
    text_content = (jd_parsed.get("skills_block", "") + " " + jd_parsed.get("title", "")).lower()
    
    for industry, keywords in INDUSTRY_KEYWORDS.items():
        if any(kw in text_content for kw in keywords):
            return industry
            
    return "general_software"