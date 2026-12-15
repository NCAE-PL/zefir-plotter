import logging
from time import sleep
from typing import Any

from KP_runner.engine.job_interface import JobInterface
from KP_runner.engine.jobs.dir_compressor import OutputCompressor
from KP_runner.engine.jobs.generate_input import GenerateInput
from KP_runner.engine.jobs.generate_plots import GeneratePlots
from KP_runner.engine.jobs.generate_plots.graph_engine.graph_engine import GraphEngine
from KP_runner.engine.jobs.prepare_folder import PrepareFolder
from KP_runner.engine.jobs.run_pyzefir import RunPyzefir
from KP_runner.engine.jobs.upload_data import UploadData
from KP_runner.engine.sharepoint.sharepoint_manager import SharePointManager


_logger = logging.getLogger(__name__)


class InitialProcess(JobInterface):

    def __init__(
        self,
        sharepoint_manager: SharePointManager,
        dependencies: "list[JobInterface]" = None,
    ):
        super().__init__("Initial Process", dependencies=dependencies)

        self._sharepoint_manager = sharepoint_manager

    def _run_job(self) -> Any:
        folders_to_process = self._sharepoint_manager.folders_to_process

        correct_folders = []

        for folder in folders_to_process:
            folder_content = self._sharepoint_manager.get_input_folder_content(folder)

            if (
                "config.ini" not in folder_content
                and "creator_config.ini" not in folder_content
            ):
                _logger.debug(f"Folder {folder} does not contain config file")
                continue
            elif "run_log.txt" in folder_content:
                _logger.debug(f"Folder {folder} already processed")
                continue

            correct_folders.append(folder)

        if correct_folders:
            jobs_to_do = []
            for folder in correct_folders:
                prepare_folder = PrepareFolder(
                    sharepoint_manager=self._sharepoint_manager,
                    folder_name=folder,
                    dependencies=[self] + jobs_to_do,
                )

                create_config = None

                if (
                    "creator_config.ini"
                    in self._sharepoint_manager.get_input_folder_content(folder)
                ):
                    create_config = GenerateInput(
                        dependencies=[prepare_folder],
                    )

                run_pyzefir = RunPyzefir(
                    prepare_folder_job=(
                        prepare_folder if create_config is None else create_config
                    ),
                )
                analytics = GeneratePlots(
                    dependencies=[run_pyzefir],
                )
                graph_engine = GraphEngine(
                    dependencies=[run_pyzefir],
                )
                compress_output = OutputCompressor(
                    dependencies=[analytics, graph_engine],
                )
                upload_data = UploadData(
                    sharepoint_manager=self._sharepoint_manager,
                    folder_name=folder,
                    prepare_folder_job=prepare_folder,
                    dependencies=[compress_output],
                )

                jobs_to_do.extend(
                    [
                        prepare_folder,
                        run_pyzefir,
                        analytics,
                        graph_engine,
                        compress_output,
                        upload_data,
                    ]
                    if create_config is None
                    else [
                        prepare_folder,
                        create_config,
                        run_pyzefir,
                        analytics,
                        graph_engine,
                        compress_output,
                        upload_data,
                    ]
                )

            self.executor.submit_many(
                jobs_to_do
                + [InitialProcess(self._sharepoint_manager, dependencies=jobs_to_do)]
            )
        else:
            _logger.debug("No folders to process")
            sleep(60)
            self.executor.submit(
                InitialProcess(self._sharepoint_manager, dependencies=[self])
            )
