import logging
import os
from pathlib import Path
from sys import argv
from typing import Any

from pyzefir.cli.runner import CliRunner

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.jobs.prepare_folder import PrepareFolder


_logger = logging.getLogger(__name__)


class RunPyzefir(JobInterface):

    def __init__(self, prepare_folder_job: PrepareFolder):
        super().__init__("Run pyzefir", dependencies=[prepare_folder_job])

    def _run_job(self) -> Any:
        try:
            runner = CliRunner(Path("config.ini"))
            runner.run()
        except Exception as e:
            _logger.error(f"Error while creating runner: {e}")
            with open("run_log.txt", "a") as f:
                f.write(f"{e}\n")


if __name__ == "__main__":
    data_dir = Path(argv[1])

    os.chdir(data_dir)
    RunPyzefir(None)._run_job()
