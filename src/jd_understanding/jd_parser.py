"""
src/jd_understanding/jd_parser.py
=================================
Parses raw JD text into standardized, structured requirements sections.
"""

import re
from typing import Dict, Any
from src.utils.logger import get_logger

logger = get_logger("jd_understanding")

def parse_jd(jd_raw: str) -> Dict[str, Any]:
    """
    Parses raw JD text to detect core semantic groups.
    """
    logger.debug("Parsing raw job description text structure...")
    
    # Clean text
    cleaned_jd = re.sub(r'\s+', ' ', jd_raw)
    
    # Normalized section blocks extraction
    parsed_dict = {
        "title": "Unknown Position",
        "experience_raw": "",
        "skills_raw": cleaned_jd,
        "raw_text": jd_raw
    }
    
    # Simple regex parsing for prominent headers
    title_match = re.search(r'(?:Position|Title|Role):\s*([^\n\.]+)', jd_raw, re.IGNORECASE)
    if title_match:
        parsed_dict["title"] = title_match.group(1).strip()
        
    exp_match = re.search(r'(\d+\s*-\s*\d+|\d+\s*\+\s*)\s*(?:years|yrs)', cleaned_jd, re.IGNORECASE)
    if exp_match:
        parsed_dict["experience_raw"] = exp_match.group(1).strip()
        
    return parsed_dict