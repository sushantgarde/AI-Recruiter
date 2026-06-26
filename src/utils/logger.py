"""
src/utils/logger.py
===================
Wrapper around standard logging to maintain visibility across tracking modules.
"""

import sys
import logging

def get_logger(name: str, debug: bool = False) -> logging.Logger:
    """Configures structured console logging patterns for the engineering stack."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler(sys.stdout)
        formatter = logging.Formatter('[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s', '%H:%M:%S')
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        
    logger.setLevel(logging.DEBUG if debug else logging.INFO)
    return logger