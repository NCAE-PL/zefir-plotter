import logging
from concurrent.futures import wait
from pathlib import Path

from pyzefir.utils.config_parser import ConfigLoader

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.jobs.prepare_folder import PrepareFolder
from KP_runner.engine.sharepoint.sharepoint_manager import SharePointManager


_logger = logging.getLogger(__name__)


class UploadOutput(JobInterface):

    def __init__(
        self,
        sharepoint_manager: SharePointManager,
        folder_name: str,
        prepare_folder_job: PrepareFolder,
        dependencies: "list[JobInterface]" = None,
    ):
        super().__init__(
            f"Upload folder {folder_name}",
            dependencies=[prepare_folder_job] + dependencies,
        )

        self._sharepoint_manager = sharepoint_manager
        self._folder_name = folder_name
        self.temp_dir = prepare_folder_job.temp_dir

    def _run_job(self):
        self._sharepoint_manager.upload_file(
            folder_name=self._folder_name, local_path=str(self.temp_dir.name)
        )
        self.temp_dir.cleanup()
