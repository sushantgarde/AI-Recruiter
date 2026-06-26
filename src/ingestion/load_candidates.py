"""
src/ingestion/load_candidates.py
================================
Handles memory-efficient ingestion of the candidate dataset.
Uses streaming line-by-line reading to mitigate memory bottlenecks for 100k+ records.
"""

import json
from pathlib import Path
from typing import Generator, List, Dict, Any
from src.utils.logger import get_logger

logger = get_logger("ingestion")

def stream_candidates(file_path: str | Path) -> Generator[Dict[str, Any], None, None]:
    """
    Streams candidates line-by-line from a JSONL file.
    Crucial for handling large scale profiles (up to cand_0100000) without 
    blowing up the system's RAM footprint.

    Parameters
    ----------
    file_path : str or Path
        Path to the raw candidates.jsonl file.

    Yields
    ------
    Dict[str, Any]
        A single parsed candidate profile dictionary.
    """
    path = Path(file_path)
    if not path.exists():
        logger.error(f"Candidates file not found at path: {path.resolve()}")
        raise FileNotFoundError(f"Missing candidate dataset: {path}")

    logger.debug(f"Beginning streaming ingestion from {path.name}")
    
    with open(path, "r", encoding="utf-8") as f:
        for line_num, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue  # Skip empty buffer spaces safely
            try:
                yield json.loads(line)
            except json.JSONDecodeError as exc:
                logger.warning(f"Malformed JSON token skipped at line {line_num}: {exc}")
                continue


def load_candidates(file_path: str | Path) -> List[Dict[str, Any]]:
    """
    Loads all candidate dictionary records into a standard execution pool list.
    Wraps stream_candidates to seamlessly integrate into main.py orchestration stages.

    Parameters
    ----------
    file_path : str or Path
        Path to the raw candidates.jsonl file.

    Returns
    -------
    List[Dict[str, Any]]
        A list containing all successfully parsed candidate profiles.
    """
    logger.info(f"Ingesting entire candidate pool into operational memory stack...")
    
    try:
        # Collect generated streaming objects safely into an array block
        pool = list(stream_candidates(file_path))
        logger.info(f"Ingestion successful. Instantiated memory pool with {len(pool)} profiles.")
        return pool
    except Exception as exc:
        logger.critical(f"Fatal error occurred during pipeline candidate ingestion: {exc}")
        raise exc