"""
src/utils/file_manager.py
=========================
Handles file system I/O and creates necessary pipeline output directories.
"""

import json
import os
from pathlib import Path
from typing import List, Any

def ensure_dirs(paths: List[str | Path]) -> None:
    """Creates operational system directory folders if they don't exist."""
    for path in paths:
        os.makedirs(path, exist_ok=True)

def save_output(data: Any, file_path: str | Path) -> None:
    """Saves structured data safely as formatted JSON output."""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)