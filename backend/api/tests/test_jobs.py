from datetime import UTC, datetime, timedelta
from io import StringIO

from django.core.cache import cache
from django.core.management import call_command
from django.test import TestCase, override_settings

from api import jobs

NOW = datetime(2026, 12, 7, 12, 0, tzinfo=UTC)
LOCMEM = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache", "LOCATION": "jobs-tests"}}


@override_settings(CACHES=LOCMEM)
class JobRunnerTests(TestCase):
    def setUp(self):
        cache.clear()
        # Import the apps' jobs modules now; later discover() calls do not import (or register) them again,
        # so these tests see only the jobs they register.
        self.saved = dict(jobs.discover())
        jobs.REGISTRY.clear()
        self.addCleanup(self._restore)
        self.calls = []

    def _restore(self):
        jobs.REGISTRY.clear()
        jobs.REGISTRY.update(self.saved)
        cache.clear()

    def _register(self, name, every=timedelta(hours=1), fail=False):
        def func(**kwargs):
            self.calls.append((name, kwargs))
            if fail:
                raise RuntimeError("boom")
            return "ok"

        jobs.job(every=every, name=name)(func)

    def _run(self, when):
        return jobs.run_due_jobs(when)

    def test_tc_job_01_runs_once_per_interval(self):
        """TC-JOB-01: a job runs, is skipped within its interval, then runs again after it."""
        self._register("hourly")

        first = self._run(NOW)
        second = self._run(NOW + timedelta(minutes=59))
        third = self._run(NOW + timedelta(hours=1))

        self.assertEqual((first, second, third), (["hourly"], [], ["hourly"]))
        self.assertEqual(len(self.calls), 2)

    def test_tc_job_02_locked_job_is_skipped(self):
        """TC-JOB-02: another runner holds the lock → the job is skipped without error."""
        self._register("hourly")
        cache.add(jobs.LOCK_KEY.format(name="hourly"), NOW, 60)

        self.assertEqual(self._run(NOW), [])
        self.assertEqual(self.calls, [])

    def test_tc_job_03_failing_job_does_not_stop_others(self):
        """TC-JOB-03: a failing job is logged, the others still run, and it is retried next time."""
        self._register("broken", fail=True)
        self._register("healthy")

        with self.assertLogs("jobs", level="ERROR") as logs:
            ran = self._run(NOW)

        self.assertEqual(ran, ["healthy"])
        self.assertIn("job_failed name=broken", logs.output[0])
        self.assertIsNone(cache.get(jobs.LOCK_KEY.format(name="broken")))  # lock released
        with self.assertLogs("jobs", level="ERROR"):
            self._run(NOW + timedelta(minutes=1))
        self.assertEqual([name for name, _ in self.calls], ["broken", "healthy", "broken"])

    def test_tc_job_04_enqueue_runs_after_commit(self):
        """TC-JOB-04: enqueue() runs the job after commit with its kwargs; unknown names fail."""
        self._register("once", every=None)

        with self.captureOnCommitCallbacks(execute=False) as callbacks:
            jobs.enqueue("once", novel_id=12)
        self.assertEqual(self.calls, [])  # not before commit
        for callback in callbacks:
            callback()
        with self.assertRaises(KeyError):
            jobs.enqueue("missing")

        self.assertEqual(self.calls, [("once", {"novel_id": 12})])

    def test_enqueue_only_jobs_are_not_periodic(self):
        self._register("once", every=None)

        self.assertEqual(self._run(NOW), [])


@override_settings(CACHES=LOCMEM)
class RunJobsCommandTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)

    def test_tc_job_05_command_runs_registered_jobs(self):
        """TC-JOB-05: `manage.py run_jobs` runs one pass; the app jobs are registered and run."""
        out = StringIO()

        call_command("run_jobs", stdout=out)

        listed, ran = out.getvalue().splitlines()
        for name in ("moderation.jobs.expire_bans", "stats.jobs.recompute_recommendations"):
            self.assertIn(name, listed)
            self.assertIn(name, ran)
        self.assertTrue(ran.startswith("ran: "))
