"""Runs the background jobs (api/jobs.py). The `scheduler` service runs `run_jobs --loop`."""

import signal
import time

from django.core.management.base import BaseCommand
from django.db import close_old_connections

from api.jobs import discover, run_due_jobs


class Command(BaseCommand):
    help = "Run the background jobs that are due (once, or every --interval seconds with --loop)."

    def add_arguments(self, parser):
        parser.add_argument("--loop", action="store_true", help="Keep running until stopped.")
        parser.add_argument("--interval", type=int, default=60, help="Seconds between passes (default 60).")

    def handle(self, *args, loop, interval, **options):
        self.stdout.write("jobs: " + ", ".join(sorted(discover())))
        stop = []
        signal.signal(signal.SIGTERM, lambda *_: stop.append(True))  # docker compose stop
        while True:
            if loop:
                close_old_connections()  # long-running process: drop stale / broken DB connections
            try:
                ran = run_due_jobs()
            except Exception as error:  # e.g. the database is not ready yet; try again next pass
                self.stderr.write(f"run_jobs pass failed: {error!r}")
                ran = []
            if ran:
                self.stdout.write("ran: " + ", ".join(ran))
            if not loop:
                return
            for _ in range(interval):
                if stop:
                    return
                time.sleep(1)
