"""Background jobs without a task queue (Phase 3). The ONLY module that knows how jobs are run.

Apps put plain functions in `<app>/jobs.py` and register them with `@job(every=timedelta(...))`.
Rules for every job, so it can move to Celery unchanged:
- idempotent: running it twice, or late, gives the same result;
- arguments are JSON values only (ids, strings), never model instances;
- no request, no in-memory state; correctness never waits for the job (it only cleans up / precomputes).

Today: `manage.py run_jobs --loop` (the `scheduler` service in docker-compose.yml) calls run_due_jobs()
every minute. Last-run times and locks live in the default cache (Redis), so several runners never
run the same job at once.

Moving to Celery later = change only this module: `job()` also wraps the function with `shared_task`
and adds it to `CELERY_BEAT_SCHEDULE`; `enqueue()` calls `.delay(**kwargs)`; run_jobs is replaced by
`celery worker` + `celery beat` in docker-compose.yml. App `jobs.py` files and their tests stay as they are.
"""

import logging
import time
from dataclasses import dataclass
from datetime import timedelta
from functools import partial

from django.core.cache import cache
from django.db import transaction
from django.utils import timezone
from django.utils.module_loading import autodiscover_modules

log = logging.getLogger("jobs")

LAST_RUN_KEY = "jobs:last-run:{name}"
LOCK_KEY = "jobs:lock:{name}"
LOCK_TIMEOUT = 15 * 60  # seconds; a crashed runner's lock expires on its own


@dataclass(frozen=True)
class Job:
    name: str
    func: object
    every: timedelta | None  # None = only run through enqueue()


REGISTRY = {}


def job(every=None, name=None):
    """Register a job function. `every`: run it periodically through run_due_jobs()."""

    def register(func):
        job_name = name or f"{func.__module__}.{func.__name__}"
        REGISTRY[job_name] = Job(job_name, func, every)
        func.job_name = job_name
        return func

    return register


def discover():
    """Import every installed app's `jobs` module so their @job functions are registered."""
    autodiscover_modules("jobs")
    return REGISTRY


def _run(entry, **kwargs):
    started = time.monotonic()
    try:
        result = entry.func(**kwargs)
    except Exception:
        log.exception("job_failed name=%s", entry.name)
        return False
    log.info("job_done name=%s seconds=%.2f result=%s", entry.name, time.monotonic() - started, result)
    return True


def run_due_jobs(now=None):
    """Run every periodic job whose interval has passed. Returns the names of the jobs that ran."""
    now = now or timezone.now()
    ran = []
    for entry in discover().values():
        if entry.every is None:
            continue
        last_run = cache.get(LAST_RUN_KEY.format(name=entry.name))
        if last_run is not None and now - last_run < entry.every:
            continue
        lock = LOCK_KEY.format(name=entry.name)
        if not cache.add(lock, now, LOCK_TIMEOUT):  # another runner has it
            continue
        try:
            if _run(entry):  # a failed job is not marked as run, so it is retried next time
                cache.set(LAST_RUN_KEY.format(name=entry.name), now, None)
                ran.append(entry.name)
        finally:
            cache.delete(lock)
    return ran


def enqueue(name, **kwargs):
    """Run a registered job once, after the current transaction commits (Celery: `.delay(**kwargs)`)."""
    entry = discover().get(name)
    if entry is None:
        raise KeyError(f"unknown job {name!r}")
    transaction.on_commit(partial(_run, entry, **kwargs))
