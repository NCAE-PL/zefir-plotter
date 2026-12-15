from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from concurrent.futures import wait
from typing import Any
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from KP_runner.engine.engine import CustomExecutor


_logger = logging.getLogger(__name__)


class JobInterface(ABC):
    def __init__(self, job_name: str, dependencies: "list[JobInterface]" = None):
        self._name = job_name
        self._dependencies = dependencies
        self._feature = None
        self._result: Any = None
        self._executor: CustomExecutor | None = None

    @property
    def feature(self):
        return self._feature

    @feature.setter
    def feature(self, feature):
        self._feature = feature

    @property
    def result(self):
        return self._result

    @property
    def dependencies(self):
        return self._dependencies

    @property
    def name(self):
        return self._name

    def run(self, executor: CustomExecutor):
        self._executor = executor
        if self._dependencies:
            features = [dep.feature for dep in self._dependencies]

            wait(features, timeout=1)
            if not all([dep.feature.done() for dep in self._dependencies]):
                self._executor.submit(self, executor)
                return None

        _logger.info("Running %s", self.name)
        try:
            self._result = self._run_job()
        except Exception as e:
            _logger.error(f"Error while running {self.name}: {e}")
        _logger.info(f"%s done", self.name)

    @property
    def executor(self):
        return self._executor

    @abstractmethod
    def _run_job(self) -> Any:
        pass
