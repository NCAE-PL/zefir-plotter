import logging
from concurrent.futures import wait
from pathlib import Path

from pyzefir.utils.config_parser import ConfigLoader

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.jobs.prepare_folder import PrepareFolder
from KP_runner.engine.sharepoint.sharepoint_manager import SharePointManager


_logger = logging.getLogger(__name__)


class UploadData(JobInterface):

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
        out_dir = ConfigLoader(Path("config.ini")).load().output_path
        self._sharepoint_manager.folders_to_skip.add(out_dir.name)

        if self.executor.max_workers == 1:
            self._sharepoint_manager.sync_input_dir(
                folder_name=self._folder_name, local_path=str(self.temp_dir.name)
            )
        else:
            sp_file_upload_jobs = self._sharepoint_manager.generate_upload_jobs(
                dir_name=self._folder_name, local_path=str(self.temp_dir.name)
            )

            for job in sp_file_upload_jobs:
                self.executor.submit(job)

            wait([job.feature for job in sp_file_upload_jobs])
        self.temp_dir.cleanup()
