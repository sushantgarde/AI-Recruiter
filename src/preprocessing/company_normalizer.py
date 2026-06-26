"""
src/preprocessing/company_normalizer.py
======================================
Cleans and standardizes raw corporate legal entity text names.
"""

from typing import List, Dict, Any

def normalize_companies(candidates: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Strips trailing legal extensions like LLC and Inc. to clean entity strings."""
    for cand in candidates:
        for exp in cand.get("experience", []):
            if "company" in exp:
                comp = exp["company"].strip().lower()
                for suffix in [" inc.", " inc", " llc", " ltd.", " ltd", " corp.", " corp"]:
                    if comp.endswith(suffix):
                        comp = comp.replace(suffix, "")
                exp["company"] = comp.strip()
    return candidates