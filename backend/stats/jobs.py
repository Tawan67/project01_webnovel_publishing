"""Background jobs of the stats app (see api/jobs.py for the rules)."""

from datetime import timedelta

from api.jobs import job

from .recommendations import recompute


@job(every=timedelta(hours=1))
def recompute_recommendations():
    """Rebuild the Home "Recommended" snapshot (req_008)."""
    return recompute()
