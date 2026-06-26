import time

def calculate_time_delta(start_ticks: float) -> float:
    """Calculates elapsed time milestones."""
    return time.time() - start_ticks