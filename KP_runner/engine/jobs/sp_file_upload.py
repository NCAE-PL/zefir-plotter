from __future__ import annotations

import os
import typing
from office365.runtime.auth.user_credential import UserCredential
from office365.sharepoint.client_context import ClientContext

from KP_runner.engine.job_interface import JobInterface

if typing.TYPE_CHECKING:
    from KP_runner.engine.sharepoint.sharepoint_manager import SharePointConfig


class SPFileUploadJob(JobInterface):
    def __init__(
        self,
        local_file_path: str,
        sp_dir_path: str,
        sp_config: SharePointConfig,
    ):
        self._local_file_path = local_file_path
        self._sp_dir_path = sp_dir_path
        self._config = sp_config

        super().__init__(f"Upload file {sp_dir_path}", dependencies=None)

    def _run_job(self) -> None:
        ctx = ClientContext(self._config.url).with_credentials(
            UserCredential(self._config.username, self._config.password)
        )
        with open(self._local_file_path, "rb") as content_file:
            file_content = content_file.read()
            file_name = os.path.basename(self._local_file_path)
            target_folder = ctx.web.get_folder_by_server_relative_path(
                self._sp_dir_path
            )
            file = target_folder.upload_file(file_name, file_content)
            file.execute_query()
