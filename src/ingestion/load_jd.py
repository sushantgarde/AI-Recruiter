"""
src/ingestion/load_jd.py
========================
Handles loading and basic validation of the raw target Job Description (JD).
Includes encoding fallbacks to handle non-UTF-8 text formats safely.
"""

from pathlib import Path
from src.utils.logger import get_logger

logger = get_logger("ingestion")

def load_jd(file_path: str | Path) -> str:
    """
    Loads raw text content from the specified Job Description file,
    attempting multiple character encodings to prevent decoding crashes.
    """
    path = Path(file_path)
    if not path.exists():
        logger.error(f"Job Description file not found at path: {path.resolve()}")
        raise FileNotFoundError(f"Missing required Job Description file: {path}")

    logger.info(f"Reading raw Job Description from: {path.name}")
    
    encodings_to_try = ["utf-8", "utf-8-sig", "windows-1252", "latin-1"]
    jd_text = None

    for encoding in encodings_to_try:
        try:
            with open(path, "r", encoding=encoding) as f:
                jd_text = f.read().strip()
            logger.info(f"Successfully decoded JD using '{encoding}' encoding profile.")
            break
        except UnicodeDecodeError:
            logger.debug(f"Failed to decode using '{encoding}', trying next option...")
            continue

    if jd_text is None:
        logger.critical(f"Unable to decode Job Description with any standard encoding profile.")
        raise UnicodeDecodeError("All attempts to decode JD file have failed.")
        
    if not jd_text:
        logger.critical(f"The Job Description file at {path.name} is completely empty.")
        raise ValueError(f"Job Description file is empty: {path}")

    logger.info(f"Successfully loaded JD ({len(jd_text)} characters). Ready for parser matrix.")
    return jd_text