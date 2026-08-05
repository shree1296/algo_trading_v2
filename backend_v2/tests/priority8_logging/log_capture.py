from contextlib import contextmanager
from typing import List

from backend_v2.core.pipeline_logger import PipelineLogger


@contextmanager
def capture_pipeline_logs():
    """Context manager that clears and yields the PipelineLogger.records list."""
    PipelineLogger.clear()
    try:
        yield PipelineLogger.records
    finally:
        # leave records intact for post-inspection
        pass


def get_captured() -> List[dict]:
    return list(PipelineLogger.records)
