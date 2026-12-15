import logging
import os
from dataclasses import dataclass
from time import sleep

from office365.runtime.auth.user_credential import UserCredential
from office365.sharepoint.client_context import ClientContext

from KP_runner.engine.jobs.sp_file_downloand import SPFileDownloadJob
from KP_runner.engine.jobs.sp_file_upload import SPFileUploadJob

_logger = logging.getLogger(__name__)


@dataclass
class SharePointConfig:
    url: str
    username: str
    password: str
    input_dir: str


class SharePointManager:
    """
    Class responsible for handling communication with SharePoint.

    Args:
        config (SharePointConfig): Configuration for the SharePoint connection.
    """

    def __init__(self, config: SharePointConfig):
        self._config = config

        self._ctx = ClientContext(self._config.url).with_credentials(
            UserCredential(self._config.username, self._config.password)
        )
        self.folders_to_skip = set()

    def get_subfolders(self, folder_path: str) -> set[str]:
        return {
            dir_full_path.name
            for dir_full_path in self._ctx.web.get_folder_by_server_relative_path(
                folder_path
            )
            .expand(["Files", "Folders"])
            .get()
            .execute_query()
            .folders
        }

    @property
    def folders_to_process(self) -> set[str]:
        """
        Get the list of folders in the input directory.

        Returns:
            set[str]: Set of folder names.
        """
        input_directories = self.get_subfolders(self._config.input_dir)

        return input_directories

    def get_files(self, folder_path: str) -> set[str]:
        return {
            file.name
            for file in self._ctx.web.get_folder_by_server_relative_path(folder_path)
            .expand(["Files"])
            .get()
            .execute_query()
            .files
        }

    def get_folder_content(self, folder_path: str) -> set[str]:
        return self.get_subfolders(folder_path) | self.get_files(folder_path)

    def get_input_folder_content(self, dir_name: str) -> set[str]:
        return self.get_folder_content(f"{self._config.input_dir}/{dir_name}")

    def download_file(self, file_path: str, local_path: str):
        with open(local_path, "wb") as f:
            self._ctx.web.get_file_by_server_relative_path(file_path).download(
                f
            ).execute_query()

    def download_dir(self, folder_path: str, local_path: str):
        _logger.debug(f"Downloading folder {folder_path} to {local_path}")

        os.makedirs(local_path, exist_ok=True)

        for file_name in self.get_files(folder_path):
            self.download_file(
                f"{folder_path}/{file_name}", f"{local_path}/{file_name}"
            )

        for dir_name in self.get_subfolders(folder_path):
            self.download_dir(f"{folder_path}/{dir_name}", f"{local_path}/{dir_name}")

    def download_input_dir(self, dir_name: str, local_path: str):
        self.download_dir(f"{self._config.input_dir}/{dir_name}", local_path)

    def upload_file(self, file_path: str, folder_path: str):
        _logger.debug(f"Uploading file {file_path} to {folder_path}")
        with open(file_path, "rb") as content_file:
            file_content = content_file.read()
            file_name = os.path.basename(file_path)
            target_folder = self._ctx.web.get_folder_by_server_relative_path(
                folder_path
            )
            file = target_folder.upload_file(file_name, file_content)
            file.execute_query()

    def sync_dir(self, local_path: str, folder_path: str):

        if local_path in self.folders_to_skip:
            _logger.debug(f"Skipping folder {local_path}")
            return
        _logger.debug(f"Syncing folder {local_path} to {folder_path}")
        remote_files = self.get_folder_content(folder_path)
        for file_name in os.listdir(local_path):

            file_path = os.path.join(local_path, file_name)
            if os.path.isdir(file_path):
                new_folder_path = f"{folder_path}/{file_name}"

                if file_name not in remote_files:
                    self._ctx.web.folders.add(new_folder_path).execute_query()

                self.sync_dir(file_path, new_folder_path)
            else:
                if file_name not in remote_files:
                    self.upload_file(file_path, folder_path)

    def sync_input_dir(self, folder_name: str, local_path: str):
        self.sync_dir(local_path, f"{self._config.input_dir}/{folder_name}")

    def generate_input_download_jobs(
        self, dir_name: str, local_path: str
    ) -> list[SPFileDownloadJob]:
        jobs = []
        for file_name in self.get_files(f"{self._config.input_dir}/{dir_name}"):
            jobs.append(
                SPFileDownloadJob(
                    local_file_path=f"{local_path}/{file_name}",
                    sp_file_path=f"{self._config.input_dir}/{dir_name}/{file_name}",
                    sp_config=self._config,
                )
            )

        for sub_dir_name in self.get_subfolders(f"{self._config.input_dir}/{dir_name}"):
            os.makedirs(f"{local_path}/{sub_dir_name}", exist_ok=True)
            jobs.extend(
                self.generate_input_download_jobs(
                    dir_name=f"{dir_name}/{sub_dir_name}",
                    local_path=f"{local_path}/{sub_dir_name}",
                )
            )
        return jobs

    def generate_upload_jobs(
        self, dir_name: str, local_path: str
    ) -> list[SPFileDownloadJob]:
        jobs = []
        for file_name in os.listdir(local_path):
            if file_name not in self.folders_to_skip:
                if file_name in self.get_folder_content(
                    f"{self._config.input_dir}/{dir_name}"
                ):
                    continue
                file_path = os.path.join(local_path, file_name)
                if os.path.isdir(file_path):
                    new_dir_name = f"{dir_name}/{file_name}"
                    self._ctx.web.folders.add(
                        f"{self._config.input_dir}/{new_dir_name}"
                    ).execute_query()
                    jobs.extend(
                        self.generate_upload_jobs(
                            dir_name=f"{dir_name}/{file_name}",
                            local_path=file_path,
                        )
                    )
                else:
                    jobs.append(
                        SPFileUploadJob(
                            local_file_path=file_path,
                            sp_dir_path=f"{self._config.input_dir}/{dir_name}",
                            sp_config=self._config,
                        )
                    )
        return jobs
