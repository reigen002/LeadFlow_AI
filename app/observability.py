"""Operational logs contain internal identifiers and outcomes only."""

import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger("leadflow.events")
if not logger.handlers:
    logger.addHandler(logging.StreamHandler())
logger.setLevel(logging.INFO)
logger.propagate = False


def emit(event, **fields):
    allowed = {
        "lead_id",
        "event_id",
        "correlation_id",
        "duplicate",
        "job_id",
        "attempt",
        "failure",
    }
    record = {key: value for key, value in fields.items() if key in allowed}
    logger.info(
        json.dumps(
            {"time": datetime.now(timezone.utc).isoformat(), "event": event, **record}
        )
    )
