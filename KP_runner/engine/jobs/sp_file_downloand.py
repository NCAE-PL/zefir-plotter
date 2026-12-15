from __future__ import annotations

import typing
from office365.runtime.auth.user_credential import UserCredential
from office365.sharepoint.client_context import ClientContext

from KP_runner.engine.job_interface import JobInterface

if typing.TYPE_CHECKING:
    from KP_runner.engine.sharepoint.sharepoint_manager import SharePointConfig


class SPFileDownloadJob(JobInterface):
    def __init__(
        self,
        local_file_path: str,
        sp_file_path: str,
        sp_config: SharePointConfig,
    ):
        self._local_file_path = local_file_path
        self._sp_file_path = sp_file_path
        self._config = sp_config

        super().__init__(f"Download file {sp_file_path}", dependencies=None)

    def _run_job(self) -> None:
        try:
            ctx = ClientContext(self._config.url).with_credentials(
                UserCredential(self._config.username, self._config.password)
            )
            with open(self._local_file_path, "wb") as f:
                ctx.web.get_file_by_server_relative_path(
                    self._sp_file_path,
                ).download(f).execute_query()
        except Exception as e:
            with open("run_log.txt", "a") as f:
                f.write(f"Error while downloading file {self._sp_file_path}: {e}\n")
