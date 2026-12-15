import logging
from concurrent.futures import ThreadPoolExecutor, wait
from threading import Lock

from KP_runner.engine.job_interface import JobInterface


_logger = logging.getLogger(__name__)


class CustomExecutor(ThreadPoolExecutor):
    def __init__(self, max_workers: int):
        super().__init__(max_workers=max_workers)
        self.max_workers = max_workers
        self.jobs = []
        self.jobs_lock = Lock()

    def submit(self, job: JobInterface, *args, **kwargs):
        self.jobs.append(job)
        job.feature = super().submit(job.run, self)

    def submit_many(self, jobs: list[JobInterface]):
        indexes = list(range(len(jobs)))
        with self.jobs_lock:
            while indexes:
                index = indexes.pop(0)
                if jobs[index].dependencies and any(
                    [dep.feature is None for dep in jobs[index].dependencies]
                ):
                    indexes.append(index)
                    continue
                self.submit(jobs[index], self)

    def wait(self):
        while self.jobs:
            for job in self.jobs:
                if job.feature.done():
                    self.jobs.remove(job)
            with self.jobs_lock:
                features = [job.feature for job in self.jobs]
            wait(features)


class Engine:
    def __init__(self, max_workers: int):
        self.max_workers = max_workers

    def run(self, jobs: list[JobInterface]):
        with CustomExecutor(max_workers=self.max_workers) as executor:
            executor.submit_many(jobs)
            executor.wait()
        _logger.info("%s jobs done", len(jobs))
