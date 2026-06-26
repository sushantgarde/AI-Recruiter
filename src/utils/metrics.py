"""
src/utils/metrics.py
===================
Tracks computational run times across individual pipeline blocks.
"""

import time
from contextlib import contextmanager

class PipelineTimer:
    """Measures pipeline runtime execution ticks."""
    def __init__(self):
        self.metrics = {}

    @contextmanager
    def track(self, phase_name: str):
        start = time.time()
        try:
            yield
        finally:
            self.metrics[phase_name] = time.time() - start

    def log_summary(self, logger):
        logger.info("⏱️ Pipeline Execution Profiling Summary Logs:")
        for phase, delta in self.metrics.items():
            logger.info(f"  -> Phase [{phase}]: Completed in {delta:.4f} seconds")