import logging
import os.path
import tempfile
from concurrent.futures import wait
from pathlib import Path

import pyzefir
import zefir_analytics

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.sharepoint.sharepoint_manager import SharePointManager


_logger = logging.getLogger(__name__)


class PrepareFolder(JobInterface):

    def __init__(
        self,
        sharepoint_manager: SharePointManager,
        folder_name: str,
        dependencies: "list[JobInterface]" = None,
    ):
        super().__init__(f"Prepare folder {folder_name}", dependencies=dependencies)

        self._sharepoint_manager = sharepoint_manager
        self._folder_name = folder_name
        self.temp_dir = tempfile.TemporaryDirectory()

    def _run_job(self) -> Path:
        temp_dir_path = Path(self.temp_dir.name)
        os.chdir(temp_dir_path)
        with open("run_log.txt", "w") as f:
            f.write(
                f"Starting optimization with pyzedfir: {pyzefir.__version__} and zefir-analysis: {zefir_analytics.__version__}\n"
            )

        if self.executor.max_workers == 1:
            self._sharepoint_manager.download_input_dir(
                dir_name=self._folder_name, local_path=str(temp_dir_path)
            )
        else:
            sp_file_download_jobs = (
                self._sharepoint_manager.generate_input_download_jobs(
                    dir_name=self._folder_name, local_path=str(temp_dir_path)
                )
            )

            for job in sp_file_download_jobs:
                self.executor.submit(job)

            wait([job.feature for job in sp_file_download_jobs])

        return temp_dir_path
